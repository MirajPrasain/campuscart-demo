-- CampusCart: seven tables. Money is stored in whole cents.
PRAGMA foreign_keys = ON;

CREATE TABLE Category (
    CategoryID  INTEGER PRIMARY KEY,
    Name        TEXT NOT NULL UNIQUE
);

CREATE TABLE Supplier (
    SupplierID  INTEGER PRIMARY KEY,
    Name        TEXT NOT NULL,
    Email       TEXT NOT NULL,
    Phone       TEXT NOT NULL
);

CREATE TABLE Customer (
    CustomerID  INTEGER PRIMARY KEY,
    Name        TEXT NOT NULL,
    Email       TEXT NOT NULL UNIQUE
);

CREATE TABLE Product (
    ProductID   INTEGER PRIMARY KEY,
    Name        TEXT    NOT NULL,
    CategoryID  INTEGER NOT NULL REFERENCES Category,
    SupplierID  INTEGER NOT NULL REFERENCES Supplier,
    PriceCents  INTEGER NOT NULL CHECK (PriceCents > 0),
    Stock       INTEGER NOT NULL CHECK (Stock >= 0)
);

CREATE TABLE SalesOrder (
    OrderID     INTEGER PRIMARY KEY,
    CustomerID  INTEGER NOT NULL REFERENCES Customer,
    OrderDate   TEXT    NOT NULL,
    Status      TEXT    NOT NULL CHECK (Status IN ('Pending', 'Completed', 'Cancelled'))
);

CREATE TABLE OrderItem (
    OrderID         INTEGER NOT NULL REFERENCES SalesOrder,
    ProductID       INTEGER NOT NULL REFERENCES Product,
    Quantity        INTEGER NOT NULL CHECK (Quantity > 0),
    UnitPriceCents  INTEGER NOT NULL CHECK (UnitPriceCents > 0),  -- price at time of sale
    PRIMARY KEY (OrderID, ProductID)                              -- a product appears once per order
);

CREATE TABLE Payment (
    PaymentID    INTEGER PRIMARY KEY,
    OrderID      INTEGER NOT NULL REFERENCES SalesOrder,
    AmountCents  INTEGER NOT NULL CHECK (AmountCents > 0),
    Status       TEXT    NOT NULL CHECK (Status IN ('Captured', 'Failed'))
);
