import logging
import os
from datetime import datetime
from database import DatabaseManager
from scraper import IsraeliPriceScraper
from parser import IsraeliXMLParser
from config import SYNC_CONFIG, GOV_PORTAL_CONFIG

logger = logging.getLogger(__name__)

class PriceDataSyncer:
    def __init__(self):
        self.db = DatabaseManager()
        self.scraper = IsraeliPriceScraper()
        self.parser = IsraeliXMLParser()
        self.sync_stats = {
            'chains_processed': 0,
            'stores_synced': 0,
            'products_synced': 0,
            'promos_synced': 0,
            'errors': []
        }
    
    def initialize_database(self):
        """Initialize database connection and create tables"""
        try:
            if not self.db.connect():
                raise Exception("Failed to connect to database")
            
            if not self.db.create_tables():
                raise Exception("Failed to create database tables")
            
            logger.info("Database initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            return False
    
    def sync_chain_data(self, chain_name):
        """
        Sync data for a specific supermarket chain
        Returns sync statistics for this chain
        """
        chain_stats = {
            'chain_name': chain_name,
            'stores_synced': 0,
            'products_synced': 0,
            'promos_synced': 0,
            'status': 'pending',
            'error_message': None
        }
        
        try:
            logger.info(f"Starting sync for chain: {chain_name}")
            
            # Download XML files for this chain
            chain_files = self.scraper.download_chain_data(chain_name)
            
            if not chain_files:
                error_msg = f"No data files downloaded for {chain_name}"
                logger.warning(error_msg)
                chain_stats['status'] = 'no_data'
                chain_stats['error_message'] = error_msg
                return chain_stats
            
            logger.info(f"Downloaded {len(chain_files)} files for {chain_name}: {list(chain_files.keys())}")
            
            # Process each type of file
            for file_type, file_path in chain_files.items():
                try:
                    if file_type in ['Stores', 'stores', 'STORES']:
                        chain_stats['stores_synced'] += self._sync_stores(file_path, chain_name)
                    elif file_type in ['Prices', 'prices', 'PRICES', 'Products', 'products', 'PRODUCTS', 'PriceFull']:
                        chain_stats['products_synced'] += self._sync_products(file_path, chain_name)
                    elif file_type in ['Promos', 'promos', 'PROMOS', 'PromoFull']:
                        chain_stats['promos_synced'] += self._sync_promos(file_path, chain_name)
                    else:
                        logger.info(f"Unknown file type '{file_type}' for chain {chain_name}, attempting to parse as products")
                        chain_stats['products_synced'] += self._sync_products(file_path, chain_name)
                        
                except Exception as e:
                    error_msg = f"Error processing {file_type} file for {chain_name}: {e}"
                    logger.error(error_msg)
                    chain_stats['error_message'] = error_msg
            
            # Update overall stats
            self.sync_stats['stores_synced'] += chain_stats['stores_synced']
            self.sync_stats['products_synced'] += chain_stats['products_synced']
            self.sync_stats['promos_synced'] += chain_stats['promos_synced']
            
            chain_stats['status'] = 'completed' if not chain_stats['error_message'] else 'partial'
            logger.info(f"Completed sync for {chain_name}: {chain_stats['stores_synced']} stores, "
                       f"{chain_stats['products_synced']} products, {chain_stats['promos_synced']} promos")
                       
        except Exception as e:
            error_msg = f"Critical error syncing {chain_name}: {e}"
            logger.error(error_msg)
            chain_stats['status'] = 'failed'
            chain_stats['error_message'] = error_msg
            self.sync_stats['errors'].append(error_msg)
        
        # Log sync operation to database
        self.db.log_sync_operation(chain_stats)
        
        return chain_stats
    
    def _sync_stores(self, file_path, chain_name):
        """Sync stores from XML file"""
        try:
            logger.info(f"Syncing stores from {file_path}")
            stores = self.parser.parse_stores_xml(file_path, chain_name)
            
            synced_count = 0
            for store_data in stores:
                store_id = self.db.insert_store(store_data)
                if store_id:
                    synced_count += 1
            
            logger.info(f"Successfully synced {synced_count} stores for {chain_name}")
            return synced_count
            
        except Exception as e:
            logger.error(f"Error syncing stores for {chain_name}: {e}")
            return 0
    
    def _sync_products(self, file_path, chain_name):
        """Sync products from XML file"""
        try:
            logger.info(f"Syncing products from {file_path}")
            products = self.parser.parse_products_xml(file_path, chain_name)
            
            synced_count = 0
            for product_data in products:
                # Find the store for this product
                # If no store specified, we'll need to handle this appropriately
                if 'store_id' not in product_data:
                    # Try to find a default store for this chain
                    store = self.db.get_store_by_chain_and_id(chain_name, '1')  # Default to store 1
                    if store:
                        product_data['store_id'] = store['id']
                    else:
                        # Create a default store entry if none exists
                        default_store_data = {
                            'chain_name': chain_name,
                            'store_id': '1',
                            'store_name': f'{chain_name} Default Store',
                            'store_name_hebrew': None,
                            'address': None,
                            'address_hebrew': None,
                            'city': None,
                            'city_hebrew': None,
                            'zip_code': None,
                            'phone': None
                        }
                        store_id = self.db.insert_store(default_store_data)
                        if store_id:
                            product_data['store_id'] = store_id
                
                if 'store_id' in product_data:
                    product_id = self.db.insert_product(product_data)
                    if product_id:
                        synced_count += 1
            
            logger.info(f"Successfully synced {synced_count} products for {chain_name}")
            return synced_count
            
        except Exception as e:
            logger.error(f"Error syncing products for {chain_name}: {e}")
            return 0
    
    def _sync_promos(self, file_path, chain_name):
        """Sync promotions from XML file"""
        try:
            logger.info(f"Syncing promotions from {file_path}")
            promos = self.parser.parse_promos_xml(file_path, chain_name)
            
            # Note: Promotion syncing would need additional database implementation
            # For now, just count parsed promos
            logger.info(f"Successfully parsed {len(promos)} promotions for {chain_name}")
            return len(promos)
            
        except Exception as e:
            logger.error(f"Error syncing promotions for {chain_name}: {e}")
            return 0
    
    def sync_all_chains(self):
        """
        Sync data for all configured supermarket chains
        Returns overall sync statistics
        """
        logger.info("Starting full sync of all Israeli supermarket chains")
        self.sync_stats['chains_processed'] = 0
        
        try:
            # Initialize database
            if not self.initialize_database():
                raise Exception("Failed to initialize database")
            
            # Process each chain
            for chain_name in GOV_PORTAL_CONFIG['data_sources'].keys():
                try:
                    chain_stats = self.sync_chain_data(chain_name)
                    self.sync_stats['chains_processed'] += 1
                    
                    if chain_stats['status'] == 'failed':
                        self.sync_stats['errors'].append(f"Chain {chain_name} sync failed")
                        
                except Exception as e:
                    error_msg = f"Unexpected error processing chain {chain_name}: {e}"
                    logger.error(error_msg)
                    self.sync_stats['errors'].append(error_msg)
            
            # Log overall sync operation
            overall_stats = {
                'chain_name': 'ALL_CHAINS',
                'stores_synced': self.sync_stats['stores_synced'],
                'products_synced': self.sync_stats['products_synced'],
                'promos_synced': self.sync_stats['promos_synced'],
                'status': 'completed' if not self.sync_stats['errors'] else 'partial',
                'error_message': '; '.join(self.sync_stats['errors']) if self.sync_stats['errors'] else None
            }
            
            self.db.log_sync_operation(overall_stats)
            
            logger.info(f"Full sync completed. Processed {self.sync_stats['chains_processed']} chains, "
                       f"synced {self.sync_stats['stores_synced']} stores, "
                       f"{self.sync_stats['products_synced']} products, "
                       f"{self.sync_stats['promos_synced']} promotions")
                       
        except Exception as e:
            error_msg = f"Critical error during full sync: {e}"
            logger.error(error_msg)
            self.sync_stats['errors'].append(error_msg)
        
        finally:
            # Cleanup
            self.cleanup()
        
        return self.sync_stats
    
    def sync_single_chain(self, chain_name):
        """
        Sync data for a single supermarket chain
        Useful for testing or selective updates
        """
        if chain_name not in GOV_PORTAL_CONFIG['data_sources']:
            raise ValueError(f"Chain '{chain_name}' not found in configuration")
        
        logger.info(f"Starting single chain sync for: {chain_name}")
        
        try:
            # Initialize database
            if not self.initialize_database():
                raise Exception("Failed to initialize database")
            
            # Sync the single chain
            chain_stats = self.sync_chain_data(chain_name)
            
            logger.info(f"Single chain sync completed for {chain_name}")
            return chain_stats
            
        except Exception as e:
            logger.error(f"Error in single chain sync for {chain_name}: {e}")
            raise
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Cleanup resources and temporary files"""
        try:
            # Close database connection
            self.db.disconnect()
            
            # Clean up temporary files if configured
            if not SYNC_CONFIG['keep_temp_files']:
                self.scraper.cleanup_temp_files()
            
            logger.info("Cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def get_sync_summary(self):
        """Get summary of current sync operation"""
        return {
            'sync_stats': self.sync_stats,
            'parsing_summary': self.parser.get_parsing_summary(),
            'timestamp': datetime.now().isoformat()
        }
    
    def validate_data_integrity(self):
        """
        Perform basic data integrity checks
        Returns dict with validation results
        """
        try:
            # Check for products without stores
            self.db.cursor.execute("""
                SELECT COUNT(*) as orphaned_products 
                FROM products p 
                LEFT JOIN stores s ON p.store_id = s.id 
                WHERE s.id IS NULL
            """)
            orphaned_products = self.db.cursor.fetchone()['orphaned_products']
            
            # Check for stores without products
            self.db.cursor.execute("""
                SELECT COUNT(*) as empty_stores 
                FROM stores s 
                LEFT JOIN products p ON s.id = p.store_id 
                WHERE p.id IS NULL
            """)
            empty_stores = self.db.cursor.fetchone()['empty_stores']
            
            # Check for products with invalid prices
            self.db.cursor.execute("""
                SELECT COUNT(*) as invalid_prices 
                FROM products 
                WHERE price <= 0 OR price IS NULL
            """)
            invalid_prices = self.db.cursor.fetchone()['invalid_prices']
            
            return {
                'orphaned_products': orphaned_products,
                'empty_stores': empty_stores,
                'invalid_prices': invalid_prices,
                'validation_passed': orphaned_products == 0 and invalid_prices == 0
            }
            
        except Exception as e:
            logger.error(f"Error validating data integrity: {e}")
            return {'error': str(e)}