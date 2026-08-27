"""
Product scraper — fetches AI products from Hugging Face Spaces.

Uses the public Hugging Face Spaces API to gather thousands of live
AI applications (products) by searching various AI capability keywords.
"""

import asyncio
from typing import List, Optional, Any

from src.scrapers.base_scraper import BaseScraper
from src.storage.models import ProductEntity, SourceInfo
from src.utils.logger import get_logger

logger = get_logger(__name__)

HF_API = "https://huggingface.co/api/spaces"

QUERIES = [
    "chat", "image", "text", "audio", "video", 
    "agent", "model", "diffuser", "generate", "voice", 
    "music", "code", "translate", "summarize", "vision"
]


class ProductScraper(BaseScraper):
    """Scrapes AI product data (Spaces) from Hugging Face."""

    async def scrape(self) -> List[ProductEntity]:
        self.logger.info("Starting product scraping from Hugging Face Spaces...")
        products: List[ProductEntity] = []
        target = 1100
        sem = asyncio.Semaphore(5)

        async def fetch_keyword(query: str) -> List[dict]:
            """Fetch spaces matching a keyword."""
            url = f"{HF_API}?limit=500&search={query}&sort=likes"
            try:
                resp = await self.client.get_json(url)
                if isinstance(resp, list):
                    return resp
            except Exception as e:
                self.logger.debug("HF fetch for '%s' failed: %s", query, e)
            return []

        tasks = [self._fetch_with_sem(sem, fetch_keyword, q) for q in QUERIES]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, Exception) or not res:
                continue
            for item in res:
                if len(products) >= target:
                    break
                if not isinstance(item, dict):
                    continue
                entity = self._parse_product(item)
                if entity and not self.is_duplicate(entity.source.url):
                    self.mark_seen(entity.source.url)
                    products.append(entity)

        self.logger.info("Scraped %d products (Spaces).", len(products))
        return products

    async def _fetch_with_sem(self, sem: asyncio.Semaphore, coro, *args) -> Any:
        async with sem:
            return await coro(*args)

    def _parse_product(self, data: dict) -> Optional[ProductEntity]:
        """Convert raw HF Space data into a ProductEntity."""
        try:
            space_id = data.get("id", "")
            if not space_id:
                return None

            name = space_id.split("/")[-1]
            startup = space_id.split("/")[0] if "/" in space_id else "Unknown"
            url = f"https://huggingface.co/spaces/{space_id}"

            # Pricing on HF Spaces is generally Free (or paid GPU)
            # HF Spaces are free to use by default
            pricing = "FREE"

            tags = data.get("tags", [])
            categories = [t for t in tags if isinstance(t, str)]

            return ProductEntity(
                source=SourceInfo(name="Hugging Face", url=url),
                productName=name.replace("-", " ").title(),
                startupName=startup,
                description=f"AI Space/Application for {name}",
                pricingModel=pricing,
                categories=categories,
            )
        except Exception as e:
            self.logger.debug("Error parsing product: %s", e)
            return None
