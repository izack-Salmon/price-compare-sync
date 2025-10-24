#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shufersal-specific sync script
Downloads and processes PriceFull, PromoFull, and Stores data
"""

import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import logging
import argparse
from datetime import datetime
from database import DatabaseManager
from parser import IsraeliXMLParser
from scrapers.shufersal_scraper import ShufersalScraper

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('shufersal_sync.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class ShufersalSyncer:
    def __init__(self):
        self.db = DatabaseManager()
        self.parser = IsraeliXMLParser()
        self.scraper = ShufersalScraper()
        self.chain_name = 'shufersal'
        self.stats = {
            'stores_synced': 0,
            'products_synced': 0,
            'promos_synced': 0,
            'errors': []
        }

    def initialize(self):
        """Initialize database connection"""
        try:
            if not self.db.connect():
                raise Exception("Failed to connect to database")

            if not self.db.create_tables():
                raise Exception("Failed to create database tables")

            logger.info("Database initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Error initializing: {e}")
            return False

    def sync_stores(self, stores_file):
        """Sync stores data from XML file"""
        try:
            if not stores_file:
                logger.warning("No stores file provided")
                return 0

            logger.info(f"Syncing stores from {stores_file}")
            stores = self.parser.parse_stores_xml(stores_file, self.chain_name)

            synced_count = 0
            for store_data in stores:
                store_id = self.db.insert_store(store_data)
                if store_id:
                    synced_count += 1
                    logger.debug(f"Synced store: {store_data.get('store_name', store_data.get('store_id'))}")

            logger.info(f"Successfully synced {synced_count} stores")
            self.stats['stores_synced'] = synced_count
            return synced_count

        except Exception as e:
            error_msg = f"Error syncing stores: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
            return 0

    def sync_store_products(self, store_id, price_file):
        """Sync products for a specific store"""
        try:
            if not price_file:
                return 0

            logger.info(f"Syncing products for store {store_id} from {price_file}")
            products = self.parser.parse_products_xml(price_file, self.chain_name)

            # Get the database store ID
            db_store = self.db.get_store_by_chain_and_id(self.chain_name, store_id)

            if not db_store:
                logger.warning(f"Store {store_id} not found in database, creating default entry")
                default_store = {
                    'chain_name': self.chain_name,
                    'store_id': store_id,
                    'store_name': f'Shufersal Store {store_id}',
                    'store_name_hebrew': None,
                    'address': None,
                    'address_hebrew': None,
                    'city': None,
                    'city_hebrew': None,
                    'zip_code': None,
                    'phone': None
                }
                db_store_id = self.db.insert_store(default_store)
            else:
                db_store_id = db_store['id']

            synced_count = 0
            for product_data in products:
                product_data['store_id'] = db_store_id
                product_data['chain_name'] = self.chain_name

                product_id = self.db.insert_product(product_data)
                if product_id:
                    synced_count += 1

            logger.info(f"Successfully synced {synced_count} products for store {store_id}")
            return synced_count

        except Exception as e:
            error_msg = f"Error syncing products for store {store_id}: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
            return 0

    def sync_store_promos(self, store_id, promo_file):
        """Sync promotions for a specific store"""
        try:
            if not promo_file:
                return 0

            logger.info(f"Syncing promotions for store {store_id} from {promo_file}")
            promos = self.parser.parse_promos_xml(promo_file, self.chain_name)

            # Promotions sync logic would go here
            # For now, just count parsed promos
            logger.info(f"Parsed {len(promos)} promotions for store {store_id}")
            return len(promos)

        except Exception as e:
            error_msg = f"Error syncing promotions for store {store_id}: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
            return 0

    def sync_all(self, store_limit=None):
        """
        Sync all Shufersal data

        Args:
            store_limit: Maximum number of stores to process (for testing)
        """
        logger.info("="*70)
        logger.info("Starting Shufersal Full Sync")
        logger.info("="*70)

        try:
            if not self.initialize():
                logger.error("Failed to initialize database")
                return False

            # Download all data
            print("\n📥 Downloading Shufersal data...")
            logger.info("Starting Shufersal data download")

            all_data = self.scraper.download_all_stores(limit=store_limit)

            # Sync stores file first
            print("\n🏪 Syncing stores...")
            if all_data.get('stores_file'):
                self.sync_stores(all_data['stores_file'])
            else:
                logger.warning("No stores file downloaded")

            # Sync each store's products and promos
            print(f"\n🛒 Syncing products and promotions for {len(all_data['stores'])} stores...")

            for store_id, files in all_data['stores'].items():
                print(f"  Processing store {store_id}...")

                # Sync products
                if 'price_full' in files:
                    products_count = self.sync_store_products(store_id, files['price_full'])
                    self.stats['products_synced'] += products_count

                # Sync promos
                if 'promo_full' in files:
                    promos_count = self.sync_store_promos(store_id, files['promo_full'])
                    self.stats['promos_synced'] += promos_count

            # Log sync operation
            sync_log = {
                'chain_name': self.chain_name,
                'stores_synced': self.stats['stores_synced'],
                'products_synced': self.stats['products_synced'],
                'promos_synced': self.stats['promos_synced'],
                'status': 'completed' if not self.stats['errors'] else 'partial',
                'error_message': '; '.join(self.stats['errors'][:5]) if self.stats['errors'] else None
            }
            self.db.log_sync_operation(sync_log)

            # Print summary
            print("\n" + "="*70)
            print("SYNC SUMMARY")
            print("="*70)
            print(f"Stores synced:     {self.stats['stores_synced']}")
            print(f"Products synced:   {self.stats['products_synced']}")
            print(f"Promotions parsed: {self.stats['promos_synced']}")

            if self.stats['errors']:
                print(f"\nErrors: {len(self.stats['errors'])}")
                for error in self.stats['errors'][:5]:
                    print(f"  - {error}")
            else:
                print("\n✅ Sync completed successfully with no errors!")

            print("="*70)

            logger.info("Shufersal sync completed")
            return True

        except Exception as e:
            error_msg = f"Critical error during Shufersal sync: {e}"
            logger.error(error_msg)
            print(f"\n❌ Error: {error_msg}")
            return False

        finally:
            self.cleanup()

    def sync_single_store(self, store_id):
        """Sync data for a single store"""
        logger.info(f"Starting single store sync for Shufersal store {store_id}")

        try:
            if not self.initialize():
                logger.error("Failed to initialize database")
                return False

            print(f"\n📥 Downloading data for store {store_id}...")
            store_files = self.scraper.download_store_data(store_id)

            if not store_files:
                print(f"❌ No files downloaded for store {store_id}")
                return False

            print(f"✅ Downloaded {len(store_files)} files")

            # Sync products
            if 'price_full' in store_files:
                print("\n🛒 Syncing products...")
                products_count = self.sync_store_products(store_id, store_files['price_full'])
                print(f"✅ Synced {products_count} products")

            # Sync promos
            if 'promo_full' in store_files:
                print("\n🎁 Syncing promotions...")
                promos_count = self.sync_store_promos(store_id, store_files['promo_full'])
                print(f"✅ Parsed {promos_count} promotions")

            return True

        except Exception as e:
            logger.error(f"Error syncing store {store_id}: {e}")
            print(f"\n❌ Error: {e}")
            return False

        finally:
            self.cleanup()

    def cleanup(self):
        """Cleanup resources"""
        try:
            self.db.disconnect()
            self.scraper.cleanup_temp_files()
            logger.info("Cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Shufersal Price Data Sync",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--all', action='store_true',
                       help='Sync all Shufersal stores')
    parser.add_argument('--store', type=str,
                       help='Sync specific store (e.g., 001)')
    parser.add_argument('--limit', type=int,
                       help='Limit number of stores to process (for testing)')
    parser.add_argument('--stores-only', action='store_true',
                       help='Only download and sync stores file')

    args = parser.parse_args()

    if not any([args.all, args.store, args.stores_only]):
        parser.print_help()
        return False

    syncer = ShufersalSyncer()

    try:
        if args.stores_only:
            print("Downloading Shufersal stores file...")
            if syncer.initialize():
                stores_file = syncer.scraper.download_stores_file()
                if stores_file:
                    syncer.sync_stores(stores_file)
                    return True
            return False

        elif args.all:
            return syncer.sync_all(store_limit=args.limit)

        elif args.store:
            return syncer.sync_single_store(args.store)

    except KeyboardInterrupt:
        print("\n\nSync interrupted by user")
        logger.info("Sync interrupted by user")
        return False

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\nUnexpected error: {e}")
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
