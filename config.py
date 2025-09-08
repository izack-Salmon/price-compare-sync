import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
DATABASE_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'price_compare'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'password'),
    'port': os.getenv('DB_PORT', '5432')
}

# Scraping Configuration
SCRAPER_CONFIG = {
    'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'request_timeout': 30,
    'retry_attempts': 3,
    'delay_between_requests': 1
}

# Israeli Government Portal Configuration
GOV_PORTAL_CONFIG = {
    'base_url': 'https://www.gov.il/he/pages/cpfta_prices_regulations',
    'data_sources': {
        # Major Israeli supermarket chains that must provide XML data
        'shufersal': 'https://prices.shufersal.co.il/',
        'rami_levy': 'https://www.rami-levy.co.il/',
        'mega_market': 'https://www.mega.co.il/',
        'victory': 'https://www.victory.co.il/',
        'machsanei_hashuk': 'https://www.machsanei-hashuk.co.il/',
        'keshet_taamim': 'https://www.keshet-teamim.co.il/',
        'fresh_market': 'https://www.freshmarket.co.il/',
        'super_dosh': 'https://www.super-dosh.co.il/'
    }
}

# Sync Configuration
SYNC_CONFIG = {
    'sync_interval_hours': 6,
    'max_concurrent_downloads': 5,
    'temp_download_dir': './temp_data',
    'keep_temp_files': False
}

# Logging Configuration
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': 'price_sync.log',
    'max_bytes': 10485760,  # 10MB
    'backup_count': 5
}