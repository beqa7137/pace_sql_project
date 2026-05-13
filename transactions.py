"""
The six required transactions.

Each function opens a single ACID transaction (BEGIN ... COMMIT / ROLLBACK).
psycopg2 implicitly issues BEGIN on the first statement, so we only need
to commit at the end or rollback in the except block.

ACID is enforced as follows:
  - Atomicity:   all statements inside the function commit or roll back together.
  - Consistency: FK constraints + the cascade rules in schema.sql.
  - Isolation:   SERIALIZABLE isolation level (set in db.py).
  - Durability:  PostgreSQL writes the commit to the WAL on disk.

For the operations where CASCADE is meaningful (delete / rename), we expose
two versions:
  - *_reactive  → relies on ON DELETE CASCADE / ON UPDATE CASCADE.
  - *_manual    → updates Stock explicitly inside the same transaction.
"""

from psycopg2 import Error as PgError


# ------------------------------------------------------------
# Helper
# ------------------------------------------------------------

def _run(conn, label, work):
    """Run `work(cur)` inside one BEGIN/COMMIT block; rollback on error."""
    try:
        with conn.cursor() as cur:
            work(cur)
        conn.commit()
        print(f"[OK]   {label}")
    except PgError as e:
        conn.rollback()
        print(f"[FAIL] {label}: {e}")
        raise


# ------------------------------------------------------------
# T1. Delete product p1 from Product and Stock
# ------------------------------------------------------------

def delete_product_reactive(conn, prodid):
    """Relies on ON DELETE CASCADE — one DELETE removes Stock rows too."""
    def work(cur):
        cur.execute("DELETE FROM Product WHERE prodid = %s;", (prodid,))
    _run(conn, f"T1 delete product {prodid} (reactive)", work)


def delete_product_manual(conn, prodid):
    """Explicitly deletes from Stock first, then Product."""
    def work(cur):
        cur.execute("DELETE FROM Stock   WHERE prodid = %s;", (prodid,))
        cur.execute("DELETE FROM Product WHERE prodid = %s;", (prodid,))
    _run(conn, f"T1 delete product {prodid} (manual)", work)


# ------------------------------------------------------------
# T2. Delete depot d1 from Depot and Stock
# ------------------------------------------------------------

def delete_depot_reactive(conn, depid):
    def work(cur):
        cur.execute("DELETE FROM Depot WHERE depid = %s;", (depid,))
    _run(conn, f"T2 delete depot {depid} (reactive)", work)


def delete_depot_manual(conn, depid):
    def work(cur):
        cur.execute("DELETE FROM Stock WHERE depid = %s;", (depid,))
        cur.execute("DELETE FROM Depot WHERE depid = %s;", (depid,))
    _run(conn, f"T2 delete depot {depid} (manual)", work)


# ------------------------------------------------------------
# T3. Rename product p1 -> pp1 in Product and Stock
# ------------------------------------------------------------

def rename_product_reactive(conn, old_id, new_id):
    """Relies on ON UPDATE CASCADE — Stock.prodid follows automatically."""
    def work(cur):
        cur.execute(
            "UPDATE Product SET prodid = %s WHERE prodid = %s;",
            (new_id, old_id),
        )
    _run(conn, f"T3 rename product {old_id} -> {new_id} (reactive)", work)


def rename_product_manual(conn, old_id, new_id):
    """Updates Stock first (so the FK is satisfied), then Product.

    Note: this only works if the FK is DEFERRABLE or if Stock is updated
    before Product. Here we update Stock first to avoid FK violation.
    """
    def work(cur):
        # Temporarily drop the FK target by inserting the new product row,
        # moving stock, then deleting the old product. Cleanest equivalent
        # without DEFERRABLE constraints:
        cur.execute(
            "INSERT INTO Product (prodid, name, price) "
            "SELECT %s, name, price FROM Product WHERE prodid = %s;",
            (new_id, old_id),
        )
        cur.execute(
            "UPDATE Stock SET prodid = %s WHERE prodid = %s;",
            (new_id, old_id),
        )
        cur.execute("DELETE FROM Product WHERE prodid = %s;", (old_id,))
    _run(conn, f"T3 rename product {old_id} -> {new_id} (manual)", work)


# ------------------------------------------------------------
# T4. Rename depot d1 -> dd1 in Depot and Stock
# ------------------------------------------------------------

def rename_depot_reactive(conn, old_id, new_id):
    def work(cur):
        cur.execute(
            "UPDATE Depot SET depid = %s WHERE depid = %s;",
            (new_id, old_id),
        )
    _run(conn, f"T4 rename depot {old_id} -> {new_id} (reactive)", work)


def rename_depot_manual(conn, old_id, new_id):
    def work(cur):
        cur.execute(
            "INSERT INTO Depot (depid, addr, volume) "
            "SELECT %s, addr, volume FROM Depot WHERE depid = %s;",
            (new_id, old_id),
        )
        cur.execute(
            "UPDATE Stock SET depid = %s WHERE depid = %s;",
            (new_id, old_id),
        )
        cur.execute("DELETE FROM Depot WHERE depid = %s;", (old_id,))
    _run(conn, f"T4 rename depot {old_id} -> {new_id} (manual)", work)


# ------------------------------------------------------------
# T5. Add product (p100, cd, 5) and stock (p100, d2, 50)
# ------------------------------------------------------------

def add_product_with_stock(conn, prodid, name, price, depid, qty):
    """Both inserts in one atomic transaction.

    If the Stock insert fails (e.g. depid d2 missing), the Product insert
    is rolled back so the database stays consistent.
    """
    def work(cur):
        cur.execute(
            "INSERT INTO Product (prodid, name, price) VALUES (%s, %s, %s);",
            (prodid, name, price),
        )
        cur.execute(
            "INSERT INTO Stock (prodid, depid, qty) VALUES (%s, %s, %s);",
            (prodid, depid, qty),
        )
    _run(conn, f"T5 add product {prodid} + stock at {depid}", work)


# ------------------------------------------------------------
# T6. Add depot (d100, Chicago, 100) and stock (p1, d100, 100)
# ------------------------------------------------------------

def add_depot_with_stock(conn, depid, addr, volume, prodid, qty):
    def work(cur):
        cur.execute(
            "INSERT INTO Depot (depid, addr, volume) VALUES (%s, %s, %s);",
            (depid, addr, volume),
        )
        cur.execute(
            "INSERT INTO Stock (prodid, depid, qty) VALUES (%s, %s, %s);",
            (prodid, depid, qty),
        )
    _run(conn, f"T6 add depot {depid} + stock for {prodid}", work)
