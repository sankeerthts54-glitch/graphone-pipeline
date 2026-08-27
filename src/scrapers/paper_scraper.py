"""
Paper scraper — Arxiv API + GitHub stars.

Uses the Arxiv REST API (Atom XML) for bulk paper metadata across
cs.AI, cs.LG, cs.CL, and cs.CV categories. Fetches GitHub star
counts via the GitHub API for papers that have associated repositories.
"""

import asyncio
import re
import xml.etree.ElementTree as ET
from typing import List, Optional, Any
from datetime import datetime, timezone

from config import GITHUB_TOKEN
from src.scrapers.base_scraper import BaseScraper
from src.storage.models import PaperEntity, SourceInfo
from src.utils.date_parser import normalize_to_iso
from src.utils.logger import get_logger

logger = get_logger(__name__)

ARXIV_API = "http://export.arxiv.org/api/query"
ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom"}
GITHUB_API = "https://api.github.com/repos"


class PaperScraper(BaseScraper):
    """Scrapes AI research papers from Arxiv with optional GitHub metrics."""

    async def scrape(self) -> List[PaperEntity]:
        self.logger.info("Starting paper scraping from Arxiv API...")
        papers: List[PaperEntity] = []
        target = 1100
        sem = asyncio.Semaphore(5)  # Arxiv rate-limits aggressively

        query = "cat:cs.AI+OR+cat:cs.LG+OR+cat:cs.CL+OR+cat:cs.CV"

        async def fetch_batch(start: int) -> str:
            """Fetch a batch of papers from Arxiv."""
            url = f"{ARXIV_API}?search_query={query}&start={start}&max_results=100&sortBy=submittedDate&sortOrder=descending"
            try:
                resp = await self.client.get(url)
                # resp is an aiohttp.ClientResponse
                text = await resp.text()
                return text
            except Exception as e:
                self.logger.debug("Arxiv fetch at start=%d failed: %s", start, e)
                return ""

        # Fetch 12 batches of 100 = 1200 papers
        tasks = []
        for start in range(0, 1200, 100):
            tasks.append(self._fetch_with_sem(sem, fetch_batch, start))
            # Arxiv requires 3s delay between requests
            await asyncio.sleep(3)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for res in results:
            if isinstance(res, Exception) or not res:
                continue
            parsed = self._parse_arxiv_xml(res)
            for p in parsed:
                if len(papers) >= target:
                    break
                if not self.is_duplicate(p.paper_url):
                    self.mark_seen(p.paper_url)
                    papers.append(p)

        # Optionally fetch GitHub stars for papers with repo links
        papers = await self._enrich_github_stars(papers)

        self.logger.info(
            "Scraped %d papers (%d with GitHub repos).",
            len(papers),
            sum(1 for p in papers if p.github_url),
        )
        return papers

    async def _fetch_with_sem(self, sem: asyncio.Semaphore, coro, *args) -> Any:
        async with sem:
            return await coro(*args)

    def _parse_arxiv_xml(self, xml_string: str) -> List[PaperEntity]:
        """Parse Arxiv Atom XML into PaperEntity list."""
        results = []
        try:
            root = ET.fromstring(xml_string)
            for entry in root.findall("atom:entry", ARXIV_NS):
                title_elem = entry.find("atom:title", ARXIV_NS)
                abstract_elem = entry.find("atom:summary", ARXIV_NS)
                published_elem = entry.find("atom:published", ARXIV_NS)

                # Get the abstract page link (rel=alternate)
                paper_url = ""
                for link in entry.findall("atom:link", ARXIV_NS):
                    if link.attrib.get("rel") == "alternate":
                        paper_url = link.attrib.get("href", "")
                        break
                if not paper_url:
                    # Use the id as URL
                    id_elem = entry.find("atom:id", ARXIV_NS)
                    paper_url = id_elem.text.strip() if id_elem is not None else ""

                if not paper_url:
                    continue

                # Authors
                authors = []
                for author in entry.findall("atom:author", ARXIV_NS):
                    name_elem = author.find("atom:name", ARXIV_NS)
                    if name_elem is not None and name_elem.text:
                        authors.append(name_elem.text.strip())

                # Categories
                categories = []
                for cat in entry.findall("atom:category", ARXIV_NS):
                    term = cat.attrib.get("term", "")
                    if term:
                        categories.append(term)

                title = ""
                if title_elem is not None and title_elem.text:
                    title = " ".join(title_elem.text.strip().split())

                abstract = ""
                if abstract_elem is not None and abstract_elem.text:
                    abstract = " ".join(abstract_elem.text.strip().split())

                pub_date = ""
                if published_elem is not None and published_elem.text:
                    pub_date = published_elem.text.strip()

                # Look for GitHub links in abstract
                github_url = self._extract_github_url(abstract)

                entity = PaperEntity(
                    source=SourceInfo(name="Arxiv", url=paper_url),
                    title=title,
                    authors=authors,
                    abstract=abstract,
                    paper_url=paper_url,
                    github_url=github_url,
                    github_stars=None,
                    published_date=pub_date or datetime.now(timezone.utc).isoformat(),
                    categories=categories,
                )
                results.append(entity)
        except ET.ParseError as e:
            self.logger.error("XML parse error: %s", e)
        return results

    def _extract_github_url(self, text: str) -> Optional[str]:
        """Extract GitHub repository URL from text."""
        pattern = r"https?://github\.com/[\w\-\.]+/[\w\-\.]+"
        match = re.search(pattern, text)
        return match.group(0) if match else None

    async def _enrich_github_stars(self, papers: List[PaperEntity]) -> List[PaperEntity]:
        """Fetch GitHub star counts for papers with repo links."""
        github_papers = [p for p in papers if p.github_url]
        if not github_papers:
            return papers

        self.logger.info("Fetching GitHub stars for %d repos...", len(github_papers))
        sem = asyncio.Semaphore(5)  # Be gentle with GitHub API

        headers = {"Accept": "application/vnd.github.v3+json"}
        if GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

        async def fetch_stars(paper: PaperEntity) -> None:
            """Fetch star count for a single paper's GitHub repo."""
            try:
                # Extract owner/repo from URL
                url = paper.github_url
                parts = url.rstrip("/").split("/")
                if len(parts) < 5:
                    return
                owner, repo = parts[-2], parts[-1]
                api_url = f"{GITHUB_API}/{owner}/{repo}"

                async with sem:
                    resp = await self.client.get(api_url, headers=headers)
                    data = await resp.json()
                    if isinstance(data, dict) and "stargazers_count" in data:
                        paper.github_stars = data["stargazers_count"]
            except Exception as e:
                self.logger.debug("GitHub stars fetch failed for %s: %s", paper.github_url, e)

        # Limit to first 200 to avoid rate limits (unauthenticated: 60/hr)
        max_github = 200 if GITHUB_TOKEN else 50
        tasks = [fetch_stars(p) for p in github_papers[:max_github]]
        await asyncio.gather(*tasks, return_exceptions=True)

        return papers
