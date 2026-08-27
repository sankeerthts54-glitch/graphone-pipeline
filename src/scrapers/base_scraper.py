"""
Abstract base class for all scrapers.
"""
import asyncio
from abc import ABC, abstractmethod
from typing import List, Any, Set
from src.utils.http_client import HttpClient
from src.utils.logger import get_logger

class BaseScraper(ABC):
    """Base class for all scrapers in the pipeline."""
    
    def __init__(self, http_client: HttpClient, db: Any = None):
        """Initialize the base scraper with an HTTP client and optional database connection."""
        self.client = http_client
        self.db = db
        self.logger = get_logger(self.__class__.__name__)
        self.seen_urls: Set[str] = set()
    
    @abstractmethod
    async def scrape(self) -> List[Any]:
        """Main scraping method to be implemented by child classes."""
        pass
    
    def is_duplicate(self, url: str) -> bool:
        """Check if a URL has already been processed."""
        return url in self.seen_urls
    
    def mark_seen(self, url: str) -> None:
        """Mark a URL as processed."""
        if url:
            self.seen_urls.add(url)
