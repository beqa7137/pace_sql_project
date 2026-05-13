"""
Demo runner — executes every transaction and prints the table state
before and after each one.

Usage:
    python demo.py            # run all six transactions (reactive style)
    python demo.py manual     # run delete/rename in manual style

The script reloads schema.sql at the start so it can be run repeatedly.
"""

import sys

from db import get_connection, run_script
import transactions as tx


def print_tables(conn, title):
    print(f"\n--- {title} ---")
    with conn.cursor() as cur:
        for table in ("Product", "Depot", "Stock"):
            cur.execute(f"SELECT * FROM {table} ORDER BY 1, 2;")
            rows = cur.fetchall()
            print(f"  {table}: {rows}")


def main():
    style = sys.argv[1] if len(sys.argv) > 1 else "reactive"
    if style not in ("reactive", "manual"):
        print("Usage: python demo.py [reactive|manual]")
        sys.exit(1)

    conn = get_connection()
    try:
        print(f"Loading schema.sql (style = {style})...")
        run_script(conn, "schema.sql")
        print_tables(conn, "initial state")

        # T1: delete product p1
        if style == "reactive":
            tx.delete_product_reactive(conn, "p1")
        else:
            tx.delete_product_manual(conn, "p1")
        print_tables(conn, "after T1 (delete product p1)")

        # T2: delete depot d1
        # Reload to bring p1 back so T2 has something interesting to do.
        run_script(conn, "schema.sql")
        print_tables(conn, "reloaded for T2")
        if style == "reactive":
            tx.delete_depot_reactive(conn, "d1")
        else:
            tx.delete_depot_manual(conn, "d1")
        print_tables(conn, "after T2 (delete depot d1)")

        # T3: rename product p1 -> pp1
        run_script(conn, "schema.sql")
        if style == "reactive":
            tx.rename_product_reactive(conn, "p1", "pp1")
        else:
            tx.rename_product_manual(conn, "p1", "pp1")
        print_tables(conn, "after T3 (rename p1 -> pp1)")

        # T4: rename depot d1 -> dd1
        run_script(conn, "schema.sql")
        if style == "reactive":
            tx.rename_depot_reactive(conn, "d1", "dd1")
        else:
            tx.rename_depot_manual(conn, "d1", "dd1")
        print_tables(conn, "after T4 (rename d1 -> dd1)")

        # T5: add product p100 + stock at d2
        run_script(conn, "schema.sql")
        tx.add_product_with_stock(conn, "p100", "cd", 5, "d2", 50)
        print_tables(conn, "after T5 (add p100 + stock at d2)")

        # T6: add depot d100 + stock for p1
        run_script(conn, "schema.sql")
        tx.add_depot_with_stock(conn, "d100", "Chicago", 100, "p1", 100)
        print_tables(conn, "after T6 (add d100 + stock for p1)")

        print("\nAll six transactions executed successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
