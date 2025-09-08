# Price Sync Project

## What to Build
Create a price comparison sync system that fetches data from Israeli government price portal and stores it in PostgreSQL.

**Data Source**: https://www.gov.il/he/pages/cpfta_prices_regulations

## Tech Stack
- **Database**: PostgreSQL
- **Language**: Python
- **Data**: Israeli retail price data (Hebrew/English)

## Database Tables Needed1

```sql
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    barcode VARCHAR(20),
    name VARCHAR(500) NOT NULL,
    name_hebrew VARCHAR(500),
    brand VARCHAR(200),
    category VARCHAR(100),
    price DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'ILS',
    store_chain VARCHAR(100),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE price_history (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES products(id),
    old_price DECIMAL(10,2),
    new_price DECIMAL(10,2),
    change_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sync_logs (
    id SERIAL PRIMARY KEY,
    sync_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    products_synced INTEGER,
    status VARCHAR(50)
);
```

## Python App Requirements
1. **Scrape/fetch** data from the government URL
2. **Parse** the data (handle Hebrew text)
3. **Store** products and prices in PostgreSQL 
4. **Track** price changes over time
5. **Log** sync operations
6. **Schedule** regular syncs

## Key Files to Create
- `main.py` - Main sync script
- `database.py` - PostgreSQL connection
- `scraper.py` - Data fetching from gov.il
- `parser.py` - Data processing
- `config.py` - Settings
- `requirements.txt` - Dependencies

## Dependencies Needed
```
psycopg2-binary
requests
beautifulsoup4
python-dotenv
schedule
```

## What the App Should Do
1. Connect to PostgreSQL
2. Fetch both store XML and product XML files from the Israeli government URL
3. Parse both XML structures (stores with Hebrew names/addresses, products with Hebrew names)
4. Save store info first, then product data linked to stores
5. Update prices and log changes when products already exist
6. Run automatically on schedule

That's it - build this dual XML price sync system.