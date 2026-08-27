# GraphOne Intelligence Pipeline — Technical Architecture

## 1. Scale Strategy (500K+ Records)
- **Horizontal Scaling:**
  - Async pipeline with configurable concurrency (using `asyncio.Semaphore`).
  - Pagination-based scraping designed to be stateless and resumable from any point.
  - Database-backed deduplication using an indexed `seen_urls` table with fast URL hashing.
  - Each scraper instance runs independently without tight coupling.
  - To scale to 500k+ records: Deploy multiple instances across containerized environments (e.g., Kubernetes), partitioning work by source or page range.
  - Use a message queue (e.g., Redis, RabbitMQ, Kafka) for distributed work distribution in production.
  - The current architecture scales linearly: adding more worker nodes equals higher throughput.
  - Robust rate limiting at the scraper level prevents source blocking, regardless of scale.

## 2. Handling 413s & 429s
- **429 Too Many Requests:**
  - **Exponential Backoff:** Wait times are calculated as `wait = base^attempt * (1 + random_jitter)` to avoid thundering herds.
  - **Header Respect:** Automatically respects the `Retry-After` header when provided by the API.
  - **Per-model Tracking:** Monitors rate limits per LLM provider. Switches to a fallback model when the primary one is rate-limited.
  - **Token Bucket Rate Limiter:** Prevents bursting and ensures smooth request flow.
- **413 Payload Too Large:**
  - **Content Pre-processing:** `ContentChunker` pre-processes all content before making any LLM calls.
  - **Token Estimation:** Fast token estimation using `tiktoken` (with the `cl100k_base` encoding).
  - **Smart Truncation:** Preserves semantic density by prioritizing headers, first/last paragraphs, and metadata over the middle fluff.
  - **Progressive Reduction:** If a 413 error still occurs, the token budget is reduced by 50% and the request is retried.
  - **Multi-tier Fallback:** Leverages different models with varying context windows (e.g., Gemini 1M > Groq 128K > DeepSeek 64K).

## 3. Freshness Tracking
- **Deduplication:** Uses content-addressed URL hashing stored in an SQLite `seen_urls` table.
- **Pre-flight Checks:** Every URL is checked before processing via a `url_exists()` query.
- **Distributed Ready:** For a distributed deployment, this can be seamlessly migrated to Redis for cross-node deduplication.
- **Strict Filters:** News and Jobs pipelines utilize a strict 24-hour freshness filter (`is_within_hours()`).
- **Date Normalization:** Robust parsing handles relative dates, varying formats, and timezone differences.
- **Heuristics:** For undated content, compares content hashes or relies on page modification headers (`Last-Modified`).
- **Incremental Processing:** Pipeline is designed to process only new URLs on successive runs.

## 4. Storage Strategy
- **Primary Database:** **SQLite** (for demo/development) transitioning to **PostgreSQL** (for production).
  - Ensures ACID compliance for data integrity.
  - Async access handled via `aiosqlite`.
  - Schema versioning supported for forward compatibility.
- **Production Scale Ecosystem:**
  - **PostgreSQL + TimescaleDB:** For time-series queries (ideal for tracking freshness and trends).
  - **Redis:** Serves as a distributed URL deduplication cache and coordinates rate limiting.
  - **Elasticsearch:** Powers full-text search across vast amounts of news and research papers.
  - **Graph DB (e.g., Neo4j):** Models complex entity relationships (e.g., Startup -> Products -> Founders -> Papers).
  - **Vector DB (e.g., Pinecone/Weaviate):** Facilitates semantic similarity searches and advanced entity resolution.

---

### Pipeline Architecture

```mermaid
flowchart TD
    A[Pipeline Orchestrator] --> B[Phase I: Bulk Scrapers]
    A --> C[Phase II: Signal Ingest]
    B --> D[Startup Scraper]
    B --> E[Product Scraper]
    B --> F[Paper Scraper]
    C --> G[News Scraper]
    C --> H[Job Scraper]
    D & E & F & G & H --> I[LLM Extraction Engine]
    I --> J[Entity Resolver]
    J --> K[SQLite Storage]
    K --> L[CSV Export]
    I --> M{Fallback Chain}
    M --> N[Gemini Flash]
    M --> O[Groq Llama 3]
    M --> P[DeepSeek]
```

### LLM Fallback Flow

```mermaid
flowchart TD
    A[Raw Content] --> B[Content Chunker]
    B --> C[Gemini Flash]
    C -->|429/500| D[Backoff + Retry]
    D -->|Max Retries| E[Groq Llama 3]
    E -->|429/500| F[Backoff + Retry]
    F -->|Max Retries| G[DeepSeek]
    C -->|413| H[Re-chunk smaller]
    H --> C
    C -->|Success| I[Parse JSON]
    E -->|Success| I
    G -->|Success| I
    I --> J[Pydantic Validation]
    J --> K[Entity Resolver]
```
