# GraphOne Intelligence Pipeline

> Production-grade AI ecosystem data ingestion pipeline for startups, products, research papers, jobs, and news.

## Features
- **Asynchronous Scraping:** High-performance, concurrent data extraction using `aiohttp` and `asyncio`.
- **Intelligent LLM Extraction:** Uses robust LLMs to parse unstructured text into structured JSON.
- **Multi-Model Fallback:** Gracefully degrades across multiple LLM providers (Gemini, Groq, DeepSeek) to handle rate limits and downtime.
- **Entity Resolution:** Normalizes names, handles aliases, and performs fuzzy matching to maintain a clean database.
- **Content Chunking:** Smart truncation and token estimation to prevent `413 Payload Too Large` errors.
- **Resilient Retry Logic:** Exponential backoff and jitter for handling `429 Too Many Requests` errors.
- **Freshness Filtering:** Ensures signal ingest (News/Jobs) is strictly within the last 24 hours.
- **Deduplication:** Fast, hash-based deduplication using SQLite.

## Architecture
The pipeline is designed in phases for bulk historical scraping and daily signal ingestion. It relies on an orchestration layer, asynchronous scrapers, a resilient LLM extraction engine, and an entity resolver before persisting to storage.

For detailed architecture, scaling strategies, and diagrams, see [architecture.md](architecture.md).

## Quick Start
```bash
# Clone the repository
git clone <repo-url>
cd graphone-pipeline

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys (all free tier)

# Run the pipeline
python main.py

# Run specific phases
python main.py --phase papers    # Only scrape papers
python main.py --phase news      # Only scrape news
python main.py --phase all       # Run everything
```

## API Keys (All Free)
You will need API keys for the LLM providers:
- **Google Gemini:** [Get API Key](https://aistudio.google.com/app/apikey)
- **Groq:** [Get API Key](https://console.groq.com/keys)
- **DeepSeek:** [Get API Key](https://platform.deepseek.com/)

Add these to your `.env` file.

## Output
The pipeline saves structured data into an SQLite database (`graphone.db`) and exports it to CSV files in the `data/` directory.

**Google Sheets Import Instructions:**
1. Open Google Sheets.
2. Go to `File` > `Import`.
3. Go to the `Upload` tab and drag your CSV file.
4. Set separator type to "Detect automatically".

## Project Structure
```text
.
├── config.py                 # Central configuration
├── main.py                   # Pipeline orchestrator
├── architecture.md           # Architecture documentation
├── README.md                 # Project overview
├── requirements.txt          # Python dependencies
├── src/
│   ├── extractors/           # LLM interaction and parsing logic
│   ├── scrapers/             # Domain-specific web scrapers
│   ├── storage/              # DB models and connection management
│   └── utils/                # Logging, date parsing, chunking, etc.
└── tests/                    # Unit tests
```

## Evaluation Criteria Alignment
| Criteria | Implementation |
|----------|----------------|
| **Scalability** | Async, stateless design, DB-backed deduplication. |
| **Resilience** | Exponential backoff, fallback LLMs, smart chunking. |
| **Data Quality** | Pydantic validation, entity resolution, freshness checks. |
| **Code Quality** | Type hints, modular design, structured logging, tests. |

## Testing
Run the test suite using pytest:
```bash
python -m pytest tests/ -v
```
