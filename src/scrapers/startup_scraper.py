"""
Startup scraper — fetches AI organizations from Hugging Face Models.

Uses the public Hugging Face Models API to find top organizations
creating AI models, treating these organizations as AI Startups.
"""

import asyncio
from typing import List, Optional, Any

from src.scrapers.base_scraper import BaseScraper
from src.storage.models import StartupEntity, SourceInfo
from src.utils.logger import get_logger

logger = get_logger(__name__)

HF_API = "https://huggingface.co/api/models"

QUERIES = [
    "llm", "vision", "audio", "nlp", "reinforcement", 
    "stable-diffusion", "transformer", "embedding", "instruct", 
    "lora", "tts", "asr", "classification", "segmentation"
]


class StartupScraper(BaseScraper):
    """Scrapes AI startups (organizations) from Hugging Face."""

    async def scrape(self) -> List[StartupEntity]:
        self.logger.info("Starting startup scraping from Hugging Face Orgs...")
        startups: List[StartupEntity] = []
        target = 1100
        sem = asyncio.Semaphore(5)
        seen_orgs = set()

        async def fetch_keyword(query: str) -> List[dict]:
            """Fetch models matching a keyword to extract orgs."""
            url = f"{HF_API}?limit=500&search={query}&sort=downloads"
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
                if len(startups) >= target:
                    break
                if not isinstance(item, dict):
                    continue
                
                model_id = item.get("id", "")
                if "/" not in model_id:
                    continue
                    
                org_name = model_id.split("/")[0]
                
                if org_name in seen_orgs:
                    continue
                seen_orgs.add(org_name)

                entity = self._parse_startup(org_name, item)
                if entity and not self.is_duplicate(entity.source.url):
                    self.mark_seen(entity.source.url)
                    startups.append(entity)

        self.logger.info("Scraped %d AI startups (Orgs).", len(startups))
        return startups

    async def _fetch_with_sem(self, sem: asyncio.Semaphore, coro, *args) -> Any:
        async with sem:
            return await coro(*args)

    def _parse_startup(self, org_name: str, model_data: dict) -> Optional[StartupEntity]:
        """Convert raw HF org data into a StartupEntity."""
        try:
            url = f"https://huggingface.co/{org_name}"

            tags = model_data.get("tags", [])
            categories = [t for t in tags if isinstance(t, str)][:5]

            return StartupEntity(
                source=SourceInfo(name="Hugging Face", url=url),
                entityName=org_name,
                description=f"AI Organization creating models like {model_data.get('id')}",
                employeeCount=None,
                location="Remote",
                website=url,
                categories=categories,
                foundedYear=None,
                fundingStage="",
            )
        except Exception as e:
            self.logger.debug("Error parsing startup: %s", e)
            return None
