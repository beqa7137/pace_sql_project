-- ============================================================
-- Schema for the Product / Depot / Stock database
-- Reactive constraints: ON DELETE CASCADE, ON UPDATE CASCADE
-- ============================================================

DROP TABLE IF EXISTS Stock   CASCADE;
DROP TABLE IF EXISTS Product CASCADE;
DROP TABLE IF EXISTS Depot   CASCADE;

CREATE TABLE Product (
    prodid VARCHAR(10) PRIMARY KEY,
    name   VARCHAR(50) NOT NULL,
    price  NUMERIC(10,2) NOT NULL
);

CREATE TABLE Depot (
    depid  VARCHAR(10) PRIMARY KEY,
    addr   VARCHAR(50) NOT NULL,
    volume INTEGER     NOT NULL
);

CREATE TABLE Stock (
    prodid VARCHAR(10) NOT NULL,
    depid  VARCHAR(10) NOT NULL,
    qty    INTEGER     NOT NULL,
    PRIMARY KEY (prodid, depid),
    CONSTRAINT fk_stock_product
        FOREIGN KEY (prodid) REFERENCES Product(prodid)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_stock_depot
        FOREIGN KEY (depid)  REFERENCES Depot(depid)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- ============================================================
-- Seed data
-- ============================================================

INSERT INTO Product (prodid, name, price) VALUES
    ('p1', 'pen',     2.50),
    ('p2', 'pencil',  1.00),
    ('p3', 'eraser',  0.75),
    ('p4', 'ruler',   3.20);

INSERT INTO Depot (depid, addr, volume) VALUES
    ('d1', 'New York',     500),
    ('d2', 'Los Angeles',  800),
    ('d3', 'Houston',      600);

INSERT INTO Stock (prodid, depid, qty) VALUES
    ('p1', 'd1', 100),
    ('p1', 'd2',  50),
    ('p2', 'd1',  40),
    ('p2', 'd3',  90),
    ('p3', 'd2',  20),
    ('p4', 'd3',  60);
