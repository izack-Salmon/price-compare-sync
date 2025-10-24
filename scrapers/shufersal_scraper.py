#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shufersal-specific scraper for Israeli price transparency data
Fetches PriceFull, PromoFull, and Stores files from Azure Blob Storage
"""

import requests
import gzip
import os
import time
import logging
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from urllib.parse import urljoin, quote
import re

logger = logging.getLogger(__name__)

class ShufersalScraper:
    """
    Scraper for Shufersal supermarket chain

    URL Pattern Analysis:
    - Base: https://pricesprodpublic.blob.core.windows.net/
    - PriceFull: pricefull/PriceFull{chain_id}-{store_id}-{timestamp}.gz
    - PromoFull: promofull/PromoFull{chain_id}-{store_id}-{timestamp}.gz
    - Stores: stores/Stores{chain_id}-000-{timestamp}.gz

    Chain ID: 7290027600007 (Shufersal)
    Timestamp Format: YYYYMMDDHHmm (e.g., 202510240300)

    URLs include SAS tokens with expiration times
    """

    def __init__(self, temp_dir='./temp_data'):
        self.base_url = 'https://prices.shufersal.co.il/'
        self.blob_base = 'https://pricesprodpublic.blob.core.windows.net/'
        self.chain_id = '7290027600007'
        self.temp_dir = temp_dir
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.ensure_temp_directory()

    def ensure_temp_directory(self):
        """Create temporary directory if it doesn't exist"""
        if not os.path.exists(self.temp_dir):
            os.makedirs(self.temp_dir)
            logger.info(f"Created temporary directory: {self.temp_dir}")

    def get_store_list(self):
        """
        Fetch list of Shufersal stores by scraping the price transparency portal
        Returns list of store IDs
        """
        try:
            logger.info("Fetching Shufersal store list from portal")
            response = self.session.get(self.base_url, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for store IDs in download links
            # Pattern: PriceFull7290027600007-XXX-timestamp.gz
            store_ids = set()

            # Find all links/elements that contain store information
            links = soup.find_all('a', href=True)

            for link in links:
                href = link.get('href', '')
                # Extract store ID from URL pattern
                match = re.search(r'7290027600007-(\d{3})-\d{12}', href)
                if match:
                    store_id = match.group(1)
                    store_ids.add(store_id)

            # Also check onclick handlers and data attributes
            for element in soup.find_all(attrs={'onclick': True}):
                onclick = element.get('onclick', '')
                match = re.search(r'7290027600007-(\d{3})-\d{12}', onclick)
                if match:
                    store_id = match.group(1)
                    store_ids.add(store_id)

            store_list = sorted(list(store_ids))
            logger.info(f"Found {len(store_list)} Shufersal stores")

            return store_list

        except Exception as e:
            logger.error(f"Error fetching Shufersal store list: {e}")
            return []

    def generate_file_urls(self, store_id, date=None):
        """
        Generate URLs for PriceFull, PromoFull, and Stores files

        Args:
            store_id: Store ID (e.g., "001", "025")
            date: datetime object (defaults to today)

        Returns:
            dict with 'price_full', 'promo_full', 'stores' URLs (without SAS tokens)
        """
        if date is None:
            date = datetime.now()

        # Try multiple timestamps since files update at different times
        # Typical update times: 02:00, 03:00, 07:00
        timestamps = [
            date.strftime('%Y%m%d') + '0200',  # 2 AM
            date.strftime('%Y%m%d') + '0300',  # 3 AM
            date.strftime('%Y%m%d') + '0700',  # 7 AM
        ]

        # Also try yesterday's timestamps
        yesterday = date - timedelta(days=1)
        timestamps.extend([
            yesterday.strftime('%Y%m%d') + '0200',
            yesterday.strftime('%Y%m%d') + '0300',
            yesterday.strftime('%Y%m%d') + '0700',
        ])

        urls = {
            'price_full': [],
            'promo_full': [],
            'stores': []
        }

        for timestamp in timestamps:
            # PriceFull URL (per store)
            price_url = f"{self.blob_base}pricefull/PriceFull{self.chain_id}-{store_id}-{timestamp}.gz"
            urls['price_full'].append(price_url)

            # PromoFull URL (per store)
            promo_url = f"{self.blob_base}promofull/PromoFull{self.chain_id}-{store_id}-{timestamp}.gz"
            urls['promo_full'].append(promo_url)

        # Stores URL (chain-wide, store_id = "000")
        for timestamp in timestamps:
            stores_url = f"{self.blob_base}stores/Stores{self.chain_id}-000-{timestamp}.gz"
            urls['stores'].append(stores_url)

        return urls

    def find_working_url_from_portal(self, file_type, store_id=None):
        """
        Scrape the Shufersal portal to find working download URLs with SAS tokens

        Args:
            file_type: 'price_full', 'promo_full', or 'stores'
            store_id: Store ID (optional, for filtering)

        Returns:
            URL with SAS token or None
        """
        try:
            logger.info(f"Searching portal for {file_type} URL" + (f" for store {store_id}" if store_id else ""))

            # Determine which category to fetch from portal
            category_map = {
                'price_full': 2,  # PriceFull category
                'promo_full': 3,  # PromoFull category
                'stores': 5       # Stores category
            }

            category_id = category_map.get(file_type)
            if not category_id:
                return None

            # Fetch the file list for this category
            portal_url = f"{self.base_url}FileObject/UpdateCategory?catID={category_id}&storeId=0"
            response = self.session.get(portal_url, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for download links
            links = soup.find_all('a', href=True)

            for link in links:
                href = link.get('href', '')

                # Check if this is the right file type and store
                if file_type == 'price_full' and 'PriceFull' in href:
                    if store_id and f"-{store_id}-" in href:
                        return href
                    elif not store_id:
                        return href

                elif file_type == 'promo_full' and 'PromoFull' in href:
                    if store_id and f"-{store_id}-" in href:
                        return href
                    elif not store_id:
                        return href

                elif file_type == 'stores' and 'Stores' in href:
                    return href

            return None

        except Exception as e:
            logger.error(f"Error finding URL from portal: {e}")
            return None

    def download_file(self, url, filename):
        """
        Download a gzipped file from URL
        Tries the URL without authentication first, then tries to get authenticated URL from portal
        """
        file_path = os.path.join(self.temp_dir, filename)

        try:
            logger.info(f"Attempting to download {filename}")

            # Try the direct URL first
            response = self.session.get(url, timeout=60, stream=True)

            if response.status_code == 200:
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)

                logger.info(f"Successfully downloaded {filename}")
                return file_path

            else:
                logger.warning(f"Direct URL failed with status {response.status_code}, trying portal...")
                return None

        except Exception as e:
            logger.error(f"Error downloading {url}: {e}")
            return None

    def try_download_with_multiple_urls(self, urls, filename, file_type=None, store_id=None):
        """
        Try downloading from multiple URLs until one succeeds
        If all fail, try to get URL from portal
        """
        # First try the generated URLs
        for url in urls:
            result = self.download_file(url, filename)
            if result:
                return result
            time.sleep(0.5)  # Small delay between attempts

        # If all generated URLs failed, try to get URL from portal
        if file_type:
            logger.info(f"All generated URLs failed, trying to fetch from portal...")
            portal_url = self.find_working_url_from_portal(file_type, store_id)

            if portal_url:
                logger.info(f"Found URL from portal: {portal_url[:100]}...")
                result = self.download_file(portal_url, filename)
                if result:
                    return result

        return None

    def extract_gz_file(self, gz_file_path):
        """Extract gzipped XML file"""
        try:
            xml_file_path = gz_file_path.replace('.gz', '')

            with gzip.open(gz_file_path, 'rb') as f_in:
                with open(xml_file_path, 'wb') as f_out:
                    f_out.write(f_in.read())

            logger.info(f"Extracted {gz_file_path} to {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"Error extracting {gz_file_path}: {e}")
            return None

    def download_store_data(self, store_id):
        """
        Download PriceFull and PromoFull files for a specific store

        Args:
            store_id: Store ID (e.g., "001")

        Returns:
            dict with 'price_full' and 'promo_full' file paths
        """
        logger.info(f"Downloading data for Shufersal store {store_id}")

        urls = self.generate_file_urls(store_id)
        downloaded_files = {}

        # Download PriceFull
        price_filename = f"shufersal_pricefull_{store_id}.xml.gz"
        price_path = self.try_download_with_multiple_urls(
            urls['price_full'], price_filename,
            file_type='price_full', store_id=store_id
        )

        if price_path:
            xml_path = self.extract_gz_file(price_path)
            if xml_path:
                downloaded_files['price_full'] = xml_path

            # Clean up gz file
            try:
                os.remove(price_path)
            except:
                pass

        # Download PromoFull
        promo_filename = f"shufersal_promofull_{store_id}.xml.gz"
        promo_path = self.try_download_with_multiple_urls(
            urls['promo_full'], promo_filename,
            file_type='promo_full', store_id=store_id
        )

        if promo_path:
            xml_path = self.extract_gz_file(promo_path)
            if xml_path:
                downloaded_files['promo_full'] = xml_path

            # Clean up gz file
            try:
                os.remove(promo_path)
            except:
                pass

        return downloaded_files

    def download_stores_file(self):
        """
        Download the Stores file (chain-wide)

        Returns:
            Path to extracted XML file or None
        """
        logger.info("Downloading Shufersal stores file")

        urls = self.generate_file_urls("000")  # Stores use "000" as store_id
        stores_filename = "shufersal_stores.xml.gz"

        stores_path = self.try_download_with_multiple_urls(
            urls['stores'], stores_filename,
            file_type='stores', store_id=None
        )

        if stores_path:
            xml_path = self.extract_gz_file(stores_path)

            # Clean up gz file
            try:
                os.remove(stores_path)
            except:
                pass

            return xml_path

        return None

    def download_all_stores(self, limit=None):
        """
        Download data for all Shufersal stores

        Args:
            limit: Maximum number of stores to process (for testing)

        Returns:
            dict with store_id as keys and their downloaded files as values
        """
        logger.info("Starting full Shufersal data download")

        # First, download the stores file
        stores_file = self.download_stores_file()

        # Get list of stores
        store_ids = self.get_store_list()

        if not store_ids:
            logger.warning("No stores found, using default store list")
            # Default to a few common stores if scraping fails
            store_ids = ["001", "002", "003", "004", "005"]

        if limit:
            store_ids = store_ids[:limit]
            logger.info(f"Limiting to first {limit} stores")

        all_downloads = {
            'stores_file': stores_file,
            'stores': {}
        }

        # Download data for each store
        for i, store_id in enumerate(store_ids, 1):
            logger.info(f"Processing store {i}/{len(store_ids)}: {store_id}")

            store_files = self.download_store_data(store_id)

            if store_files:
                all_downloads['stores'][store_id] = store_files
                logger.info(f"Successfully downloaded {len(store_files)} files for store {store_id}")
            else:
                logger.warning(f"No files downloaded for store {store_id}")

            # Be respectful with delays between stores
            if i < len(store_ids):
                time.sleep(2)

        logger.info(f"Completed Shufersal download: {len(all_downloads['stores'])} stores processed")
        return all_downloads

    def cleanup_temp_files(self):
        """Remove temporary downloaded files"""
        try:
            for filename in os.listdir(self.temp_dir):
                if filename.startswith('shufersal_'):
                    file_path = os.path.join(self.temp_dir, filename)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
            logger.info("Cleaned up Shufersal temporary files")
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {e}")


if __name__ == '__main__':
    # Test the scraper
    import sys
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    scraper = ShufersalScraper()

    print("=== Shufersal Scraper Test ===\n")

    # Test 1: Generate URLs
    print("1. Testing URL generation for store 001:")
    urls = scraper.generate_file_urls("001")
    print(f"   Generated {len(urls['price_full'])} PriceFull URLs")
    print(f"   Generated {len(urls['promo_full'])} PromoFull URLs")
    print(f"   Generated {len(urls['stores'])} Stores URLs")
    print(f"   Example: {urls['price_full'][0]}")

    # Test 2: Get store list
    print("\n2. Fetching store list from portal:")
    stores = scraper.get_store_list()
    if stores:
        print(f"   Found {len(stores)} stores")
        print(f"   First 10 stores: {stores[:10]}")
    else:
        print("   No stores found (this is expected if portal structure changed)")

    # Test 3: Download one store (commented out to avoid actual downloads)
    # print("\n3. Testing download for store 001:")
    # files = scraper.download_store_data("001")
    # print(f"   Downloaded {len(files)} files: {list(files.keys())}")

    print("\n=== Test complete ===")
