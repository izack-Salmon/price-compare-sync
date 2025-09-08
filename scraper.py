import requests
import gzip
import os
import time
import logging
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from config import SCRAPER_CONFIG, GOV_PORTAL_CONFIG, SYNC_CONFIG

logger = logging.getLogger(__name__)

class IsraeliPriceScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': SCRAPER_CONFIG['user_agent']})
        self.temp_dir = SYNC_CONFIG['temp_download_dir']
        self.ensure_temp_directory()
    
    def ensure_temp_directory(self):
        """Create temporary directory for downloads if it doesn't exist"""
        if not os.path.exists(self.temp_dir):
            os.makedirs(self.temp_dir)
            logger.info(f"Created temporary directory: {self.temp_dir}")
    
    def discover_chain_data_urls(self, chain_name, base_url):
        """
        Discover XML data URLs for a specific supermarket chain
        Israeli chains typically provide XML files at predictable endpoints
        """
        common_endpoints = [
            '/Prices/Prices.xml.gz',
            '/Promos/Promos.xml.gz', 
            '/Stores/Stores.xml.gz',
            '/PriceFull/PriceFull.xml.gz',
            '/PromoFull/PromoFull.xml.gz'
        ]
        
        discovered_urls = {}
        
        for endpoint in common_endpoints:
            url = urljoin(base_url, endpoint)
            try:
                response = self.session.head(url, timeout=SCRAPER_CONFIG['request_timeout'])
                if response.status_code == 200:
                    file_type = endpoint.split('/')[-1].replace('.xml.gz', '')
                    discovered_urls[file_type] = url
                    logger.info(f"Discovered {file_type} URL for {chain_name}: {url}")
            except Exception as e:
                logger.debug(f"URL not found {url}: {e}")
        
        return discovered_urls
    
    def get_chain_xml_files(self, chain_name):
        """
        Get XML file URLs for a specific supermarket chain
        Returns dict with file types as keys and URLs as values
        """
        if chain_name not in GOV_PORTAL_CONFIG['data_sources']:
            logger.error(f"Chain {chain_name} not found in configuration")
            return {}
        
        base_url = GOV_PORTAL_CONFIG['data_sources'][chain_name]
        
        # Try to discover XML URLs automatically
        xml_urls = self.discover_chain_data_urls(chain_name, base_url)
        
        if not xml_urls:
            logger.warning(f"No XML URLs discovered for {chain_name}, trying alternative methods")
            # Could add fallback methods here like scraping the main page for links
        
        return xml_urls
    
    def download_gz_file(self, url, filename):
        """Download a gzipped XML file"""
        file_path = os.path.join(self.temp_dir, filename)
        
        try:
            logger.info(f"Downloading {url} to {file_path}")
            
            response = self.session.get(
                url, 
                timeout=SCRAPER_CONFIG['request_timeout'],
                stream=True
            )
            response.raise_for_status()
            
            # Save the gzipped file
            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"Successfully downloaded {filename}")
            return file_path
            
        except Exception as e:
            logger.error(f"Error downloading {url}: {e}")
            return None
    
    def extract_gz_file(self, gz_file_path):
        """Extract gzipped XML file and return XML content"""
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
    
    def download_chain_data(self, chain_name):
        """
        Download all available XML data files for a specific chain
        Returns dict with file types and their local paths
        """
        xml_urls = self.get_chain_xml_files(chain_name)
        
        if not xml_urls:
            logger.error(f"No XML URLs found for {chain_name}")
            return {}
        
        downloaded_files = {}
        
        for file_type, url in xml_urls.items():
            # Add delay between requests to be respectful
            if len(downloaded_files) > 0:
                time.sleep(SCRAPER_CONFIG['delay_between_requests'])
            
            filename = f"{chain_name}_{file_type}.xml.gz"
            file_path = self.download_gz_file(url, filename)
            
            if file_path:
                # Extract the gzipped file
                xml_path = self.extract_gz_file(file_path)
                if xml_path:
                    downloaded_files[file_type] = xml_path
                
                # Clean up gz file if configured
                if not SYNC_CONFIG['keep_temp_files']:
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.warning(f"Could not remove temporary file {file_path}: {e}")
        
        return downloaded_files
    
    def download_all_chains_data(self):
        """
        Download XML data for all configured supermarket chains
        Returns dict with chain names as keys and their downloaded files as values
        """
        all_chain_data = {}
        
        for chain_name in GOV_PORTAL_CONFIG['data_sources'].keys():
            logger.info(f"Starting download for chain: {chain_name}")
            
            try:
                chain_files = self.download_chain_data(chain_name)
                if chain_files:
                    all_chain_data[chain_name] = chain_files
                    logger.info(f"Successfully downloaded data for {chain_name}: {list(chain_files.keys())}")
                else:
                    logger.warning(f"No files downloaded for {chain_name}")
                    
            except Exception as e:
                logger.error(f"Error downloading data for {chain_name}: {e}")
            
            # Add delay between chains to be respectful
            time.sleep(SCRAPER_CONFIG['delay_between_requests'] * 2)
        
        return all_chain_data
    
    def cleanup_temp_files(self):
        """Remove temporary downloaded files"""
        try:
            for filename in os.listdir(self.temp_dir):
                file_path = os.path.join(self.temp_dir, filename)
                if os.path.isfile(file_path):
                    os.remove(file_path)
            logger.info("Cleaned up temporary files")
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {e}")
    
    def validate_xml_file(self, file_path):
        """Basic validation to check if the downloaded file is valid XML"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read(1000)  # Read first 1000 characters
                if content.strip().startswith('<?xml') or content.strip().startswith('<'):
                    return True
            return False
        except Exception as e:
            logger.error(f"Error validating XML file {file_path}: {e}")
            return False
    
    def get_file_info(self, file_path):
        """Get information about a downloaded file"""
        try:
            stat = os.stat(file_path)
            return {
                'size': stat.st_size,
                'modified': stat.st_mtime,
                'is_valid_xml': self.validate_xml_file(file_path)
            }
        except Exception as e:
            logger.error(f"Error getting file info for {file_path}: {e}")
            return None