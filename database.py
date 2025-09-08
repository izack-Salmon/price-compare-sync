import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import sql
import logging
from config import DATABASE_CONFIG

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """Establish connection to PostgreSQL database"""
        try:
            self.connection = psycopg2.connect(**DATABASE_CONFIG)
            self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            logger.info("Successfully connected to PostgreSQL database")
            return True
        except Exception as e:
            logger.error(f"Error connecting to database: {e}")
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        logger.info("Database connection closed")
    
    def create_tables(self):
        """Create database tables if they don't exist"""
        try:
            # Create stores table
            stores_query = """
            CREATE TABLE IF NOT EXISTS stores (
                id SERIAL PRIMARY KEY,
                chain_name VARCHAR(100) NOT NULL,
                store_id VARCHAR(50) NOT NULL,
                store_name VARCHAR(200),
                store_name_hebrew VARCHAR(200),
                address VARCHAR(500),
                address_hebrew VARCHAR(500),
                city VARCHAR(100),
                city_hebrew VARCHAR(100),
                zip_code VARCHAR(10),
                phone VARCHAR(20),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(chain_name, store_id)
            );
            """
            
            # Create products table with enhanced structure
            products_query = """
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                store_id INTEGER REFERENCES stores(id),
                item_code VARCHAR(50) NOT NULL,
                item_type VARCHAR(20),
                item_name VARCHAR(500) NOT NULL,
                item_name_hebrew VARCHAR(500),
                manufacturer_name VARCHAR(200),
                manufacturer_name_hebrew VARCHAR(200),
                manufacture_country VARCHAR(100),
                manufacture_country_hebrew VARCHAR(100),
                unit_qty VARCHAR(20),
                quantity DECIMAL(10,3),
                unit_of_measure VARCHAR(20),
                unit_of_measure_hebrew VARCHAR(50),
                price DECIMAL(10,2) NOT NULL,
                unit_price DECIMAL(10,2),
                currency VARCHAR(3) DEFAULT 'ILS',
                chain_name VARCHAR(100),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(store_id, item_code)
            );
            """
            
            # Create promos table for promotional data
            promos_query = """
            CREATE TABLE IF NOT EXISTS promos (
                id SERIAL PRIMARY KEY,
                store_id INTEGER REFERENCES stores(id),
                promotion_id VARCHAR(50) NOT NULL,
                promotion_description VARCHAR(1000),
                promotion_description_hebrew VARCHAR(1000),
                promotion_start_date DATE,
                promotion_start_hour TIME,
                promotion_end_date DATE,
                promotion_end_hour TIME,
                discount_rate DECIMAL(5,2),
                discount_type VARCHAR(50),
                reward_type VARCHAR(50),
                is_weighted_promotion BOOLEAN DEFAULT FALSE,
                min_qty DECIMAL(10,2),
                min_purchase_amnt DECIMAL(10,2),
                min_no_of_item_offered DECIMAL(10,2),
                price_update_date TIMESTAMP,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(store_id, promotion_id)
            );
            """
            
            # Create promo_items table to link promos with items
            promo_items_query = """
            CREATE TABLE IF NOT EXISTS promo_items (
                id SERIAL PRIMARY KEY,
                promo_id INTEGER REFERENCES promos(id),
                item_code VARCHAR(50) NOT NULL,
                is_gift_item BOOLEAN DEFAULT FALSE,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
            
            # Keep existing price_history and sync_logs tables
            price_history_query = """
            CREATE TABLE IF NOT EXISTS price_history (
                id SERIAL PRIMARY KEY,
                product_id INTEGER REFERENCES products(id),
                old_price DECIMAL(10,2),
                new_price DECIMAL(10,2),
                change_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
            
            sync_logs_query = """
            CREATE TABLE IF NOT EXISTS sync_logs (
                id SERIAL PRIMARY KEY,
                chain_name VARCHAR(100),
                sync_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                stores_synced INTEGER DEFAULT 0,
                products_synced INTEGER DEFAULT 0,
                promos_synced INTEGER DEFAULT 0,
                status VARCHAR(50),
                error_message TEXT
            );
            """
            
            # Execute table creation queries
            queries = [
                stores_query,
                products_query, 
                promos_query,
                promo_items_query,
                price_history_query,
                sync_logs_query
            ]
            
            for query in queries:
                self.cursor.execute(query)
            
            self.connection.commit()
            logger.info("Database tables created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            self.connection.rollback()
            return False
    
    def insert_store(self, store_data):
        """Insert or update store data"""
        try:
            query = """
            INSERT INTO stores (chain_name, store_id, store_name, store_name_hebrew, 
                              address, address_hebrew, city, city_hebrew, zip_code, phone)
            VALUES (%(chain_name)s, %(store_id)s, %(store_name)s, %(store_name_hebrew)s,
                    %(address)s, %(address_hebrew)s, %(city)s, %(city_hebrew)s, 
                    %(zip_code)s, %(phone)s)
            ON CONFLICT (chain_name, store_id) 
            DO UPDATE SET
                store_name = EXCLUDED.store_name,
                store_name_hebrew = EXCLUDED.store_name_hebrew,
                address = EXCLUDED.address,
                address_hebrew = EXCLUDED.address_hebrew,
                city = EXCLUDED.city,
                city_hebrew = EXCLUDED.city_hebrew,
                zip_code = EXCLUDED.zip_code,
                phone = EXCLUDED.phone,
                last_updated = CURRENT_TIMESTAMP
            RETURNING id;
            """
            
            self.cursor.execute(query, store_data)
            result = self.cursor.fetchone()
            self.connection.commit()
            return result['id'] if result else None
            
        except Exception as e:
            logger.error(f"Error inserting store: {e}")
            self.connection.rollback()
            return None
    
    def insert_product(self, product_data):
        """Insert or update product data, track price changes"""
        try:
            # First check if product exists and get old price
            check_query = """
            SELECT id, price FROM products 
            WHERE store_id = %(store_id)s AND item_code = %(item_code)s;
            """
            self.cursor.execute(check_query, product_data)
            existing = self.cursor.fetchone()
            
            # Insert or update product
            query = """
            INSERT INTO products (store_id, item_code, item_type, item_name, item_name_hebrew,
                                manufacturer_name, manufacturer_name_hebrew, manufacture_country,
                                manufacture_country_hebrew, unit_qty, quantity, unit_of_measure,
                                unit_of_measure_hebrew, price, unit_price, currency, chain_name)
            VALUES (%(store_id)s, %(item_code)s, %(item_type)s, %(item_name)s, %(item_name_hebrew)s,
                    %(manufacturer_name)s, %(manufacturer_name_hebrew)s, %(manufacture_country)s,
                    %(manufacture_country_hebrew)s, %(unit_qty)s, %(quantity)s, %(unit_of_measure)s,
                    %(unit_of_measure_hebrew)s, %(price)s, %(unit_price)s, %(currency)s, %(chain_name)s)
            ON CONFLICT (store_id, item_code)
            DO UPDATE SET
                item_type = EXCLUDED.item_type,
                item_name = EXCLUDED.item_name,
                item_name_hebrew = EXCLUDED.item_name_hebrew,
                manufacturer_name = EXCLUDED.manufacturer_name,
                manufacturer_name_hebrew = EXCLUDED.manufacturer_name_hebrew,
                manufacture_country = EXCLUDED.manufacture_country,
                manufacture_country_hebrew = EXCLUDED.manufacture_country_hebrew,
                unit_qty = EXCLUDED.unit_qty,
                quantity = EXCLUDED.quantity,
                unit_of_measure = EXCLUDED.unit_of_measure,
                unit_of_measure_hebrew = EXCLUDED.unit_of_measure_hebrew,
                price = EXCLUDED.price,
                unit_price = EXCLUDED.unit_price,
                currency = EXCLUDED.currency,
                chain_name = EXCLUDED.chain_name,
                last_updated = CURRENT_TIMESTAMP
            RETURNING id;
            """
            
            self.cursor.execute(query, product_data)
            result = self.cursor.fetchone()
            product_id = result['id'] if result else None
            
            # Track price change if product existed and price changed
            if existing and existing['price'] != product_data['price']:
                price_history_data = {
                    'product_id': existing['id'],
                    'old_price': existing['price'],
                    'new_price': product_data['price']
                }
                self.insert_price_history(price_history_data)
            
            self.connection.commit()
            return product_id
            
        except Exception as e:
            logger.error(f"Error inserting product: {e}")
            self.connection.rollback()
            return None
    
    def insert_price_history(self, price_data):
        """Insert price change record"""
        try:
            query = """
            INSERT INTO price_history (product_id, old_price, new_price)
            VALUES (%(product_id)s, %(old_price)s, %(new_price)s);
            """
            self.cursor.execute(query, price_data)
        except Exception as e:
            logger.error(f"Error inserting price history: {e}")
    
    def log_sync_operation(self, sync_data):
        """Log sync operation results"""
        try:
            query = """
            INSERT INTO sync_logs (chain_name, stores_synced, products_synced, 
                                 promos_synced, status, error_message)
            VALUES (%(chain_name)s, %(stores_synced)s, %(products_synced)s,
                    %(promos_synced)s, %(status)s, %(error_message)s);
            """
            self.cursor.execute(query, sync_data)
            self.connection.commit()
        except Exception as e:
            logger.error(f"Error logging sync operation: {e}")
    
    def get_store_by_chain_and_id(self, chain_name, store_id):
        """Get store by chain name and store ID"""
        try:
            query = """
            SELECT * FROM stores 
            WHERE chain_name = %s AND store_id = %s;
            """
            self.cursor.execute(query, (chain_name, store_id))
            return self.cursor.fetchone()
        except Exception as e:
            logger.error(f"Error fetching store: {e}")
            return None