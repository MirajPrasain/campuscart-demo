-- All data is synthetic.
INSERT INTO Category VALUES
 (1, 'Electronics'), (2, 'Accessories'), (3, 'Stationery');

INSERT INTO Supplier VALUES
 (1, 'TechSource',    'sales@techsource.example.com',  '555-0101'),
 (2, 'Campus Supply', 'orders@campussupply.example.com', '555-0102');

INSERT INTO Customer VALUES
 (1, 'Alex',   'alex@example.com'),
 (2, 'Jordan', 'jordan@example.com'),
 (3, 'Riley',  'riley@example.com'),
 (4, 'Morgan', 'morgan@example.com');      -- has no orders

INSERT INTO Product VALUES
 (1, 'Wireless Mouse', 1, 1, 2500, 18),
 (2, 'USB Cable',      1, 1, 1000, 25),
 (3, 'Water Bottle',   2, 2, 1500,  3),
 (4, 'Tote Bag',       2, 2, 1200, 12),
 (5, 'Notebook',       3, 2,  500, 40),
 (6, 'Pen Set',        3, 2,  800,  4);

INSERT INTO SalesOrder VALUES
 (1001, 1, '2026-11-18', 'Completed'),
 (1002, 2, '2026-12-01', 'Completed'),
 (1003, 3, '2026-12-03', 'Pending'),
 (1004, 1, '2026-12-04', 'Cancelled'),
 (1005, 2, '2026-12-05', 'Completed');

INSERT INTO OrderItem VALUES
 (1001, 1, 1, 2400),    -- the mouse sold at $24; it costs $25 today
 (1001, 5, 2,  500),
 (1002, 2, 4, 1000),
 (1002, 3, 3, 1500),
 (1003, 4, 3, 1200),
 (1004, 1, 1, 2400),
 (1005, 5, 3,  500),
 (1005, 6, 1,  800);

INSERT INTO Payment VALUES
 (1, 1001, 3400, 'Captured'),
 (2, 1002, 5000, 'Captured'),    -- split payment
 (3, 1002, 3500, 'Captured'),
 (4, 1003, 3600, 'Failed'),
 (5, 1005, 1000, 'Captured');    -- partial payment
