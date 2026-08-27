"""Async HTTP client with retries, rate limiting, and stealth."""

import asyncio
import random
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import aiohttp
from fake_useragent import UserAgent

from config import (
    MAX_CONCURRENT_REQUESTS,
    RATE_LIMIT_PER_SECOND,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    RETRY_BACKOFF_BASE,
    RETRY_JITTER_MAX
)
from src.utils.logger import get_logger
from src.utils.rate_limiter import DomainRateLimiter

logger = get_logger(__name__)

class HttpClient:
    """Async HTTP client with advanced features."""
    
    def __init__(self):
        """Initialize the HTTP client."""
        self.session: Optional[aiohttp.ClientSession] = None
        self.connector: Optional[aiohttp.TCPConnector] = None
        self.ua = UserAgent()
        self.rate_limiter = DomainRateLimiter(default_rate=RATE_LIMIT_PER_SECOND, default_burst=MAX_CONCURRENT_REQUESTS)
        self.semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        
    async def __aenter__(self) -> 'HttpClient':
        """Enter context manager."""
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context manager."""
        await self.close()
        
    async def connect(self) -> None:
        """Connect the session."""
        if not self.session:
            self.connector = aiohttp.TCPConnector(limit=MAX_CONCURRENT_REQUESTS)
            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            self.session = aiohttp.ClientSession(
                connector=self.connector,
                timeout=timeout
            )
            
    async def close(self) -> None:
        """Close the session."""
        if self.session:
            await self.session.close()
            self.session = None
            
    def _get_domain(self, url: str) -> str:
        """Extract domain from URL."""
        return urlparse(url).netloc
        
    async def _request(self, method: str, url: str, **kwargs: Any) -> aiohttp.ClientResponse:
        """Internal request method with retries and rate limiting."""
        if not self.session:
            raise RuntimeError("HttpClient must be used as an async context manager")
            
        domain = self._get_domain(url)
        headers = kwargs.pop('headers', {})
        if 'User-Agent' not in headers:
            headers['User-Agent'] = self.ua.random
            
        for attempt in range(MAX_RETRIES + 1):
            await self.rate_limiter.acquire(domain)
            
            async with self.semaphore:
                try:
                    response = await self.session.request(method, url, headers=headers, **kwargs)
                    
                    if response.status == 429:
                        retry_after = response.headers.get('Retry-After')
                        if retry_after:
                            try:
                                delay = float(retry_after)
                            except ValueError:
                                delay = RETRY_BACKOFF_BASE ** attempt
                        else:
                            delay = RETRY_BACKOFF_BASE ** attempt
                            
                        logger.warning(f"Rate limited on {url}, retrying in {delay}s")
                        await asyncio.sleep(delay)
                        continue
                        
                    if response.status == 413:
                        logger.warning(f"Payload too large on {url}, skipping")
                        response.raise_for_status()
                        
                    response.raise_for_status()
                    return response
                    
                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    if attempt == MAX_RETRIES:
                        logger.error(f"Failed to fetch {url} after {MAX_RETRIES} retries: {e}")
                        raise
                        
                    delay = (RETRY_BACKOFF_BASE ** attempt) + random.uniform(0, RETRY_JITTER_MAX)
                    logger.debug(f"Request failed ({e}), retrying in {delay:.2f}s")
                    await asyncio.sleep(delay)
                    
        raise aiohttp.ClientError(f"Failed after {MAX_RETRIES} retries")

    async def get(self, url: str, **kwargs: Any) -> aiohttp.ClientResponse:
        """Perform a GET request.
        
        Args:
            url: Target URL.
            **kwargs: Additional aiohttp request arguments.
            
        Returns:
            aiohttp.ClientResponse: The response object.
        """
        return await self._request('GET', url, **kwargs)
        
    async def get_json(self, url: str, **kwargs: Any) -> Dict[str, Any]:
        """Perform a GET request and return JSON.
        
        Args:
            url: Target URL.
            **kwargs: Additional aiohttp request arguments.
            
        Returns:
            Dict: Parsed JSON response.
        """
        response = await self.get(url, **kwargs)
        return await response.json()
        
    async def post_json(self, url: str, data: Dict[str, Any], **kwargs: Any) -> Dict[str, Any]:
        """Perform a POST request with JSON data and return JSON.
        
        Args:
            url: Target URL.
            data: JSON payload.
            **kwargs: Additional aiohttp request arguments.
            
        Returns:
            Dict: Parsed JSON response.
        """
        response = await self._request('POST', url, json=data, **kwargs)
        return await response.json()
