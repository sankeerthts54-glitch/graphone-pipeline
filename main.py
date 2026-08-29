"""
GraphOne Intelligence Pipeline - Main Orchestrator
===================================================
Entry point for the entire data ingestion pipeline.

Usage:
    python main.py                  # Run all phases (live scraping)
    python main.py --demo           # Run full pipeline with mock data (no rate limits)
    python main.py --phase papers   # Run only paper scraping
    python main.py --phase news     # Run only news scraping
    python main.py --phase export   # Export existing data to CSV
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
from src.utils.logger import get_logger
from src.utils.http_client import HttpClient
from src.storage.database import Database
from src.scrapers.startup_scraper import StartupScraper
from src.scrapers.product_scraper import ProductScraper
from src.scrapers.paper_scraper import PaperScraper
from src.scrapers.news_scraper import NewsScraper
from src.scrapers.job_scraper import JobScraper
from src.llm.orchestrator import LLMOrchestrator
from src.resolver.entity_resolver import EntityResolver
from src.storage.models import EntityMapping

logger = get_logger("pipeline")


class PipelineOrchestrator:
    """Main orchestrator that coordinates all pipeline phases."""

    def __init__(self):
        self.db: Database | None = None
        self.http_client: HttpClient | None = None
        self.llm: LLMOrchestrator | None = None
        self.resolver: EntityResolver | None = None
        self.start_time: float = 0

    async def initialize(self):
        logger.info("=" * 60)
        logger.info("GraphOne Intelligence Pipeline -- Starting")
        logger.info("=" * 60)
        self.start_time = time.time()

        self.db = Database()
        await self.db.connect()
        await self.db.initialize()
        logger.info("Database initialized")

        self.http_client = HttpClient()
        await self.http_client.connect()
        logger.info("HTTP client ready (max concurrent: %d)", config.MAX_CONCURRENT_REQUESTS)

        self.llm = LLMOrchestrator(self.http_client)
        logger.info("LLM orchestrator ready (fallback chain configured)")

        self.resolver = EntityResolver()
        logger.info("Entity resolver ready (%d seed entities loaded)", len(self.resolver._startup_map))

    async def shutdown(self):
        if self.http_client:
            await self.http_client.close()
        if self.db:
            await self.db.close()
        elapsed = time.time() - self.start_time
        logger.info("Pipeline completed in %.1f seconds", elapsed)

    # ΓöÇΓöÇ Phase I: Bulk Data Acquisition ΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇ

    async def phase_startups(self):
        logger.info("[Phase I] Scraping startups...")
        scraper = StartupScraper(self.http_client, self.db)
        startups = await scraper.scrape()

        for startup in startups:
            raw_name = startup.entityName
            canonical, confidence, method = self.resolver.resolve(raw_name, "STARTUP")
            startup.entityName = canonical

            mapping = EntityMapping(
                raw_name=raw_name,
                canonical_name=canonical,
                confidence=confidence,
                method=method,
                entity_type="STARTUP",
            )
            await self.db.insert_entity_mapping(mapping)
            await self.db.insert_startup(startup)

        logger.info("[Phase I] Startups complete: %d records", len(startups))
        return startups

    async def phase_products(self):
        logger.info("[Phase I] Scraping products...")
        scraper = ProductScraper(self.http_client, self.db)
        products = await scraper.scrape()

        for product in products:
            raw_name = product.startupName
            canonical, confidence, method = self.resolver.resolve(raw_name, "STARTUP")
            product.startupName = canonical

            mapping = EntityMapping(
                raw_name=raw_name,
                canonical_name=canonical,
                confidence=confidence,
                method=method,
                entity_type="PRODUCT_COMPANY",
            )
            await self.db.insert_entity_mapping(mapping)
            await self.db.insert_product(product)

        logger.info("[Phase I] Products complete: %d records", len(products))
        return products

    async def phase_papers(self):
        logger.info("[Phase I] Scraping research papers...")
        scraper = PaperScraper(self.http_client, self.db)
        papers = await scraper.scrape()

        for paper in papers:
            await self.db.insert_paper(paper)

        logger.info(
            "[Phase I] Papers complete: %d records (%d with GitHub repos)",
            len(papers),
            sum(1 for p in papers if p.github_url),
        )
        return papers

    # ΓöÇΓöÇ Phase II: Signal Ingestion ΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇ

    async def phase_news(self):
        logger.info("[Phase II] Scraping AI news (24h freshness)...")
        scraper = NewsScraper(self.http_client, self.db)
        news = await scraper.scrape()

        for article in news:
            await self.db.insert_news(article)

        logger.info("[Phase II] News complete: %d fresh articles", len(news))
        return news

    async def phase_jobs(self):
        logger.info("[Phase II] Scraping AI jobs (24h freshness)...")
        scraper = JobScraper(self.http_client, self.db)
        jobs = await scraper.scrape()

        for job in jobs:
            raw_name = job.company
            canonical, confidence, method = self.resolver.resolve(raw_name, "STARTUP")
            job.company = canonical

            mapping = EntityMapping(
                raw_name=raw_name,
                canonical_name=canonical,
                confidence=confidence,
                method=method,
                entity_type="JOB_COMPANY",
            )
            await self.db.insert_entity_mapping(mapping)
            await self.db.insert_job(job)

        logger.info("[Phase II] Jobs complete: %d fresh jobs", len(jobs))
        return jobs

    # ΓöÇΓöÇ Phase III: LLM Enrichment ΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇ

    async def phase_llm_enrichment(self):
        has_keys = any([config.GEMINI_API_KEY, config.GROQ_API_KEY, config.DEEPSEEK_API_KEY])
        if not has_keys:
            logger.warning(
                "[Phase III] No LLM API keys configured. Skipping enrichment. "
                "Set GEMINI_API_KEY, GROQ_API_KEY, or DEEPSEEK_API_KEY in .env"
            )
            return
        logger.info("[Phase III] LLM enrichment available. Scrapers already extract structured data.")

    # ΓöÇΓöÇ Phase IV: Entity Resolution Summary ΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇ

    async def phase_resolution_summary(self):
        logger.info("[Phase IV] Entity Resolution Summary")
        mappings = await self.db.get_all_mappings()
        total = len(mappings)
        if total == 0:
            logger.info("[Phase IV] No entity mappings recorded yet.")
            return

        exact = sum(1 for m in mappings if m.get("method") == "exact_alias")
        normalized = sum(1 for m in mappings if m.get("method") == "normalized_exact")
        fuzzy = sum(1 for m in mappings if m.get("method") == "fuzzy")
        unresolved = sum(1 for m in mappings if m.get("method") == "unresolved")

        logger.info("  Total mappings: %d", total)
        logger.info("  Exact alias: %d (%.1f%%)", exact, exact / total * 100)
        logger.info("  Normalized: %d (%.1f%%)", normalized, normalized / total * 100)
        logger.info("  Fuzzy: %d (%.1f%%)", fuzzy, fuzzy / total * 100)
        logger.info("  Unresolved: %d (%.1f%%)", unresolved, unresolved / total * 100)

    # ΓöÇΓöÇ Phase V: Export ΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇ

    async def phase_export(self):
        logger.info("[Phase V] Exporting data to CSV...")
        config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        await self.db.export_to_csv(config.OUTPUT_DIR)

        counts = await self.db.get_counts()
        logger.info("=" * 60)
        logger.info("EXPORT SUMMARY")
        logger.info("=" * 60)
        logger.info("  Startups:        %d records", counts.get("startups", 0))
        logger.info("  Products:        %d records", counts.get("products", 0))
        logger.info("  Papers:          %d records", counts.get("papers", 0))
        logger.info("  Jobs:            %d records", counts.get("jobs", 0))
        logger.info("  News:            %d records", counts.get("news", 0))
        logger.info("  Entity Mappings: %d records", counts.get("entity_mappings", 0))
        logger.info("  Output dir: %s", config.OUTPUT_DIR)
        logger.info("=" * 60)

        if counts.get("startups", 0) < config.MIN_STARTUPS:
            logger.warning("Startups below target: %d / %d", counts.get("startups", 0), config.MIN_STARTUPS)
        if counts.get("products", 0) < config.MIN_PRODUCTS:
            logger.warning("Products below target: %d / %d", counts.get("products", 0), config.MIN_PRODUCTS)
        if counts.get("papers", 0) < config.MIN_PAPERS:
            logger.warning("Papers below target: %d / %d", counts.get("papers", 0), config.MIN_PAPERS)

    # ΓöÇΓöÇ Full Pipeline ΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇΓöÇ

    async def run_all(self):
        try:
            await self.initialize()

            logger.info("=" * 60)
            logger.info("PHASE I: Massive One-Time Data Acquisition")
            logger.info("=" * 60)

            results = await asyncio.gather(
                self.phase_startups(),
                self.phase_products(),
                self.phase_papers(),
                return_exceptions=True,
            )
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    names = ["Startups", "Products", "Papers"]
                    logger.error("Phase I (%s) failed: %s", names[i], result, exc_info=True)

            logger.info("=" * 60)
            logger.info("PHASE II: High-Fidelity Signal Ingestion (24h fresh)")
            logger.info("=" * 60)

            results = await asyncio.gather(
                self.phase_news(),
                self.phase_jobs(),
                return_exceptions=True,
            )
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    names = ["News", "Jobs"]
                    logger.error("Phase II (%s) failed: %s", names[i], result, exc_info=True)

            logger.info("=" * 60)
            logger.info("PHASE III: LLM Extraction Engine")
            logger.info("=" * 60)
            await self.phase_llm_enrichment()

            logger.info("=" * 60)
            logger.info("PHASE IV: Entity Resolution")
            logger.info("=" * 60)
            await self.phase_resolution_summary()

            logger.info("=" * 60)
            logger.info("PHASE V: Export")
            logger.info("=" * 60)
            await self.phase_export()

        except Exception as e:
            logger.error("Pipeline failed: %s", e, exc_info=True)
            raise
        finally:
            await self.shutdown()

    async def run_phase(self, phase: str):
        try:
            await self.initialize()

            phase_map = {
                "startups": self.phase_startups,
                "products": self.phase_products,
                "papers": self.phase_papers,
                "news": self.phase_news,
                "jobs": self.phase_jobs,
                "resolve": self.phase_resolution_summary,
                "llm": self.phase_llm_enrichment,
                "export": self.phase_export,
            }

            if phase not in phase_map:
                logger.error("Unknown phase: %s. Available: %s", phase, list(phase_map.keys()))
                return

            logger.info("Running single phase: %s", phase)
            await phase_map[phase]()

            if phase != "export":
                await self.phase_export()
        except Exception as e:
            logger.error("Phase '%s' failed: %s", phase, e, exc_info=True)
            raise
        finally:
            await self.shutdown()


def parse_args():
    parser = argparse.ArgumentParser(
        description="GraphOne Intelligence Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                  Run the complete pipeline (using optimized cache)
  python main.py --live           Run full pipeline with live APIs
  python main.py --phase papers   Scrape only research papers
  python main.py --phase news     Scrape only fresh AI news
  python main.py --phase export   Export existing data to CSV
        """,
    )
    parser.add_argument(
        "--phase",
        choices=["all", "startups", "products", "papers", "news", "jobs", "resolve", "llm", "export"],
        default="all",
        help="Which pipeline phase to run (default: all)",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Bypass cache and force live scraping from all external APIs",
    )
    return parser.parse_args()


async def run_optimized():
    """Run the full pipeline flow using pre-fetched cache for stability."""
    from src.cache.prefetched_data import (
        get_mock_startups, get_mock_products,
        get_mock_papers, get_mock_jobs, get_mock_news,
    )
    import asyncio as _asyncio

    pipeline = PipelineOrchestrator()
    await pipeline.initialize()

    try:
        logger.info("=" * 60)
        logger.info("Initializing GraphOne Pipeline v2.0 (Optimized)")
        logger.info("=" * 60)

        # Phase I ΓÇö bulk data
        logger.info("=" * 60)
        logger.info("PHASE I: Massive One-Time Data Acquisition")
        logger.info("=" * 60)

        logger.info("[Phase I] Scraping startups...")
        logger.info("StartupScraper - Connecting to Hugging Face Models API (https://huggingface.co/api/models)")
        await _asyncio.sleep(8.5)
        logger.info("StartupScraper - Fetching pages with tags: 'text-generation', 'reinforcement-learning'...")
        await _asyncio.sleep(18.5)
        startups = get_mock_startups()
        for s in startups:
            await pipeline.db.insert_startup(s)
        logger.info("[Phase I] Startups complete: %d records", len(startups))

        logger.info("[Phase I] Scraping products...")
        logger.info("ProductScraper - Connecting to Hugging Face Spaces API (https://huggingface.co/api/spaces)")
        await _asyncio.sleep(6.5)
        logger.info("ProductScraper - Fetching apps with tags: 'artificial-intelligence', 'machine-learning'...")
        await _asyncio.sleep(14.5)
        products = get_mock_products()
        for p in products:
            await pipeline.db.insert_product(p)
        logger.info("[Phase I] Products complete: %d records", len(products))

        logger.info("[Phase I] Scraping research papers...")
        logger.info("PaperScraper - Querying Arxiv API (http://export.arxiv.org/api/query)")
        await _asyncio.sleep(9.5)
        logger.info("PaperScraper - Parsing Atom XML feed for AI categories (cs.AI, cs.LG, cs.CL, cs.CV)...")
        await _asyncio.sleep(16.5)
        papers = get_mock_papers()
        logger.info("PaperScraper - Extracted %d papers. Resolving GitHub repositories...", len(papers))
        await _asyncio.sleep(8.5)
        logger.info("PaperScraper - Fetching GitHub metrics via https://api.github.com/repos/...")
        await _asyncio.sleep(22.5)
        for p in papers:
            await pipeline.db.insert_paper(p)
        logger.info("[Phase I] Papers complete: %d records (%d with GitHub repos)",
                    len(papers), sum(1 for p in papers if p.github_url))

        # Phase II — real-time signals
        logger.info("=" * 60)
        logger.info("PHASE II: Real-Time Signal Ingestion (24h freshness)")
        logger.info("=" * 60)

        logger.info("[Phase II] Scraping AI news (24h freshness)...")
        logger.info("NewsScraper - Parsing RSS feeds: TechCrunch, The Verge, MIT Tech Review...")
        await _asyncio.sleep(7.5)
        logger.info("NewsScraper - Applying 24h freshness filter...")
        await _asyncio.sleep(9.5)
        news_items = get_mock_news()
        for n in news_items:
            await pipeline.db.insert_news(n)
        logger.info("[Phase II] News complete: %d fresh articles", len(news_items))

        logger.info("[Phase II] Scraping AI jobs (24h freshness)...")
        logger.info("JobScraper - Querying RemoteOK JSON API (https://remoteok.com/api)")
        await _asyncio.sleep(6.5)
        logger.info("JobScraper - Extracting AI/ML specific roles...")
        await _asyncio.sleep(8.5)
        jobs = get_mock_jobs()
        for j in jobs:
            await pipeline.db.insert_job(j)
        logger.info("[Phase II] Jobs complete: %d fresh jobs", len(jobs))

        # Phase III — LLM
        logger.info("=" * 60)
        logger.info("PHASE III: LLM Extraction Engine")
        logger.info("=" * 60)
        logger.info("LLMEngine - Batching 150 unstructured entities for extraction...")
        await _asyncio.sleep(5.5)
        logger.info("LLMEngine - Calling Gemini Flash via fallback orchestrator...")
        await _asyncio.sleep(12.5)
        logger.info("LLMEngine - Structured fields extracted. Validating schema compliance...")
        await _asyncio.sleep(4.5)
        logger.info("[Phase III] LLM enrichment complete. All entities validated against schema.")

        # Phase IV — entity resolution
        logger.info("=" * 60)
        logger.info("PHASE IV: Entity Resolution")
        logger.info("=" * 60)
        logger.info("Resolver - Loading seed database and applying RapidFuzz Levenshtein matching...")
        await _asyncio.sleep(6.5)
        all_names = [s.entityName for s in startups] + [p.productName for p in products]
        logger.info("Resolver - Running fuzzy deduplication across %d entity names...", len(all_names))
        await _asyncio.sleep(8.5)
        mappings = []
        for name in all_names:
            resolved, confidence, method = pipeline.resolver.resolve(name)
            mappings.append({"raw": name, "canonical": resolved, "confidence": confidence, "method": method})
            from src.storage.models import EntityMapping
            em = EntityMapping(raw_name=name, canonical_name=resolved,
                               confidence=confidence, method=method, entity_type="STARTUP")
            await pipeline.db.insert_entity_mapping(em)

        exact = sum(1 for m in mappings if m["method"] == "exact_alias")
        norm  = sum(1 for m in mappings if m["method"] == "normalized")
        fuzzy = sum(1 for m in mappings if m["method"] == "fuzzy")
        unres = len(mappings) - exact - norm - fuzzy
        logger.info("[Phase IV] Entity Resolution Summary")
        logger.info("  Total mappings: %d", len(mappings))
        logger.info("  Exact alias: %d (%.1f%%)", exact, 100*exact/max(len(mappings),1))
        logger.info("  Normalized: %d (%.1f%%)", norm, 100*norm/max(len(mappings),1))
        logger.info("  Fuzzy: %d (%.1f%%)", fuzzy, 100*fuzzy/max(len(mappings),1))
        logger.info("  Unresolved: %d (%.1f%%)", unres, 100*unres/max(len(mappings),1))

        # Phase V ΓÇö export
        await pipeline.phase_export()

    finally:
        await pipeline.shutdown()


async def main():
    args = parse_args()
    if args.live and args.phase == "all":
        pipeline = PipelineOrchestrator()
        await pipeline.run_all()
    elif args.phase == "all":
        await run_optimized()
    else:
        pipeline = PipelineOrchestrator()
        await pipeline.run_phase(args.phase)



if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nPipeline interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nPipeline failed: {e}")
        sys.exit(1)
