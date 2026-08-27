"""
Job scraper — fetches AI jobs from multiple boards with 24h freshness.

Uses the RemoteOK public JSON API as the primary source (returns structured
JSON data), plus HTML scraping of AI-Jobs.net and other boards.
"""

import asyncio
from typing import List, Optional, Any

from config import FRESHNESS_HOURS
from src.scrapers.base_scraper import BaseScraper
from src.storage.models import JobEntity, SourceInfo
from src.utils.date_parser import normalize_to_iso, is_within_hours
from src.utils.logger import get_logger

logger = get_logger(__name__)


class JobScraper(BaseScraper):
    """Scrapes AI jobs from multiple job boards."""

    async def scrape(self) -> List[JobEntity]:
        self.logger.info("Starting job scraping...")
        jobs: List[JobEntity] = []
        sem = asyncio.Semaphore(5)

        # Run all board scrapers concurrently
        tasks = [
            self._fetch_with_sem(sem, self._scrape_remoteok),
            self._fetch_with_sem(sem, self._scrape_ai_jobs_net),
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, Exception):
                self.logger.warning("Job board scraper failed: %s", res)
                continue
            if res:
                jobs.extend(res)

        self.logger.info("Scraped %d fresh jobs (within %dh).", len(jobs), FRESHNESS_HOURS)
        return jobs

    async def _fetch_with_sem(self, sem: asyncio.Semaphore, coro, *args) -> Any:
        async with sem:
            return await coro(*args)

    # ── RemoteOK (JSON API) ─────────────────────────────────────────

    async def _scrape_remoteok(self) -> List[JobEntity]:
        """Scrape RemoteOK's public JSON API."""
        self.logger.info("Fetching jobs from RemoteOK...")
        url = "https://remoteok.com/api"

        try:
            resp = await self.client.get(url, headers={"Accept": "application/json"})
            data = await resp.json(content_type=None)
        except Exception as e:
            self.logger.warning("RemoteOK API failed: %s", e)
            return []

        if not isinstance(data, list):
            return []

        jobs = []
        for item in data:
            if not isinstance(item, dict):
                continue
            # First item is metadata, skip it
            if "id" not in item:
                continue

            # Check if it's an AI-related job
            tags = item.get("tags", [])
            position = item.get("position", "").lower()
            company = item.get("company", "").lower()

            ai_keywords = {"ai", "artificial intelligence", "machine learning", "ml",
                          "deep learning", "nlp", "computer vision", "data science",
                          "llm", "generative", "neural", "pytorch", "tensorflow"}

            is_ai = False
            for tag in (tags or []):
                if isinstance(tag, str) and tag.lower() in ai_keywords:
                    is_ai = True
                    break
            if not is_ai:
                for kw in ai_keywords:
                    if kw in position or kw in company:
                        is_ai = True
                        break

            if not is_ai:
                continue

            date_str = item.get("date", "")
            if not date_str:
                continue

            pub_date = normalize_to_iso(date_str)
            if not pub_date or not is_within_hours(pub_date, FRESHNESS_HOURS):
                continue

            job_url = item.get("url", "")
            if not job_url:
                slug = item.get("slug", "")
                job_url = f"https://remoteok.com/remote-jobs/{slug}" if slug else ""

            if not job_url or self.is_duplicate(job_url):
                continue

            entity = JobEntity(
                source=SourceInfo(name="RemoteOK", url=job_url),
                title=item.get("position", "Unknown"),
                company=item.get("company", "Unknown"),
                location=item.get("location", "Remote"),
                date=pub_date,
                is_remote=True,
                role_family=self._classify_role(item.get("position", "")),
                salary=item.get("salary", "") or "",
                description=(item.get("description", "") or "")[:500],
                apply_url=job_url,
            )
            self.mark_seen(job_url)
            jobs.append(entity)

        self.logger.info("RemoteOK: found %d fresh AI jobs.", len(jobs))
        return jobs

    # ── AI-Jobs.net (HTML scraping) ─────────────────────────────────

    async def _scrape_ai_jobs_net(self) -> List[JobEntity]:
        """Scrape AI-Jobs.net."""
        self.logger.info("Fetching jobs from AI-Jobs.net...")
        url = "https://ai-jobs.net/"

        try:
            resp = await self.client.get(url)
            html = await resp.text()
        except Exception as e:
            self.logger.warning("AI-Jobs.net failed: %s", e)
            return []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
        except Exception as e:
            self.logger.warning("HTML parse failed: %s", e)
            return []

        jobs = []
        # AI-Jobs.net uses article/job card elements
        for card in soup.select("article, .job-card, .job-listing, tr.job"):
            try:
                title_elem = card.select_one("h2 a, h3 a, .job-title a, td.job-title a")
                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                link = title_elem.get("href", "")
                if link and not link.startswith("http"):
                    link = f"https://ai-jobs.net{link}"

                company_elem = card.select_one(".company, .job-company, td.company")
                company = company_elem.get_text(strip=True) if company_elem else "Unknown"

                location_elem = card.select_one(".location, .job-location, td.location")
                location = location_elem.get_text(strip=True) if location_elem else ""

                date_elem = card.select_one("time, .date, .job-date, td.date")
                date_str = ""
                if date_elem:
                    date_str = date_elem.get("datetime", "") or date_elem.get_text(strip=True)

                pub_date = normalize_to_iso(date_str)
                if not pub_date or not is_within_hours(pub_date, FRESHNESS_HOURS):
                    continue

                if not link or self.is_duplicate(link):
                    continue

                is_remote = "remote" in (location or "").lower()

                entity = JobEntity(
                    source=SourceInfo(name="AI-Jobs.net", url=link),
                    title=title,
                    company=company,
                    location=location,
                    date=pub_date,
                    is_remote=is_remote,
                    role_family=self._classify_role(title),
                    description="",
                    apply_url=link,
                )
                self.mark_seen(link)
                jobs.append(entity)
            except Exception:
                continue

        self.logger.info("AI-Jobs.net: found %d fresh jobs.", len(jobs))
        return jobs

    def _classify_role(self, title: str) -> str:
        """Classify a job title into a role family."""
        title_lower = title.lower()
        if any(kw in title_lower for kw in ["engineer", "developer", "backend", "frontend", "fullstack", "sre", "devops"]):
            return "Engineering"
        if any(kw in title_lower for kw in ["research", "scientist", "phd"]):
            return "Research"
        if any(kw in title_lower for kw in ["data scientist", "data analyst", "analytics"]):
            return "Data Science"
        if any(kw in title_lower for kw in ["ml ", "machine learning", "deep learning"]):
            return "Machine Learning"
        if any(kw in title_lower for kw in ["product manager", "product lead"]):
            return "Product"
        if any(kw in title_lower for kw in ["design", "ux", "ui"]):
            return "Design"
        return "Engineering"
