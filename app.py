"""CampusCart live demo. Run:  python3 app.py   (no installs needed)"""

import json
import os
import re
import sqlite3
import sys
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import notes

HERE = Path(__file__).parent
DB = HERE / "campuscart.db"
TABLES = ["Customer", "SalesOrder", "OrderItem", "Product", "Category", "Supplier", "Payment"]

# Order totals and payments are summed SEPARATELY, then joined (no double counting).
BALANCES = """
WITH totals AS (
    SELECT OrderID, SUM(Quantity * UnitPriceCents) AS TotalCents
    FROM OrderItem GROUP BY OrderID
),
paid AS (
    SELECT OrderID, SUM(AmountCents) AS PaidCents
    FROM Payment WHERE Status = 'Captured' GROUP BY OrderID
)
SELECT o.OrderID, o.Status, t.TotalCents,
       COALESCE(p.PaidCents, 0) AS PaidCents,
       t.TotalCents - COALESCE(p.PaidCents, 0) AS BalanceCents
FROM SalesOrder o
JOIN totals t ON t.OrderID = o.OrderID
LEFT JOIN paid p ON p.OrderID = o.OrderID
WHERE o.Status <> 'Cancelled'"""

REPORTS = [
    ("Completed value by category", """
SELECT c.Name AS Category, SUM(i.Quantity * i.UnitPriceCents) AS ValueCents
FROM OrderItem i
JOIN SalesOrder o ON o.OrderID = i.OrderID
JOIN Product p    ON p.ProductID = i.ProductID
JOIN Category c   ON c.CategoryID = p.CategoryID
WHERE o.Status = 'Completed'
GROUP BY c.CategoryID, c.Name
ORDER BY ValueCents DESC"""),
    ("Order balances", BALANCES + "\nORDER BY o.OrderID"),
    ("Unpaid orders", BALANCES + "\n  AND t.TotalCents > COALESCE(p.PaidCents, 0)\nORDER BY o.OrderID"),
    ("Low stock", """
SELECT p.Name AS Product, p.Stock, s.Name AS Supplier, s.Email
FROM Product p
JOIN Supplier s ON s.SupplierID = p.SupplierID
WHERE p.Stock <= 5
ORDER BY p.Stock"""),
    ("Customer activity", """
SELECT c.Name AS Customer, COUNT(o.OrderID) AS Orders
FROM Customer c
LEFT JOIN SalesOrder o ON o.CustomerID = c.CustomerID
GROUP BY c.CustomerID, c.Name
ORDER BY Orders DESC, c.Name"""),
    ("December orders", """
SELECT o.OrderID, o.OrderDate, c.Name AS Customer, o.Status
FROM SalesOrder o
JOIN Customer c ON c.CustomerID = o.CustomerID
WHERE o.OrderDate >= '2026-12-01' AND o.OrderDate < '2027-01-01'
ORDER BY o.OrderDate"""),
    ("Product catalog", """
SELECT p.Name AS Product, c.Name AS Category, s.Name AS Supplier,
       p.PriceCents, p.Stock
FROM Product p
JOIN Category c ON c.CategoryID = p.CategoryID
JOIN Supplier s ON s.SupplierID = p.SupplierID
ORDER BY c.Name, p.Name"""),
]


def connect(path=DB):
    con = sqlite3.connect(path, isolation_level=None)  # we write BEGIN/COMMIT ourselves
    con.execute("PRAGMA foreign_keys = ON")
    return con


def build(con):
    for name in ("schema.sql", "seed.sql"):
        con.executescript((HERE / name).read_text())
    return con


def reset():
    DB.unlink(missing_ok=True)
    build(connect()).close()


def query(con, sql, args=()):
    cur = con.execute(sql, args)
    return {"columns": [d[0] for d in cur.description], "rows": cur.fetchall()}


# The checkout, written in SQL. What the screen shows is what actually runs.
NEW_ORDER = """INSERT INTO SalesOrder (CustomerID, OrderDate, Status)
VALUES (:customer, :today, 'Pending')"""
TAKE_STOCK = """UPDATE Product SET Stock = Stock - :quantity
WHERE ProductID = :product AND Stock >= :quantity"""
ADD_ITEM = """INSERT INTO OrderItem (OrderID, ProductID, Quantity, UnitPriceCents)
SELECT :order, ProductID, :quantity, PriceCents
FROM Product WHERE ProductID = :product"""

CHECKOUT_SQL = f"""-- :customer, :product and :quantity are the values picked above
BEGIN IMMEDIATE;

{NEW_ORDER};

{TAKE_STOCK};

SELECT changes();   -- 1 = stock was taken, 0 = not enough

{ADD_ITEM};

COMMIT;             -- if changes() was 0, or anything failed: ROLLBACK;"""

RAISE_PRICE = "UPDATE Product SET PriceCents = PriceCents + 500\nWHERE ProductID = 1"
COMPARE_PRICES = """SELECT i.OrderID, p.Name AS Product, i.UnitPriceCents AS PaidPriceCents,
       p.PriceCents AS PriceTodayCents
FROM OrderItem i
JOIN Product p ON p.ProductID = i.ProductID
WHERE p.ProductID = 1
ORDER BY i.OrderID"""


def checkout(con, customer_id, product_id, quantity):
    """Create the order, take the stock and add the line: all of it, or none of it."""
    steps, script = [], []
    values = {"customer": customer_id, "product": product_id, "quantity": quantity,
              "today": date.today().isoformat()}

    def run(sql, comment=""):
        shown = re.sub(r":(\w+)", lambda m: repr(values[m[1]]) if m[1] in values else m[0], sql)
        script.append(shown + ";" + (f"   -- {comment}" if comment else ""))
        return con.execute(sql, values)

    def stock():
        row = con.execute("SELECT Stock FROM Product WHERE ProductID = ?", (product_id,)).fetchone()
        return row[0] if row else None

    def orders():
        return con.execute("SELECT COUNT(*) FROM SalesOrder").fetchone()[0]

    before = {"stock": stock(), "orders": orders()}
    try:
        run("BEGIN IMMEDIATE")
        steps.append("BEGIN")

        values["order"] = run(NEW_ORDER).lastrowid
        steps.append(f"INSERT order {values['order']}")

        run(TAKE_STOCK)
        changed = con.execute("SELECT changes()").fetchone()[0]
        script.append(f"SELECT changes();   -- returned {changed}")
        steps.append(f"Guarded stock update: {changed} row changed")
        if changed != 1:
            raise ValueError("Not enough stock")

        run(ADD_ITEM)
        steps.append("INSERT order item at today's price")

        run("COMMIT")
        steps.append("COMMIT")
        ok, message = True, f"Order {values['order']} placed"
    except (sqlite3.Error, ValueError, OverflowError) as error:
        ok, message = False, str(error)
        if con.in_transaction:
            run("ROLLBACK", message)
        steps.append("ROLLBACK")
    return {"ok": ok, "message": message, "steps": steps, "sql": "\n\n".join(script),
            "before": before, "after": {"stock": stock(), "orders": orders()}}


def run_checks():
    """The 12 validation checks, run on a throwaway copy so the demo data is untouched."""
    results = []

    def record(group, name, passed, detail, sql):
        results.append({"group": group, "name": name, "passed": bool(passed), "detail": detail,
                        "sql": sql, "why": notes.CHECKS[name]})

    def must_reject(name, sql, expected):
        con = build(connect(":memory:"))
        try:
            con.execute(sql)
            record("Rejects bad data", name, False, "The database accepted it", sql + ";")
        except sqlite3.IntegrityError as error:
            record("Rejects bad data", name, expected in str(error), str(error), sql + ";")
        con.close()

    must_reject("Duplicate email",
                "INSERT INTO Customer (Name, Email) VALUES ('Copy', 'alex@example.com')", "UNIQUE")
    must_reject("Orphan category",
                "INSERT INTO Product (Name, CategoryID, SupplierID, PriceCents, Stock)"
                "\nVALUES ('Ghost', 99, 1, 100, 1)", "FOREIGN KEY")
    must_reject("Zero quantity", "INSERT INTO OrderItem VALUES (1001, 2, 0, 1000)", "CHECK")
    must_reject("Negative stock", "UPDATE Product SET Stock = -1 WHERE ProductID = 1", "CHECK")
    must_reject("Zero price", "UPDATE Product SET PriceCents = 0 WHERE ProductID = 1", "CHECK")
    must_reject("Deleting a customer who has orders",
                "DELETE FROM Customer WHERE CustomerID = 1", "FOREIGN KEY")

    con = build(connect(":memory:"))
    good = checkout(con, 1, 1, 2)
    record("Behaves correctly", "Checkout commits",
           good["ok"] and good["after"]["stock"] == good["before"]["stock"] - 2,
           f"Stock {good['before']['stock']} → {good['after']['stock']}", good["sql"])
    bad = checkout(con, 1, 1, 999)
    record("Behaves correctly", "Short stock rolls back",
           not bad["ok"] and bad["after"] == bad["before"],
           f"Stock stays {bad['after']['stock']}, no new order", bad["sql"])
    split = BALANCES.strip() + "\n  AND o.OrderID = 1002"
    row = con.execute(split).fetchone()
    record("Behaves correctly", "Split payments add up", row[2:] == (8500, 8500, 0),
           "Order 1002: total $85, paid $85, balance $0", split + ";")
    activity = dict(con.execute(REPORTS[4][1]).fetchall())
    record("Behaves correctly", "Customer with no orders is kept", activity.get("Morgan") == 0,
           "Morgan shows with 0 orders", REPORTS[4][1].strip() + ";")

    broken = con.execute("PRAGMA foreign_key_check").fetchall()
    record("Database health", "Foreign-key check", not broken, f"{len(broken)} broken links",
           "PRAGMA foreign_key_check;")
    health = con.execute("PRAGMA integrity_check").fetchone()[0]
    record("Database health", "Integrity check", health == "ok", health, "PRAGMA integrity_check;")
    con.close()
    return results


def table_info(con, name):
    create = con.execute("SELECT sql FROM sqlite_master WHERE name = ?", (name,)).fetchone()[0]
    return {"name": name, "create": create + ";", "sql": f"SELECT * FROM {name};",
            "notes": notes.TABLES[name], **query(con, f"SELECT * FROM {name}")}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind="application/json", status=200):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self.send((HERE / "index.html").read_text(), "text/html")
        con = connect()
        try:
            if self.path == "/api/tables":
                self.send([table_info(con, t) for t in TABLES])
            elif self.path == "/api/reports":
                self.send([{"name": n, "sql": s.strip() + ";", "notes": notes.REPORTS[n], **query(con, s)}
                           for n, s in REPORTS])
            elif self.path == "/api/logic":
                self.send({"checkout": CHECKOUT_SQL, "checkoutNotes": notes.CHECKOUT,
                           "price": f"{RAISE_PRICE};\n\n{COMPARE_PRICES};", "priceNotes": notes.PRICE})
            elif self.path == "/api/wrapup":
                self.send({"say": notes.WRAPUP_SAY, "challenges": notes.CHALLENGES, "takeaways": notes.TAKEAWAYS,
                           "next": notes.NEXT_STEPS, "also": notes.ALSO_NEXT})
            elif self.path == "/api/checks":
                self.send({"say": notes.CHECKS_SAY, "results": run_checks()})
            else:
                self.send({"error": "not found"}, status=404)
        finally:
            con.close()

    def do_POST(self):
        # Only accept requests sent by our own page.
        if self.headers.get("Content-Type") != "application/json":
            return self.send({"error": "bad request"}, status=400)
        try:
            length = min(max(int(self.headers.get("Content-Length", 0)), 0), 10_000)
            body = json.loads(self.rfile.read(length) or "{}")
            if self.path == "/api/checkout":
                con = connect()
                try:
                    self.send(checkout(con, int(body["customer"]), int(body["product"]), int(body["quantity"])))
                finally:
                    con.close()
            elif self.path == "/api/price":
                con = connect()
                try:
                    con.execute(RAISE_PRICE)
                    self.send(query(con, COMPARE_PRICES))
                finally:
                    con.close()
            elif self.path == "/api/reset":
                reset()
                self.send({"ok": True})
            else:
                self.send({"error": "not found"}, status=404)
        except (KeyError, ValueError, TypeError):
            self.send({"error": "Enter a whole number"}, status=400)

    def log_message(self, *args):
        pass  # keep the terminal quiet during the presentation


def main():
    reset()  # every start begins from the same clean data
    if os.environ.get("PORT"):  # online (Render sets PORT)
        server = ThreadingHTTPServer(("0.0.0.0", int(os.environ["PORT"])), Handler)
        print("CampusCart demo is online", flush=True)
        server.serve_forever()
        return
    for port in range(8260, 8270):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit("No free port between 8260 and 8269")
    url = f"http://127.0.0.1:{port}"
    print(f"CampusCart demo running at {url}\nPress Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
