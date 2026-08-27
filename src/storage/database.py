"""Async SQLite database layer for the GraphOne Intelligence Pipeline."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiosqlite

from config import DATABASE_PATH
from src.storage.models import (
    EntityMapping,
    JobEntity,
    NewsEntity,
    PaperEntity,
    ProductEntity,
    StartupEntity,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class Database:
    """Async SQLite database wrapper with full entity support."""

    def __init__(self, path: str = str(DATABASE_PATH)):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection: Optional[aiosqlite.Connection] = None

    async def __aenter__(self) -> "Database":
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()

    async def connect(self) -> None:
        if not self.connection:
            self.connection = await aiosqlite.connect(self.path)
            self.connection.row_factory = aiosqlite.Row

    async def close(self) -> None:
        if self.connection:
            await self.connection.close()
            self.connection = None

    async def initialize(self) -> None:
        """Create all tables."""
        if not self.connection:
            raise RuntimeError("Database not connected. Call connect() first.")

        logger.info("Initializing database at %s", self.path)

        await self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS startups (
                id TEXT PRIMARY KEY,
                schema_version TEXT,
                record_type TEXT,
                source_name TEXT,
                source_url TEXT UNIQUE,
                entity_name TEXT NOT NULL,
                description TEXT,
                employee_count INTEGER,
                founded_year INTEGER,
                location TEXT,
                funding_stage TEXT,
                total_funding TEXT,
                website TEXT,
                categories TEXT,
                collected_at TEXT
            );

            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                schema_version TEXT,
                record_type TEXT,
                source_name TEXT,
                source_url TEXT UNIQUE,
                product_name TEXT NOT NULL,
                startup_name TEXT,
                description TEXT,
                pricing_model TEXT,
                categories TEXT,
                collected_at TEXT
            );

            CREATE TABLE IF NOT EXISTS papers (
                id TEXT PRIMARY KEY,
                schema_version TEXT,
                record_type TEXT,
                source_name TEXT,
                source_url TEXT,
                title TEXT NOT NULL,
                authors TEXT,
                abstract TEXT,
                paper_url TEXT UNIQUE,
                github_url TEXT,
                github_stars INTEGER,
                published_date TEXT,
                categories TEXT,
                collected_at TEXT
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                schema_version TEXT,
                record_type TEXT,
                source_name TEXT,
                source_url TEXT UNIQUE,
                title TEXT NOT NULL,
                company TEXT,
                location TEXT,
                date TEXT,
                is_remote INTEGER,
                role_family TEXT,
                salary TEXT,
                description TEXT,
                apply_url TEXT,
                collected_at TEXT
            );

            CREATE TABLE IF NOT EXISTS news (
                id TEXT PRIMARY KEY,
                schema_version TEXT,
                record_type TEXT,
                source_name TEXT,
                source_url TEXT UNIQUE,
                title TEXT NOT NULL,
                author TEXT,
                published_date TEXT,
                summary TEXT,
                full_text TEXT,
                categories TEXT,
                collected_at TEXT
            );

            CREATE TABLE IF NOT EXISTS entity_mappings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                raw_name TEXT,
                canonical_name TEXT,
                confidence REAL,
                method TEXT,
                entity_type TEXT
            );

            CREATE TABLE IF NOT EXISTS seen_urls (
                url TEXT PRIMARY KEY,
                scraped_at TEXT
            );
        """)
        await self.connection.commit()
        logger.info("Database tables created successfully")

    # ── Insert Methods ──────────────────────────────────────────────

    async def insert_startup(self, entity: StartupEntity) -> None:
        await self.connection.execute(
            """INSERT OR IGNORE INTO startups 
               (id, schema_version, record_type, source_name, source_url,
                entity_name, description, employee_count, founded_year,
                location, funding_stage, total_funding, website, categories, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entity.dedup_id, entity.schemaVersion, entity.recordType,
                entity.source.name, entity.source.url,
                entity.entityName, entity.description, entity.employeeCount,
                entity.foundedYear, entity.location, entity.fundingStage,
                entity.totalFunding, entity.website,
                "; ".join(entity.categories), entity.collectedAt,
            ),
        )
        await self._mark_url(entity.source.url)
        await self.connection.commit()

    async def insert_product(self, entity: ProductEntity) -> None:
        await self.connection.execute(
            """INSERT OR IGNORE INTO products
               (id, schema_version, record_type, source_name, source_url,
                product_name, startup_name, description, pricing_model, categories, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entity.dedup_id, entity.schemaVersion, entity.recordType,
                entity.source.name, entity.source.url,
                entity.productName, entity.startupName, entity.description,
                entity.pricingModel, "; ".join(entity.categories), entity.collectedAt,
            ),
        )
        await self._mark_url(entity.source.url)
        await self.connection.commit()

    async def insert_paper(self, entity: PaperEntity) -> None:
        await self.connection.execute(
            """INSERT OR IGNORE INTO papers
               (id, schema_version, record_type, source_name, source_url,
                title, authors, abstract, paper_url, github_url, github_stars,
                published_date, categories, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entity.dedup_id, entity.schemaVersion, entity.recordType,
                entity.source.name, entity.source.url,
                entity.title, "; ".join(entity.authors), entity.abstract,
                entity.paper_url, entity.github_url, entity.github_stars,
                entity.published_date, "; ".join(entity.categories), entity.collectedAt,
            ),
        )
        await self._mark_url(entity.paper_url)
        await self.connection.commit()

    async def insert_job(self, entity: JobEntity) -> None:
        await self.connection.execute(
            """INSERT OR IGNORE INTO jobs
               (id, schema_version, record_type, source_name, source_url,
                title, company, location, date, is_remote, role_family,
                salary, description, apply_url, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entity.dedup_id, entity.schemaVersion, entity.recordType,
                entity.source.name, entity.source.url,
                entity.title, entity.company, entity.location,
                entity.date, int(entity.is_remote), entity.role_family,
                entity.salary, entity.description, entity.apply_url,
                entity.collectedAt,
            ),
        )
        await self._mark_url(entity.source.url)
        await self.connection.commit()

    async def insert_news(self, entity: NewsEntity) -> None:
        await self.connection.execute(
            """INSERT OR IGNORE INTO news
               (id, schema_version, record_type, source_name, source_url,
                title, author, published_date, summary, full_text, categories, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entity.dedup_id, entity.schemaVersion, entity.recordType,
                entity.source.name, entity.source.url,
                entity.title, entity.author, entity.published_date,
                entity.summary, entity.full_text,
                "; ".join(entity.categories), entity.collectedAt,
            ),
        )
        await self._mark_url(entity.source.url)
        await self.connection.commit()

    async def insert_entity_mapping(self, mapping: EntityMapping) -> None:
        await self.connection.execute(
            """INSERT INTO entity_mappings (raw_name, canonical_name, confidence, method, entity_type)
               VALUES (?, ?, ?, ?, ?)""",
            (mapping.raw_name, mapping.canonical_name, mapping.confidence,
             mapping.method, mapping.entity_type),
        )
        await self.connection.commit()

    async def _mark_url(self, url: str) -> None:
        if url:
            await self.connection.execute(
                "INSERT OR IGNORE INTO seen_urls (url, scraped_at) VALUES (?, ?)",
                (url, ""),
            )

    async def url_exists(self, url: str) -> bool:
        async with self.connection.execute(
            "SELECT 1 FROM seen_urls WHERE url = ?", (url,)
        ) as cursor:
            return (await cursor.fetchone()) is not None

    # ── Query Methods ───────────────────────────────────────────────

    async def _get_all(self, table: str) -> List[Dict[str, Any]]:
        async with self.connection.execute(f"SELECT * FROM {table}") as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_all_startups(self) -> List[Dict]:
        return await self._get_all("startups")

    async def get_all_products(self) -> List[Dict]:
        return await self._get_all("products")

    async def get_all_papers(self) -> List[Dict]:
        return await self._get_all("papers")

    async def get_all_jobs(self) -> List[Dict]:
        return await self._get_all("jobs")

    async def get_all_news(self) -> List[Dict]:
        return await self._get_all("news")

    async def get_all_mappings(self) -> List[Dict]:
        return await self._get_all("entity_mappings")

    async def get_counts(self) -> Dict[str, int]:
        tables = ["startups", "products", "papers", "jobs", "news", "entity_mappings"]
        counts = {}
        for table in tables:
            async with self.connection.execute(
                f"SELECT COUNT(*) as cnt FROM {table}"
            ) as cursor:
                row = await cursor.fetchone()
                counts[table] = row["cnt"] if row else 0
        return counts

    # ── Export ───────────────────────────────────────────────────────

    async def export_to_csv(self, output_dir: Path) -> None:
        """Export all tables to CSV files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        tables = ["startups", "products", "papers", "jobs", "news", "entity_mappings"]

        for table in tables:
            rows = await self._get_all(table)
            if not rows:
                logger.info("No data to export for %s", table)
                continue

            file_path = output_dir / f"{table}.csv"
            with open(file_path, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            logger.info("Exported %d rows to %s", len(rows), file_path)
