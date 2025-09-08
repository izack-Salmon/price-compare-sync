#!/usr/bin/env python3
"""
Israeli Price Comparison Data Sync
Main script for syncing supermarket price data from Israeli government portal to PostgreSQL

Usage:
    python main.py --all                    # Sync all chains
    python main.py --chain shufersal        # Sync specific chain
    python main.py --validate              # Validate data integrity
    python main.py --schedule              # Run scheduled sync
"""

import argparse
import logging
import sys
from datetime import datetime
import schedule
import time
from sync import PriceDataSyncer
from config import LOGGING_CONFIG, SYNC_CONFIG, GOV_PORTAL_CONFIG

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, LOGGING_CONFIG['level']),
        format=LOGGING_CONFIG['format'],
        handlers=[
            logging.FileHandler(LOGGING_CONFIG['file']),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("=== Israeli Price Sync Started ===")
    return logger

def sync_all_chains():
    """Sync data from all configured supermarket chains"""
    logger = logging.getLogger(__name__)
    logger.info("Starting sync for all chains")
    
    syncer = PriceDataSyncer()
    
    try:
        stats = syncer.sync_all_chains()
        
        # Print summary
        print("\n=== SYNC SUMMARY ===")
        print(f"Chains processed: {stats['chains_processed']}")
        print(f"Stores synced: {stats['stores_synced']}")
        print(f"Products synced: {stats['products_synced']}")
        print(f"Promotions synced: {stats['promos_synced']}")
        
        if stats['errors']:
            print(f"\nErrors encountered: {len(stats['errors'])}")
            for error in stats['errors'][:5]:  # Show first 5 errors
                print(f"  - {error}")
            if len(stats['errors']) > 5:
                print(f"  ... and {len(stats['errors']) - 5} more errors")
        else:
            print("\nSync completed successfully with no errors!")
        
        return True
        
    except Exception as e:
        logger.error(f"Critical error in sync_all_chains: {e}")
        print(f"ERROR: {e}")
        return False

def sync_single_chain(chain_name):
    """Sync data from a specific supermarket chain"""
    logger = logging.getLogger(__name__)
    logger.info(f"Starting sync for chain: {chain_name}")
    
    if chain_name not in GOV_PORTAL_CONFIG['data_sources']:
        available_chains = list(GOV_PORTAL_CONFIG['data_sources'].keys())
        print(f"ERROR: Chain '{chain_name}' not found.")
        print(f"Available chains: {', '.join(available_chains)}")
        return False
    
    syncer = PriceDataSyncer()
    
    try:
        stats = syncer.sync_single_chain(chain_name)
        
        # Print summary
        print(f"\n=== SYNC SUMMARY FOR {chain_name.upper()} ===")
        print(f"Status: {stats['status']}")
        print(f"Stores synced: {stats['stores_synced']}")
        print(f"Products synced: {stats['products_synced']}")
        print(f"Promotions synced: {stats['promos_synced']}")
        
        if stats['error_message']:
            print(f"Errors: {stats['error_message']}")
        else:
            print("Sync completed successfully!")
        
        return stats['status'] in ['completed', 'partial']
        
    except Exception as e:
        logger.error(f"Critical error syncing {chain_name}: {e}")
        print(f"ERROR: {e}")
        return False

def validate_data():
    """Validate data integrity in the database"""
    logger = logging.getLogger(__name__)
    logger.info("Starting data validation")
    
    syncer = PriceDataSyncer()
    
    try:
        if not syncer.initialize_database():
            print("ERROR: Could not connect to database")
            return False
        
        validation_results = syncer.validate_data_integrity()
        
        print("\n=== DATA VALIDATION RESULTS ===")
        
        if 'error' in validation_results:
            print(f"Validation failed: {validation_results['error']}")
            return False
        
        print(f"Orphaned products (no store): {validation_results['orphaned_products']}")
        print(f"Empty stores (no products): {validation_results['empty_stores']}")
        print(f"Products with invalid prices: {validation_results['invalid_prices']}")
        
        if validation_results['validation_passed']:
            print("\n✅ Data validation PASSED - no critical issues found")
        else:
            print("\n❌ Data validation FAILED - critical issues found")
            print("Recommendation: Review and fix data integrity issues")
        
        return validation_results['validation_passed']
        
    except Exception as e:
        logger.error(f"Error during validation: {e}")
        print(f"ERROR: {e}")
        return False
    finally:
        syncer.cleanup()

def scheduled_sync():
    """Run sync on a schedule"""
    logger = logging.getLogger(__name__)
    logger.info(f"Setting up scheduled sync every {SYNC_CONFIG['sync_interval_hours']} hours")
    
    def run_scheduled_sync():
        logger.info("Running scheduled sync")
        success = sync_all_chains()
        if success:
            logger.info("Scheduled sync completed successfully")
        else:
            logger.error("Scheduled sync failed")
    
    # Schedule the sync
    schedule.every(SYNC_CONFIG['sync_interval_hours']).hours.do(run_scheduled_sync)
    
    print(f"Scheduled sync every {SYNC_CONFIG['sync_interval_hours']} hours")
    print("Press Ctrl+C to stop the scheduler")
    
    # Run once immediately
    run_scheduled_sync()
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\nScheduler stopped by user")
        logger.info("Scheduler stopped by user")

def list_chains():
    """List all available supermarket chains"""
    chains = list(GOV_PORTAL_CONFIG['data_sources'].keys())
    print("Available supermarket chains:")
    for i, chain in enumerate(chains, 1):
        print(f"  {i}. {chain}")
        print(f"     URL: {GOV_PORTAL_CONFIG['data_sources'][chain]}")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Israeli Price Comparison Data Sync",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--all', action='store_true',
                      help='Sync data from all supermarket chains')
    group.add_argument('--chain', type=str,
                      help='Sync data from specific chain (e.g., shufersal)')
    group.add_argument('--validate', action='store_true',
                      help='Validate data integrity in database')
    group.add_argument('--schedule', action='store_true',
                      help='Run scheduled sync based on configuration')
    group.add_argument('--list-chains', action='store_true',
                      help='List all available supermarket chains')
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging()
    
    try:
        if args.list_chains:
            list_chains()
            return True
            
        elif args.all:
            return sync_all_chains()
            
        elif args.chain:
            return sync_single_chain(args.chain)
            
        elif args.validate:
            return validate_data()
            
        elif args.schedule:
            scheduled_sync()
            return True
            
    except KeyboardInterrupt:
        logger.info("Program interrupted by user")
        print("\nProgram interrupted by user")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"UNEXPECTED ERROR: {e}")
        return False
    finally:
        logger.info("=== Israeli Price Sync Ended ===")

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)