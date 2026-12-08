"""The notes shown on screen. Edit freely, then restart the demo.

say   = the plain-words box you can read out
lines = (piece of SQL, what it means)
ask   = (likely question, answer)
"""


def note(say, lines, ask):
    return {"say": say, "lines": lines, "ask": ask}


TABLES = {
    "Customer": note(
        "We have seven tables, and each one holds one kind of thing. This one holds our customers. "
        "Every customer gets a unique number, and no two can share an email.",
        [("CREATE TABLE Customer", "Make a new table called Customer."),
         ("CustomerID INTEGER PRIMARY KEY", "A unique number for each customer, filled in automatically."),
         ("Name TEXT NOT NULL", "The name is text and cannot be left blank."),
         ("Email TEXT NOT NULL UNIQUE", "Email is required, and no two customers can have the same one."),
         ("SELECT * FROM Customer", "Show every column and every row.")],
        [("What is a primary key?", "The column that identifies each row. It never repeats."),
         ("Why a number and not the name?", "Two people can have the same name."),
         ("Why UNIQUE on email?", "It stops duplicate accounts.")]),
    "SalesOrder": note(
        "This is one row per order: who placed it, when, and its status. "
        "We don't store the total here. We calculate it from the items.",
        [("OrderID INTEGER PRIMARY KEY", "A unique number for each order."),
         ("CustomerID ... REFERENCES Customer", "Which customer ordered. That customer must exist."),
         ("OrderDate TEXT NOT NULL", "The date, written as year-month-day."),
         ("Status ... CHECK (Status IN (...))", "Only Pending, Completed or Cancelled are accepted."),
         ("SELECT * FROM SalesOrder", "Show every order.")],
        [("What is a foreign key?", "A column that points to a row in another table. REFERENCES creates it."),
         ("Why no total column?", "A saved total could disagree with the items. Calculating it cannot."),
         ("Why not name the table Order?", "ORDER is already a word SQL uses, as in ORDER BY."),
         ("Why is the date text?", "SQLite has no date type. Year-month-day text still sorts correctly.")]),
    "OrderItem": note(
        "These are the lines on each receipt: which product, how many, and the price paid that day.",
        [("OrderID ... REFERENCES SalesOrder", "Which order this line belongs to."),
         ("ProductID ... REFERENCES Product", "Which product was bought."),
         ("Quantity ... CHECK (Quantity > 0)", "You must buy at least one."),
         ("UnitPriceCents", "The price of one item at the time of sale, in cents."),
         ("PRIMARY KEY (OrderID, ProductID)", "The two together identify a line, so a product appears once per order.")],
        [("Why does this table exist?", "One order has many products, and one product is in many orders. This connects them."),
         ("Why save the price here too?", "So a later price change doesn't rewrite old sales."),
         ("What is a composite key?", "A primary key made of two columns.")]),
    "Product": note(
        "This is our catalog. Each product has one category, one supplier, a price and a stock count.",
        [("ProductID INTEGER PRIMARY KEY", "A unique number for each product."),
         ("CategoryID ... REFERENCES Category", "Which category it is in."),
         ("SupplierID ... REFERENCES Supplier", "Who supplies it."),
         ("PriceCents ... CHECK (PriceCents > 0)", "The price, in cents, must be above zero."),
         ("Stock ... CHECK (Stock >= 0)", "Stock can be zero but never negative.")],
        [("Why store money in cents?", "Whole numbers add up exactly. Decimals can round wrong."),
         ("What does CHECK do?", "It is a rule. The database refuses any row that breaks it.")]),
    "Category": note(
        "Category names are stored once here, and products point to them.",
        [("CategoryID INTEGER PRIMARY KEY", "A unique number for each category."),
         ("Name TEXT NOT NULL UNIQUE", "Required, and no two categories share a name.")],
        [("Why a separate table?", "Renaming a category changes one row, not every product."),
         ("Which normal form is that?", "Third normal form: each fact is stored in one place.")]),
    "Supplier": note(
        "Supplier contact details are stored once here, even if they supply many products.",
        [("SupplierID INTEGER PRIMARY KEY", "A unique number for each supplier."),
         ("Name, Email, Phone ... NOT NULL", "All three are required.")],
        [("Why a separate table?", "If a phone number changes, we update one row."),
         ("Which normal form is that?", "Third normal form: contact details belong to the supplier, not the product.")]),
    "Payment": note(
        "Every payment attempt gets its own row, so one order can be paid in parts, and failed attempts are kept.",
        [("PaymentID INTEGER PRIMARY KEY", "A unique number for each attempt."),
         ("OrderID ... REFERENCES SalesOrder", "Which order it pays for."),
         ("AmountCents ... CHECK (AmountCents > 0)", "The amount, in cents, must be above zero."),
         ("Status ... IN ('Captured', 'Failed')", "Captured means the money arrived. Failed means it did not.")],
        [("Why not a 'paid' column on the order?", "An order can have several payments. Order 1002 has two."),
         ("Why keep failed ones?", "They are history. Our reports only count captured ones.")]),
}

REPORTS = {
    "Completed value by category": note(
        "This asks which category sold the most. We connect order lines to orders, products and categories, "
        "keep only completed orders, and add up quantity times price. Electronics leads with $64 out of $142.",
        [("SELECT c.Name ..., SUM(quantity * price)", "Show each category name and add up what it sold."),
         ("FROM OrderItem i", "Start with the order lines. 'i' is just a short nickname."),
         ("JOIN SalesOrder o ON ...", "Attach each line's order, so we know its status."),
         ("JOIN Product p ON ...", "Attach the product that was bought."),
         ("JOIN Category c ON ...", "Attach that product's category."),
         ("WHERE o.Status = 'Completed'", "Count completed orders only."),
         ("GROUP BY c.CategoryID, c.Name", "Make one pile per category."),
         ("ORDER BY ValueCents DESC", "Biggest first.")],
        [("What is a JOIN?", "It connects two tables using a shared ID."),
         ("Why four tables?", "Quantity, status, product and category name each live in a different one."),
         ("Why the order line's price?", "It is what was actually charged, not today's price."),
         ("Why does it say Cents?", "Money is stored in cents. The screen shows it as dollars.")]),
    "Order balances": note(
        "This shows who still owes money. We add up what each order costs, separately add up what was paid, "
        "then subtract. Order 1003 owes $36 because the payment failed. 1005 owes $13.",
        [("WITH totals AS (...)", "Step one: a temporary list of what each order costs."),
         ("paid AS (... Status = 'Captured' ...)", "Step two: a temporary list of money received for each order."),
         ("t.TotalCents - COALESCE(p.PaidCents, 0)", "Balance is cost minus paid."),
         ("COALESCE(p.PaidCents, 0)", "If nothing was paid, use 0 instead of blank."),
         ("JOIN totals t", "Attach the cost to each order."),
         ("LEFT JOIN paid p", "Attach payments, but keep orders that have none."),
         ("WHERE o.Status <> 'Cancelled'", "Skip cancelled orders. <> means 'is not'.")],
        [("Why add them up separately?", "Otherwise rows repeat, and order 1002 shows $170 instead of $85."),
         ("Why LEFT JOIN?", "So an order with no money received, like 1003, still shows."),
         ("What is WITH?", "It names a temporary result so the main query can use it.")]),
    "Unpaid orders": note(
        "This is the balances query with one extra rule: only show orders that still owe money.",
        [("WITH totals ..., paid ...", "The same two lists: what it costs and what was paid."),
         ("AND t.TotalCents > COALESCE(p.PaidCents, 0)", "Keep an order only if its cost is more than what was paid."),
         ("ORDER BY o.OrderID", "List them by order number.")],
        [("How can a completed order be unpaid?", "Order status and payment are tracked separately. 1005 paid $10 of $23."),
         ("Who would use this?", "Whoever follows up on money still owed.")]),
    "Low stock": note(
        "This shows what we need to reorder: anything with five or fewer left, and who to contact.",
        [("SELECT p.Name, p.Stock, s.Name, s.Email", "Show the product, how many are left, and the supplier."),
         ("FROM Product p", "Start with products."),
         ("JOIN Supplier s ON ...", "Attach each product's supplier."),
         ("WHERE p.Stock <= 5", "Only products with five or fewer."),
         ("ORDER BY p.Stock", "Lowest first.")],
        [("Why five?", "It is the limit we chose. A bigger system would set one for each product."),
         ("Why include the supplier?", "So you know who to contact to restock.")]),
    "Customer activity": note(
        "This counts orders for each customer. We use a LEFT JOIN, which keeps every customer, "
        "so Morgan shows up with zero.",
        [("SELECT c.Name, COUNT(o.OrderID)", "Show each customer and count their orders."),
         ("FROM Customer c", "Start with all customers."),
         ("LEFT JOIN SalesOrder o ON ...", "Attach their orders, and keep customers who have none."),
         ("GROUP BY c.CustomerID, c.Name", "One pile per customer."),
         ("ORDER BY Orders DESC, c.Name", "Most orders first, ties in alphabetical order.")],
        [("Why LEFT JOIN?", "A normal JOIN would hide customers with no orders."),
         ("Why count OrderID and not *?", "COUNT(*) would count Morgan's empty row as 1."),
         ("Are cancelled orders counted?", "Yes. It counts every order placed.")]),
    "December orders": note(
        "This lists the orders placed in December, with the customer's name.",
        [("SELECT o.OrderID, o.OrderDate, c.Name, o.Status", "Show the order, date, customer and status."),
         ("FROM SalesOrder o", "Start with orders."),
         ("JOIN Customer c ON ...", "Attach the customer's name."),
         ("OrderDate >= '2026-12-01'", "From December 1, including that day."),
         ("AND o.OrderDate < '2027-01-01'", "Up to, but not including, January 1."),
         ("ORDER BY o.OrderDate", "Oldest first.")],
        [("Why not 'up to December 31'?", "'Before January 1' still works if times are added to the dates."),
         ("Why can text be compared?", "Year-month-day text sorts in date order.")]),
    "Product catalog": note(
        "This is the product list in readable form, with category and supplier names instead of ID numbers.",
        [("SELECT ... p.PriceCents, p.Stock", "Show name, category, supplier, price and stock."),
         ("FROM Product p", "Start with products."),
         ("JOIN Category c ON ...", "Swap the category number for its name."),
         ("JOIN Supplier s ON ...", "Swap the supplier number for its name."),
         ("ORDER BY c.Name, p.Name", "Sort by category, then product.")],
        [("Why not store the names in Product?", "They would repeat on many rows and could disagree."),
         ("What does 'p.' mean?", "It says which table a column comes from. p is Product.")]),
}

CHECKOUT = note(
    "A checkout is all or nothing. We create the order, take the stock and add the item. "
    "If every step works we save it. If one fails, everything is undone.",
    [("BEGIN IMMEDIATE", "Start the transaction: nothing is permanent yet."),
     ("INSERT INTO SalesOrder", "Create the new order, marked Pending."),
     ("UPDATE Product SET Stock = Stock - quantity", "Take the items off the shelf."),
     ("... AND Stock >= quantity", "Only if there are enough."),
     ("SELECT changes()", "Ask how many rows changed. 1 means it worked, 0 means not enough."),
     ("INSERT INTO OrderItem ... SELECT", "Add the item to the order, copying today's price."),
     ("COMMIT", "Save everything."),
     ("ROLLBACK", "Undo everything.")],
    [("What is a transaction?", "A group of changes that all happen or none happen."),
     ("Why not just subtract the stock?", "We could sell items we don't have."),
     ("A failed order shows a number. Is it saved?", "No. The rollback removed it."),
     ("Why Pending?", "No payment has been recorded yet.")])

PRICE = note(
    "Now I raise the mouse price. Today's price changes, but each old order still shows what was paid.",
    [("UPDATE Product SET PriceCents = PriceCents + 500", "Add $5, which is 500 cents."),
     ("WHERE ProductID = 1", "Only the mouse. Without this line every price would change."),
     ("SELECT ... PaidPrice, PriceToday", "Show the price paid next to today's price.")],
    [("Why does this matter?", "Past sales reports stay correct after a price change.")])

CHECKS_SAY = ("Here we try to break the database, on a copy. The first six are bad data it should refuse. "
              "The next four are things it should do correctly. The last two are health checks.")

CHECKS = {
    "Duplicate email": "We try to add a second account with Alex's email. It is refused.",
    "Orphan category": "We try to add a product in a category that doesn't exist. It is refused.",
    "Zero quantity": "We try to order zero of something. It is refused.",
    "Negative stock": "We try to set stock to minus one. It is refused.",
    "Zero price": "We try to make a product free. It is refused.",
    "Deleting a customer who has orders": "We try to delete Alex. It is refused, because their orders would have no owner.",
    "Checkout commits": "A normal order saves, and the stock goes down.",
    "Short stock rolls back": "An order for too many leaves nothing behind.",
    "Split payments add up": "Order 1002 was paid in two parts, and they add to exactly $85.",
    "Customer with no orders is kept": "Morgan has no orders but still appears.",
    "Foreign-key check": "We ask the database for any broken links between tables. There are none.",
    "Integrity check": "We ask the database to check itself for damage. It says ok.",
}

WRAPUP_SAY = "We had four problems. For each one: what went wrong, and how we fixed it."

# say = read this out. wrong/right = what you would see without and with the fix.
CHALLENGES = [
    {"title": "Order totals came out doubled",
     "say": "Order 1002 has two items and was paid in two parts. When we joined everything at once, "
            "each item was matched with each payment, so the money was counted twice. "
            "We fixed it by adding up the items and the payments separately, then comparing them.",
     "wrong": "$170", "right": "$85", "label": "Total for order 1002",
     "sql": """WITH totals AS (SELECT OrderID, SUM(Quantity * UnitPriceCents) AS TotalCents
                FROM OrderItem GROUP BY OrderID),
     paid   AS (SELECT OrderID, SUM(AmountCents) AS PaidCents
                FROM Payment WHERE Status = 'Captured' GROUP BY OrderID)
SELECT t.OrderID, t.TotalCents, p.PaidCents
FROM totals t LEFT JOIN paid p ON p.OrderID = t.OrderID;"""},
    {"title": "A new price changed old orders",
     "say": "The mouse sold for $24, and now it costs $25. If an old order looked up today's price, "
            "its total would change after the customer had already paid. "
            "We fixed it by saving the price on each order line at the moment of sale.",
     "wrong": "$35", "right": "$34", "label": "Total for order 1001",
     "sql": """-- OrderItem keeps its own copy of the price
SELECT OrderID, SUM(Quantity * UnitPriceCents) AS TotalCents
FROM OrderItem
WHERE OrderID = 1001
GROUP BY OrderID;"""},
    {"title": "A failed checkout left junk behind",
     "say": "Say someone orders 999 mice and we only have 18. The order gets created first, then there "
            "isn't enough stock, so we would be left with an empty order. "
            "We fixed it with a transaction: if any step fails, every step is undone.",
     "wrong": "6 orders", "right": "5 orders", "label": "Orders after the failed attempt",
     "sql": """BEGIN IMMEDIATE;
INSERT INTO SalesOrder (CustomerID, OrderDate, Status)
VALUES (1, '2026-12-08', 'Pending');
UPDATE Product SET Stock = Stock - 999
WHERE ProductID = 1 AND Stock >= 999;   -- changes nothing
ROLLBACK;                               -- removes the order too"""},
    {"title": "A customer vanished from the report",
     "say": "Morgan has an account but has never ordered. A normal JOIN only keeps customers who have "
            "orders, so Morgan disappeared. We fixed it with a LEFT JOIN, which keeps every customer.",
     "wrong": "3 customers", "right": "4 customers", "label": "Customers in the report",
     "sql": """SELECT c.Name, COUNT(o.OrderID) AS Orders
FROM Customer c
LEFT JOIN SalesOrder o ON o.CustomerID = c.CustomerID
GROUP BY c.CustomerID, c.Name;"""},
]

# (lesson, example from our project)
TAKEAWAYS = [
    ("Store each fact once", "A supplier's phone number is in one row, so it can't disagree with itself."),
    ("Check your totals", "A query can run without errors and still be wrong, like $170 instead of $85."),
    ("Save related changes together", "An order, its items and the stock change all happen, or none do."),
]

# (recommendation, the gap today, what to do)
NEXT_STEPS = [
    ("Limit payments", "Someone could pay $100 on a $34 order.", "Refuse payments above what is owed."),
    ("Handle cancellations", "Cancelling does not put items back in stock.", "Restock when an order is cancelled."),
    ("Add logins and roles", "There is nothing to stop anyone changing a price.", "Let only staff change prices."),
    ("Test with many buyers", "We only tested one order at a time.", "Try many orders at the same moment."),
]

ALSO_NEXT = "Also later: refunds, backups, real date columns, and running our SQL Server script."
