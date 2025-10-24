#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify the Israeli Price Sync setup
Run this to check if all components are working correctly
"""

import sys
import os
from datetime import datetime

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    
    try:
        import psycopg2
        print("✅ psycopg2 imported successfully")
    except ImportError as e:
        print(f"❌ psycopg2 import failed: {e}")
        return False
    
    try:
        import requests
        print("✅ requests imported successfully")
    except ImportError as e:
        print(f"❌ requests import failed: {e}")
        return False
    
    try:
        import lxml
        print("✅ lxml imported successfully")
    except ImportError as e:
        print(f"❌ lxml import failed: {e}")
        return False
    
    try:
        from config import DATABASE_CONFIG, GOV_PORTAL_CONFIG
        print("✅ config module imported successfully")
    except ImportError as e:
        print(f"❌ config import failed: {e}")
        return False
    
    try:
        from database import DatabaseManager
        print("✅ database module imported successfully")
    except ImportError as e:
        print(f"❌ database import failed: {e}")
        return False
    
    try:
        from scraper import IsraeliPriceScraper
        print("✅ scraper module imported successfully")
    except ImportError as e:
        print(f"❌ scraper import failed: {e}")
        return False
    
    try:
        from parser import IsraeliXMLParser
        print("✅ parser module imported successfully")
    except ImportError as e:
        print(f"❌ parser import failed: {e}")
        return False
    
    try:
        from sync import PriceDataSyncer
        print("✅ sync module imported successfully")
    except ImportError as e:
        print(f"❌ sync import failed: {e}")
        return False
    
    return True

def test_database_connection():
    """Test database connection"""
    print("\nTesting database connection...")
    
    try:
        from database import DatabaseManager
        db = DatabaseManager()
        
        if db.connect():
            print("✅ Database connection successful")
            db.disconnect()
            return True
        else:
            print("❌ Database connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def test_database_tables():
    """Test database table creation"""
    print("\nTesting database table creation...")
    
    try:
        from database import DatabaseManager
        db = DatabaseManager()
        
        if not db.connect():
            print("❌ Cannot connect to database")
            return False
        
        if db.create_tables():
            print("✅ Database tables created successfully")
            db.disconnect()
            return True
        else:
            print("❌ Database table creation failed")
            db.disconnect()
            return False
            
    except Exception as e:
        print(f"❌ Database table creation error: {e}")
        return False

def test_scraper_setup():
    """Test scraper initialization"""
    print("\nTesting scraper setup...")
    
    try:
        from scraper import IsraeliPriceScraper
        scraper = IsraeliPriceScraper()
        
        # Check if temp directory was created
        if os.path.exists(scraper.temp_dir):
            print("✅ Scraper initialized successfully")
            print(f"   Temporary directory: {scraper.temp_dir}")
            return True
        else:
            print("❌ Scraper temp directory not created")
            return False
            
    except Exception as e:
        print(f"❌ Scraper setup error: {e}")
        return False

def test_parser_setup():
    """Test parser initialization"""
    print("\nTesting parser setup...")
    
    try:
        from parser import IsraeliXMLParser
        parser = IsraeliXMLParser()
        print("✅ Parser initialized successfully")
        return True
            
    except Exception as e:
        print(f"❌ Parser setup error: {e}")
        return False

def test_config():
    """Test configuration"""
    print("\nTesting configuration...")
    
    try:
        from config import DATABASE_CONFIG, GOV_PORTAL_CONFIG, SYNC_CONFIG
        
        # Check database config
        required_db_keys = ['host', 'database', 'user', 'password', 'port']
        for key in required_db_keys:
            if key not in DATABASE_CONFIG:
                print(f"❌ Missing database config key: {key}")
                return False
        
        print("✅ Database configuration valid")
        
        # Check portal config
        if 'data_sources' not in GOV_PORTAL_CONFIG:
            print("❌ Missing data_sources in GOV_PORTAL_CONFIG")
            return False
        
        chain_count = len(GOV_PORTAL_CONFIG['data_sources'])
        print(f"✅ Portal configuration valid ({chain_count} chains configured)")
        
        # Check sync config
        if 'temp_download_dir' not in SYNC_CONFIG:
            print("❌ Missing temp_download_dir in SYNC_CONFIG")
            return False
            
        print("✅ Sync configuration valid")
        return True
            
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

def test_environment():
    """Test environment setup"""
    print("\nTesting environment...")
    
    # Check if .env file exists
    if os.path.exists('.env'):
        print("✅ .env file found")
    else:
        print("⚠️  .env file not found (using defaults)")
        print("   Copy .env.example to .env and configure your database settings")
    
    # Check Python version
    python_version = sys.version_info
    if python_version.major >= 3 and python_version.minor >= 7:
        print(f"✅ Python version compatible ({python_version.major}.{python_version.minor})")
    else:
        print(f"❌ Python version too old ({python_version.major}.{python_version.minor})")
        print("   Requires Python 3.7 or higher")
        return False
    
    return True

def run_all_tests():
    """Run all setup tests"""
    print("=== Israeli Price Sync Setup Test ===")
    print(f"Test started at: {datetime.now()}")
    print()
    
    tests = [
        ("Environment", test_environment),
        ("Imports", test_imports), 
        ("Configuration", test_config),
        ("Database Connection", test_database_connection),
        ("Database Tables", test_database_tables),
        ("Scraper Setup", test_scraper_setup),
        ("Parser Setup", test_parser_setup)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"   {test_name} test failed")
        except Exception as e:
            print(f"   {test_name} test crashed: {e}")
    
    print("\n" + "="*50)
    print(f"RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Setup appears to be working correctly.")
        print("\nNext steps:")
        print("1. Configure your database connection in .env")
        print("2. Run: python main.py --list-chains")
        print("3. Run: python main.py --chain shufersal")
        return True
    else:
        print("❌ Some tests failed. Please fix the issues before running the sync.")
        return False

if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)