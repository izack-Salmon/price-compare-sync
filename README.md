# Israeli Price Comparison Data Sync

A Python application that automatically syncs supermarket price data from the Israeli government transparency portal to a PostgreSQL database.

## Overview

Following the Israeli Food Act legislation (2014), major supermarket chains are required to publish their prices and promotions online in XML format. This application downloads, parses, and syncs that data to help consumers compare prices across different stores.

## Features

- 🏪 **Multi-Chain Support**: Syncs data from all major Israeli supermarket chains
- 📊 **Complete Data Model**: Stores, products, promotions, and price history tracking
- 🔄 **Automated Sync**: Scheduled data synchronization with configurable intervals
- 📈 **Price Tracking**: Automatic price change detection and history logging
- 🗄️ **PostgreSQL Storage**: Robust database schema optimized for price comparison queries
- 🇮🇱 **Hebrew Support**: Handles Hebrew text and Israeli-specific data formats
- 📝 **Comprehensive Logging**: Detailed operation logs and error tracking
- ✅ **Data Validation**: Built-in integrity checks and validation tools

## Supported Supermarket Chains

- Shufersal (שופרסל)
- Rami Levy (רמי לוי)
- Mega Market (מגה מרקט)  
- Victory (ויקטורי)
- Machsanei Hashuk (מחסני השוק)
- Keshet Taamim (קשת טעמים)
- Fresh Market (פרש מרקט)
- Super Dosh (סופר דוש)

## Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd price-compare-sync
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Setup PostgreSQL Database
```bash
# Create database (run as postgres user)
psql -U postgres -f setup_database.sql

# Or manually:
createdb price_compare
```

### 4. Configure Environment
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your database credentials
DB_HOST=localhost
DB_NAME=price_compare
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432
```

## Usage

### Sync All Chains
```bash
python main.py --all
```

### Sync Specific Chain
```bash
python main.py --chain shufersal
```

### List Available Chains
```bash
python main.py --list-chains
```

### Validate Data Integrity
```bash
python main.py --validate
```

### Run Scheduled Sync
```bash
python main.py --schedule
```

## Database Schema

The application creates the following tables:

### `stores`
Store information for each supermarket chain
- Chain name, store ID, names (Hebrew/English)
- Address, city, postal code, phone

### `products`
Product information and current prices
- Item codes, names (Hebrew/English), manufacturer
- Pricing, units, measurements
- Links to store locations

### `promos`
Promotional campaigns and discounts
- Promotion details, dates, discount rates
- Minimum quantities and purchase amounts

### `promo_items`
Links between promotions and specific products

### `price_history`
Historical price changes for trend analysis

### `sync_logs`
Operation logs and sync statistics

## Configuration

Edit `config.py` to customize:

- **Database settings**: Connection parameters
- **Scraping behavior**: Request timeouts, delays, retry attempts  
- **Sync intervals**: How often to check for updates
- **Logging**: Log levels and file rotation
- **Data sources**: Supermarket chain URLs

## Architecture

### Components

1. **`scraper.py`**: Downloads GZ compressed XML files from supermarket websites
2. **`parser.py`**: Parses XML data handling Hebrew text and various formats
3. **`database.py`**: PostgreSQL operations with price change tracking
4. **`sync.py`**: Orchestrates the complete sync process
5. **`main.py`**: CLI interface and scheduling

### Data Flow

1. **Discovery**: Automatically discovers XML data URLs for each chain
2. **Download**: Downloads and extracts GZ compressed XML files
3. **Parse**: Parses XML handling multiple format variations
4. **Sync**: Updates database with new data, tracking changes
5. **Cleanup**: Removes temporary files and logs operations

## Legal & Compliance

This application accesses publicly available price data as mandated by Israeli consumer protection law. The data is provided by retailers in compliance with government transparency requirements.

- Data sources are official retailer websites
- Respects robots.txt and rate limiting
- Used for consumer price comparison purposes
- Complies with Israeli data protection regulations

## Troubleshooting

### Common Issues

**Database Connection Errors**
- Verify PostgreSQL is running
- Check connection parameters in `.env`
- Ensure database exists and user has permissions

**XML Parsing Errors**
- XML formats may vary between chains
- Check logs for specific parsing issues
- Some chains may have non-standard XML structures

**Download Failures**
- Supermarket websites may be temporarily unavailable
- Check internet connectivity
- Some chains may block automated requests

### Logging

Check `price_sync.log` for detailed operation logs:
```bash
tail -f price_sync.log
```

### Data Validation
```bash
# Check for data integrity issues
python main.py --validate
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality  
4. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Disclaimer

This project is for educational and consumer benefit purposes. Users are responsible for complying with website terms of service and applicable laws.