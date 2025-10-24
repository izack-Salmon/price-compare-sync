#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify Shufersal data in database
"""

import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from database import DatabaseManager

def verify_shufersal():
    db = DatabaseManager()

    try:
        if not db.connect():
            print("❌ Failed to connect to database")
            return False

        print("="*70)
        print("SHUFERSAL DATABASE VERIFICATION")
        print("="*70)

        # Count stores by chain
        print("\n📊 STORES BY CHAIN:")
        print("-" * 70)
        db.cursor.execute("SELECT COUNT(*), chain_name FROM stores GROUP BY chain_name ORDER BY chain_name")
        for row in db.cursor.fetchall():
            print(f"   {row['chain_name']:20s}: {row['count']:5d} stores")

        # Shufersal stores
        print("\n🏪 SHUFERSAL STORES (First 15):")
        print("-" * 70)
        db.cursor.execute("""
            SELECT store_id, store_name, city, zip_code
            FROM stores
            WHERE chain_name = 'shufersal'
            ORDER BY store_id
            LIMIT 15
        """)

        for row in db.cursor.fetchall():
            print(f"   Store {row['store_id']}: {row['store_name']}")
            print(f"            City: {row['city'] or 'N/A'}, Zip: {row['zip_code'] or 'N/A'}")

        # Shufersal by city
        print("\n📍 SHUFERSAL STORES BY CITY (Top 10):")
        print("-" * 70)
        db.cursor.execute("""
            SELECT city, COUNT(*) as store_count
            FROM stores
            WHERE chain_name = 'shufersal' AND city IS NOT NULL
            GROUP BY city
            ORDER BY store_count DESC
            LIMIT 10
        """)

        for row in db.cursor.fetchall():
            print(f"   {row['city']:30s}: {row['store_count']:3d} stores")

        # Products (if any)
        print("\n🛒 SHUFERSAL PRODUCTS:")
        print("-" * 70)
        db.cursor.execute("""
            SELECT COUNT(*) as count
            FROM products p
            JOIN stores s ON p.store_id = s.id
            WHERE s.chain_name = 'shufersal'
        """)

        product_count = db.cursor.fetchone()['count']
        print(f"   Total Products: {product_count}")

        if product_count > 0:
            db.cursor.execute("""
                SELECT p.item_name, p.price, s.store_name
                FROM products p
                JOIN stores s ON p.store_id = s.id
                WHERE s.chain_name = 'shufersal'
                LIMIT 10
            """)

            print("\n   Sample Products:")
            for row in db.cursor.fetchall():
                print(f"     • {row['item_name']}: ₪{row['price']}")
                print(f"       Store: {row['store_name']}")

        print("\n" + "="*70)
        print("✅ Verification complete!")
        print("="*70 + "\n")

        return True

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        db.disconnect()

if __name__ == '__main__':
    success = verify_shufersal()
    sys.exit(0 if success else 1)
