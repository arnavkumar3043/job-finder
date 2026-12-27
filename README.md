# AutoApplier

AutoApplier is a Python-based prototype for discovering jobs, normalizing listings across applicant-tracking systems (ATS), enriching job data, and generating application responses for browser-driven workflows.

The repository demonstrates an end-to-end data and automation pipeline:

1. Discover company and job records from Ashby, Lever, and Greenhouse.
2. Detect additions and removals from the latest scrape.
3. Normalize workplace type and locations.
4. Fetch full job descriptions and requirements.
5. Categorize jobs and locations using a local embedding model.
6. Store normalized records in PostgreSQL with vector search support.
7. Parse ATS application forms and generate structured answers.

> **Project status:** uncompleted, and likely to never be completed due to there already being options that exist. Several APIs are under active development, some endpoints intentionally use mock answer-generation functions, and no authentication or production deployment boundary is implemented yet.

---

## Why this project is relevant

This repository is designed to show practical competency across several areas:

- **Distributed data collection**: concurrent, retryable scraping with bounded request concurrency.
- **Schema-driven normalization**: common models for different ATS APIs and HTML structures.
- **Relational data modeling**: composite keys, foreign keys, enums, staging tables, and incremental updates.
- **Vector ML integration**: local BGE embeddings for category and seniority classification.
- **Geocoding pipelines**: primary, fallback, and cached location normalization.
- **Browser automation**: Playwright-based DOM extraction and pooled browser pages.
- **LLM integration**: dynamic Pydantic response models that constrain Gemini output to parsed application questions.
- **Incremental backend design**: staged jobs tables, deduplicated location processing, and batch database writes.

---

## System architecture

```text
                         ┌──────────────────────┐
                         │  ATS job boards      │
                         │  Lever / Ashby /     │
                         │  Greenhouse          │
                         └──────────┬───────────┘
                                    │
                         async HTTP retrievers
                                    │
                                    v
                         ┌──────────────────────┐
                         │  staging table       │
                         │  jobs2               │
                         └──────────┬───────────┘
                                    │ incremental reconciliation
                                    v
                         ┌──────────────────────┐
                         │  PostgreSQL          │
                         │  normalized jobs     │
                         │  pgvector            │
                         └──────┬───────┬───────┘
                                │       │
                 geocoding       │       │ detail scraping
                 cache/fallback  │       │ requirement extraction
                                v       v
                         ┌──────────────────────┐
                         │  BGE embeddings      │
                         │  category/seniority  │
                         └──────────┬───────────┘
                                    │
                                    v
                         ┌──────────────────────┐
                         │  FastAPI service     │
                         │  application parser  │
                         │  answer generation   │
                         └──────────┬───────────┘
                                    │
                                    v
                         Browser / extension / API consumer
```

### Component responsibilities

| Area | Main modules | Responsibility |
|---|---|---|
| ATS discovery | `lever/`, `ashby/`, `greenhouse/` | Retrieve company job boards, normalize records, and fetch job details |
| Scraping pipeline | `JobScraper/` | Reconcile jobs, normalize locations, and enrich records |
| Database | `util/dbmanager.py`, `Setup/main.py` | Manage the connection pool, pgvector registration, enums, and schema |
| Embeddings | `MLModels/VectorEmbedder.py` | Generate 768-dimensional normalized embeddings locally |
| Classification | `MLModels/`, `JobScraper/CategorizeAndEmbed.py` | Assign a job category and seniority from embedding similarity |
| API | `Api/` | Expose application parsing and resume/answer generation endpoints |
| Browser parsing | `test/` | Extract application questions from Ashby and Lever DOM snapshots |
| Utilities | `util/`, `extractor.py`, `CompanyScraper/` | Shared HTTP access, HTML extraction, and company discovery |

---

## Data pipeline

### 1. Incremental job collection

`JobScraper/main.py` coordinates the pipeline:

- Each ATS adapter produces a common set of job fields.
- A `jobs2` staging table holds records from the latest scrape.
- Existing records are reconciled against the staging table.
- Jobs that no longer appear are removed.
- Only new records are inserted into the primary `jobs_data` table.

This prevents unrelated records from being recreated during every scraping run and provides a simple incremental update strategy.

### 2. ATS-specific collection

The ATS implementations use board-specific APIs or HTML:

- **Lever**: HTTP retrieval and BeautifulSoup parsing.
- **Ashby**: GraphQL API queries.
- **Greenhouse**: public board API retrieval.

Adapter classes expose common fields and are processed concurrently with semaphores and retry logic.

### 3. Location normalization

Raw locations are processed in batches of up to 1,000 distinct values. The pipeline:

- Caches known locations.
- Filters common false-positive words.
- Uses nomination, GeoApify, and OpenCage providers.
- Writes normalized city, region, and country values.
- Stores only final normalized location rows.
- Removes less-specific duplicate location variants where appropriate.

External geocoding keys are required only for the location stage.

### 4. Job detail enrichment

Board-specific detail retrievers fetch page content and structured sections. The pipeline extracts requirement-like sections based on headings such as “Requirements,” “Qualifications,” “Skills,” and “What You’ll Bring.”

The resulting requirements text is stored with the job record.

### 5. Embedding and classification

`VectorEmbedder` loads `BAAI/bge-base-en-v1.5` locally when a local model copy is not already present. Text is tokenized and encoded, then pooled using the CLS representation and normalized.

The classifier:

- Loads precomputed occupation embeddings from PostgreSQL.
- Loads seniority embeddings for `intern`, `junior`, `intermediate`, `senior`, and `manager`.
- Computes dot-product similarity.
- Stores the highest-scoring category and seniority identifiers.

This is a practical lightweight classification approach that avoids a separate model-training run for the prototype stage.

### 6. Application question parsing

The browser-facing API accepts cleaned Ashby or Lever application HTML. Each parser:

- Identifies text, textarea, dropdown, and choice fields.
- Normalizes these into generic question types.
- Preserves allowed options for constrained answer generation.
- Returns field identifiers that the browser can map back to the original DOM.

---

## Database design

The PostgreSQL schema includes:

- `companies`: ATS board and company identifier.
- `jobs_data`: primary job record.
- `jobs_location`: normalized locations for each job.
- `jobs2`: transient staging table for the latest scrape.
- `temp_location`: batch location-processing state.
- `cached_locations`: normalized location cache.
- `bad_words`: location-validation terms.
- `job_categories`: occupation category names and 768-dimensional vectors.
- `seniority_categories`: seniority names and vectors.

Notable design choices:

- Composite foreign keys preserve ATS identity and avoid URL-only deduplication.
- `jobs_location` supports jobs posted in multiple locations.
- pgvector stores semantic representations directly alongside relational metadata.
- Batch `COPY` operations reduce round trips during large scrapes.
- A staging table separates discovery from enrichment and reconciliation.

---

## API surface

The FastAPI application initializes a pool of three Chromium pages for browser-backed operations.

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/automate_application` | Parse application questions and generate a structured answer list |
| `POST` | `/generate_resume` | Generate resume-oriented output from resume text and supplied user data |

The current answer endpoint uses a mock implementation, so it does not call the Gemini model for normal local requests. The repository also includes dynamic Gemini response-generation code that:

- Builds a Pydantic model dynamically from detected fields.
- Restricts single-choice and multi-choice fields to parsed options.
- Uses low-temperature structured JSON generation.
- Maps model output back to application field identifiers.

---

## Technology choices

| Technology | Use |
|---|---|
| Python | Primary implementation language |
| FastAPI / Pydantic | API validation and schema-driven LLM responses |
| asyncpg | Async PostgreSQL access and connection pooling |
| PostgreSQL / pgvector | Relational storage and vector similarity |
| HTTPX / Async HTTP | Concurrent ATS and geocoding requests |
| BeautifulSoup | HTML parsing and DOM extraction |
| Playwright | Browser automation and application-form snapshots |
| PyTorch / Transformers | Embedding generation and similarity classification |
| BGE / Sentence Transformers | Local semantic text representations |
| Google Gemini | Structured application-answer generation |
| Docker Compose | Local PostgreSQL and pgvector infrastructure |

---

## Local setup

### Prerequisites

- Python 3.11 or newer is recommended.
- Docker with Docker Compose.
- A virtual environment tool.
- Playwright Chromium for browser-backed functionality.

### 1. Install dependencies

```bash
python -m venv .venv

# macOS/Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
pip install -e .
playwright install chromium
python -m spacy download en_core_web_sm
```

### 2. Configure environment variables

Copy the safe template:

```bash
cp .env.example .env
```

Set values locally:

```dotenv
DB_Password=your-local-password
DB_Username=myuser
DB_Host=localhost
geo_apify_key=
opencage_key=
RUNNING_IN_DOCKER=false
```

Never commit `.env`. It and model caches are excluded through `.gitignore`.

### 3. Start PostgreSQL

```bash
docker compose up -d db
```

The Compose service exposes PostgreSQL on port `5432` and installs the pgvector extension in the container.

### 4. Initialize the database

```bash
python -m Setup.main
```

Initialization creates the `auto_applier` database, vector extension, enums, category tables, location caches, and job tables. It also embeds the occupation categories in `Setup/summarized_occupations.csv`.

### 5. Run the enrichment pipeline

```bash
python -m JobScraper.main
```

The pipeline discovers new jobs, reconciles existing records, normalizes locations, fetches details, and stores embeddings and classifications.

### 6. Start the API

```bash
uvicorn Api.main:app --host 0.0.0.0 --port 8000
```

Open:

- API documentation: `http://localhost:8000/docs`
- OpenAPI schema: `http://localhost:8000/openapi.json`

Avoid `--reload` while Playwright resources are active, because reloads can interrupt browser lifecycle management.

---

## Example API request

```bash
curl -X POST "http://localhost:8000/automate_application" \
  -H "Content-Type: application/json" \
  -d '{
    "job_board": "lever",
    "html": "<html>cleaned application DOM</html>",
    "identifier": "job-identifier",
    "user_experience_data": {
      "experience": "example"
    },
    "user_additional_data": {}
  }'
```

The exact `JobData` fields and active endpoint behavior should be checked in `Api/types.py` and `Api/main.py`.

---

## Repository layout

```text
Api/                   FastAPI routes, request types, LLM and resume logic
ashby/                 Ashby discovery and detail retrievers
greenhouse/            Greenhouse discovery and detail retrievers
lever/                 Lever discovery and detail retrievers
JobScraper/            Scraping, reconciliation, location, and enrichment pipeline
MLModels/              Embedding and classification implementation
Setup/                 Database initialization and occupation category data
CompanyScraper/        ATS company discovery utilities
test/                  DOM snapshot and application-form parser experiments
util/                  Database, HTTP, and HTML utilities
extractor.py           Company/board discovery script
docker-compose.yml     Local PostgreSQL + pgvector service
```

---

## Engineering decisions

### Async-first collection

ATS and geocoding operations are I/O-heavy, so they use `asyncio`, async HTTPX clients, async database operations, and bounded semaphores.

### Batching and staging

Large list operations use staging tables and limited result batches rather than loading or updating all rows in one pass.

### Board adapters

Each ATS adapter owns board-specific requests and HTML/API behavior while exposing a common iterator interface to the rest of the pipeline.

### Local embeddings

Running BGE locally avoids sending job text to an embedding API and makes category classification reproducible. It also supports offline classification after the model is available.

### Dynamic structured answers

Pydantic models are generated from the fields actually detected on a job application form. This is a stronger contract than generating free-form text for every question and allows choice answers to be limited to valid options.

### Cached geocoding

Location providers can be expensive and inconsistent, so raw locations are cached and processed as batched, reusable values.

---

## Known limitations

- The public scraper depends on third-party HTML and API structures that can change.
- The application automation is a prototype and is not a production browser-automation system.
- Mock answer generation is used until the full Gemini and resume flows are configured.
- CORS is permissive for development and should be restricted before deployment.
- No authentication, authorization, rate limiting, encryption-at-rest policy, or PII retention controls are implemented.
- Database setup intentionally drops and recreates the local `auto_applier` database.
- Location geocoding can be incomplete or provider-dependent.
- Classification quality depends on the summarized occupation seed data and simple cosine/dot-product similarity.
- The repository does not yet include a full test suite or CI workflow.
- Browser automation must respect the terms and rules of every ATS and website accessed.

---

## Roadmap

- Replace or supplement mock answers with fully tested LLM flows.
- Add authentication and tenant isolation.
- Add deterministic test fixtures for all three ATS adapters.
- Add integration tests for database initialization and reconciliation.
- Add CI for formatting, static checks, unit tests, and database migrations.
- Replace destructive database setup with versioned migrations.
- Add structured logging, metrics, tracing, and retry telemetry.
- Improve category classification using evaluated labeled data and a trained classifier.
- Add resume parsing and user-profile persistence.
- Add queue-based job processing for large-scale scraping.
- Implement a clear privacy and data-retention policy.

---

## Security and responsible use

- Keep API keys and database credentials in `.env`.
- Rotate credentials if they have been shared, committed, or exposed.
- Do not commit resume PDFs, browser state, credentials, cookies, personal records, or downloaded private application data.
- Respect website terms, robots policies, rate limits, and applicable data-protection requirements.
- Review local model and scraped-data licenses before redistributing generated datasets or model artifacts.

This repository does not currently include a license file. Add one before redistributing the project publicly.
