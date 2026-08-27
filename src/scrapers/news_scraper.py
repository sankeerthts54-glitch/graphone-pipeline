"""
News scraper — fetches AI news from RSS feeds with 24-hour freshness guarantee.

Parses RSS/Atom feeds from 5 major AI news sources and filters articles
to only include those published within the last 24 hours. Optionally
extracts full article text via trafilatura.
"""

import asyncio
from typing import List, Optional, Any

import feedparser

from config import NEWS_SOURCES, FRESHNESS_HOURS
from src.scrapers.base_scraper import BaseScraper
from src.storage.models import NewsEntity, SourceInfo
from src.utils.date_parser import normalize_to_iso, is_within_hours, parse_date
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Try importing trafilatura for full-text extraction
try:
    import trafilatura
    HAS_TRAFILATURA = True
except ImportError:
    HAS_TRAFILATURA = False


class NewsScraper(BaseScraper):
    """Scrapes AI news from configured RSS feeds with 24h freshness."""

    async def scrape(self) -> List[NewsEntity]:
        self.logger.info("Starting news scraping from %d RSS sources...", len(NEWS_SOURCES))
        news_items: List[NewsEntity] = []
        sem = asyncio.Semaphore(5)

        async def fetch_and_parse_feed(source: dict) -> List[NewsEntity]:
            """Fetch an RSS feed and parse entries."""
            rss_url = source.get("rss", source.get("url", ""))
            source_name = source.get("name", "Unknown")

            if not rss_url:
                return []

            try:
                resp = await self.client.get(rss_url)
                text = await resp.text()
                feed = feedparser.parse(text)
                entities = []

                for entry in feed.entries:
                    entity = self._parse_entry(entry, source_name)
                    if entity is None:
                        continue

                    # 24-hour freshness check
                    if not is_within_hours(entity.published_date, FRESHNESS_HOURS):
                        continue

                    if not self.is_duplicate(entity.source.url):
                        self.mark_seen(entity.source.url)
                        entities.append(entity)

                return entities
            except Exception as e:
                self.logger.warning("Failed to fetch feed '%s': %s", source_name, e)
                return []

        tasks = [
            self._fetch_with_sem(sem, fetch_and_parse_feed, source)
            for source in NEWS_SOURCES
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, Exception):
                self.logger.debug("Feed task error: %s", res)
                continue
            news_items.extend(res)

        # Optionally fetch full text for top articles
        if HAS_TRAFILATURA:
            news_items = await self._enrich_full_text(news_items, sem)

        self.logger.info("Scraped %d fresh news articles (within %dh).", len(news_items), FRESHNESS_HOURS)
        return news_items

    async def _fetch_with_sem(self, sem: asyncio.Semaphore, coro, *args) -> Any:
        async with sem:
            return await coro(*args)

    def _parse_entry(self, entry: Any, source_name: str) -> Optional[NewsEntity]:
        """Convert an RSS feed entry into a NewsEntity."""
        try:
            link = getattr(entry, "link", "") or ""
            title = getattr(entry, "title", "") or ""
            if not link or not title:
                return None

            # Parse publication date from various RSS fields
            pub_date_str = (
                getattr(entry, "published", "")
                or getattr(entry, "updated", "")
                or getattr(entry, "created", "")
                or ""
            )
            published_date = normalize_to_iso(pub_date_str)
            if not published_date:
                return None  # Skip articles without dates (can't verify freshness)

            # Get author
            author = getattr(entry, "author", "") or ""

            # Get summary
            summary = getattr(entry, "summary", "") or ""
            # Clean HTML from summary
            if "<" in summary:
                from bs4 import BeautifulSoup
                summary = BeautifulSoup(summary, "html.parser").get_text(strip=True)

            return NewsEntity(
                source=SourceInfo(name=source_name, url=link),
                title=title.strip(),
                author=author,
                published_date=published_date,
                summary=summary[:1000],
                full_text="",
                categories=[],
            )
        except Exception as e:
            self.logger.debug("Error parsing news entry: %s", e)
            return None

    async def _enrich_full_text(
        self, articles: List[NewsEntity], sem: asyncio.Semaphore
    ) -> List[NewsEntity]:
        """Fetch and extract full text for articles using trafilatura."""
        self.logger.info("Enriching %d articles with full text...", len(articles))

        async def fetch_full_text(article: NewsEntity) -> None:
            try:
                async with sem:
                    resp = await self.client.get(article.source.url)
                    html = await resp.text()
                    text = trafilatura.extract(html) or ""
                    article.full_text = text[:5000]
            except Exception:
                pass

        tasks = [fetch_full_text(a) for a in articles[:50]]  # Limit to 50
        await asyncio.gather(*tasks, return_exceptions=True)
        return articles
