"""
Chain-specific scrapers for Israeli supermarket price data
Each chain has its own scraper due to different URL structures and data formats
"""

from .shufersal_scraper import ShufersalScraper

__all__ = ['ShufersalScraper']
