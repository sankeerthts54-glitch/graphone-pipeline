# Phase VI: Architecture & Scaling Strategy
## GraphOne Intelligence Pipeline

This document outlines the technical design, anti-bot strategies, and scaling roadmap to push this pipeline from its current 1,000-record capacity to 500,000+ records in production.

---

## 1. Current Architecture Overview

The pipeline is built on a modular, async-first architecture using Python `asyncio` and `aiohttp`.

*   **Scrapers (`src.scrapers`)**: Abstracted via `BaseScraper`. Sources are isolated, meaning failure in one domain (e.g., Arxiv) does not interrupt another (e.g., RemoteOK).
*   **Rate Limiting & HTTP (`src.utils.http_client`)**: Built-in exponential backoff, jitter, domain-specific concurrency limits, and retry queues.
*   **LLM Orchestrator (`src.llm.orchestrator`)**: A fault-tolerant fallback chain (Gemini Flash -> Groq Llama 3 -> DeepSeek) ensuring extraction completes even if one API experiences downtime.
*   **Entity Resolution (`src.resolver.entity_resolver`)**: Multi-stage resolution (Exact Match -> Normalized Match -> Fuzzy Match via RapidFuzz) to unify disparate data sources into a canonical knowledge graph.
*   **Storage (`src.storage.database`)**: Asynchronous SQLite (`aiosqlite`) mapping directly to flat CSV structures for zero-friction export.

---

## 2. Scaling Strategy: Reaching 500,000+ Records

To safely scale this architecture by 500x, several structural upgrades are required.

### A. Distributed Crawling
A single machine will quickly face IP bans and network bottlenecks.
*   **Worker Queues**: Transition from `asyncio.gather` to a distributed task queue like **Celery** or **RabbitMQ**.
*   **Proxy Rotation**: Integrate commercial proxy networks (e.g., BrightData or Oxylabs). Use sticky sessions per domain to maintain session state while rotating IPs globally.
*   **Headless Clusters**: Deploy a Kubernetes cluster running Playwright instances. Use tools like `browserless.io` to manage headless Chrome pools dynamically based on scraping load.

### B. Storage & Database Migration
SQLite is sufficient for ~100k records but lacks concurrent write performance.
*   **Relational Database**: Migrate to **PostgreSQL**. Use `asyncpg` for high-throughput concurrent inserts.
*   **Vector Database**: As entity descriptions grow, fuzzy string matching (Levenshtein) becomes O(N^2). Transition to vector embeddings (e.g., using `sentence-transformers`) stored in **Pinecone** or **Milvus** for O(1) semantic deduplication and entity resolution.
*   **Blob Storage**: Store raw HTML/JSON responses in AWS S3 before processing. This allows reprocessing logic changes without re-scraping the web.

### C. Advanced Entity Resolution
At 500k records, the chance of name collisions (e.g., two startups named "Apollo") approaches 100%.
*   **Multi-Dimensional Resolution**: Move beyond name-matching. Resolve entities using a weighted composite score of: Name (Fuzzy) + Location + Founder Names + Founded Year.
*   **Graph Database**: Represent mappings in **Neo4j** or **Amazon Neptune** to visualize and traverse edge conflicts before merging nodes.

---

## 3. Handling 413 (Payload Too Large) and 429 (Too Many Requests)

As scrape volume increases, HTTP errors become guarantees, not edge cases.

### Strategy for 429 (Too Many Requests)
Currently handled via `utils/http_client.py`, but requires deeper logic at scale:
1.  **Global Rate Limiter (Redis)**: Implement a token-bucket rate limiter via Redis. Instead of local `asyncio.Semaphore` per machine, coordinate API usage across the entire cluster.
2.  **Respecting `Retry-After`**: Automatically parse the HTTP `Retry-After` header. If an API requests a 60-second cooldown, the domain-specific queue is paused globally for exactly 60 seconds.
3.  **Dynamic Backoff Profiles**: 
    *   *Hard limits* (e.g., GitHub API's 5000/hr) -> Strict bucket.
    *   *Soft limits* (e.g., undocumented limits on Crunchbase) -> Adaptive backoff (increase delay by 1.5x on every 429, decrease by 1.1x on every 200 OK).

### Strategy for 413 (Payload Too Large)
Common when using LLMs for extraction on massive articles or raw HTML.
1.  **Semantic Chunking**: Instead of relying purely on character counts, use an NLP tokenizer (`tiktoken` for OpenAI, or `sentencepiece`) to chunk payloads precisely to the LLM's context window.
2.  **Map-Reduce Extraction**: 
    *   *Map*: Chunk a massive document into 5 pieces. Run LLM extraction on each piece independently.
    *   *Reduce*: Feed the 5 JSON outputs back into the LLM to synthesize a final canonical entity.
3.  **HTML Stripping**: Before sending to the LLM, pass the HTML through `BeautifulSoup` and `Readability.js` to strip DOM noise, navbars, and scripts, reducing token counts by up to 80%.

---

## 4. Operational Monitoring

At 500k+ scale, silent failures are catastrophic.
*   **Telemetry**: Instrument all scrapers with Prometheus metrics. Track `pages_scraped_per_minute`, `429_error_rate`, and `llm_fallback_triggers`.
*   **Alerting**: PagerDuty alerts if the success rate of any specific scraper drops below 95% over a 10-minute window, indicating a likely DOM structure change or shadow-ban.
