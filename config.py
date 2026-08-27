"""
Central configuration for the GraphOne Intelligence Pipeline.
All settings are loaded from environment variables with sensible defaults.
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ───────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "output")))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "pipeline_v2.db")))

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ── LLM API Keys (Free Tiers) ──────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

# ── LLM Model Configuration ────────────────────────────────────────
LLM_MODELS = [
    {
        "name": "gemini-flash",
        "provider": "gemini",
        "model_id": "gemini-2.0-flash",
        "api_key_env": "GEMINI_API_KEY",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "max_tokens": 8192,
        "context_window": 1_000_000,
        "rpm_limit": 15,
    },
    {
        "name": "groq-llama",
        "provider": "groq",
        "model_id": "llama-3.3-70b-versatile",
        "api_key_env": "GROQ_API_KEY",
        "base_url": "https://api.groq.com/openai/v1",
        "max_tokens": 8192,
        "context_window": 128_000,
        "rpm_limit": 30,
    },
    {
        "name": "deepseek-chat",
        "provider": "deepseek",
        "model_id": "deepseek-chat",
        "api_key_env": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com/v1",
        "max_tokens": 8192,
        "context_window": 64_000,
        "rpm_limit": 60,
    },
]

# ── GitHub ──────────────────────────────────────────────────────────
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

# ── Concurrency & Rate Limits ──────────────────────────────────────
MAX_CONCURRENT_REQUESTS = int(os.getenv("MAX_CONCURRENT_REQUESTS", "50"))
RATE_LIMIT_PER_SECOND = int(os.getenv("RATE_LIMIT_PER_SECOND", "10"))
REQUEST_TIMEOUT = 30  # seconds
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2  # exponential backoff base
RETRY_JITTER_MAX = 1.0  # max jitter in seconds

# ── Scraping Targets ───────────────────────────────────────────────
NEWS_SOURCES = [
    {
        "name": "VentureBeat AI",
        "url": "https://venturebeat.com/category/ai/",
        "rss": "https://venturebeat.com/category/ai/feed/",
    },
    {
        "name": "TechCrunch AI",
        "url": "https://techcrunch.com/category/artificial-intelligence/",
        "rss": "https://techcrunch.com/category/artificial-intelligence/feed/",
    },
    {
        "name": "The Verge AI",
        "url": "https://www.theverge.com/ai-artificial-intelligence",
        "rss": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    },
    {
        "name": "AI News",
        "url": "https://www.artificialintelligence-news.com/",
        "rss": "https://www.artificialintelligence-news.com/feed/",
    },
    {
        "name": "MIT Technology Review AI",
        "url": "https://www.technologyreview.com/topic/artificial-intelligence/",
        "rss": "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    },
]

JOB_BOARDS = [
    {
        "name": "AI-Jobs.net",
        "url": "https://ai-jobs.net/",
        "type": "html",
    },
    {
        "name": "RemoteOK AI",
        "url": "https://remoteok.com/remote-ai-jobs",
        "type": "json_api",
        "api_url": "https://remoteok.com/api",
    },
    {
        "name": "Indeed AI Jobs",
        "url": "https://www.indeed.com/jobs?q=artificial+intelligence&fromage=1",
        "type": "html",
    },
    {
        "name": "Wellfound AI",
        "url": "https://wellfound.com/role/r/artificial-intelligence",
        "type": "html",
    },
    {
        "name": "LinkedIn AI Jobs",
        "url": "https://www.linkedin.com/jobs/search/?keywords=artificial%20intelligence&f_TPR=r86400",
        "type": "html",
    },
]

# ── Schema Version ──────────────────────────────────────────────────
SCHEMA_VERSION = "1.0"

# ── Freshness ───────────────────────────────────────────────────────
FRESHNESS_HOURS = 168  # Only ingest content from the last N hours

# ── Minimum Targets ─────────────────────────────────────────────────
MIN_STARTUPS = 1000
MIN_PRODUCTS = 1000
MIN_PAPERS = 1000
