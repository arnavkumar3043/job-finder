# AutoApplier

AutoApplier is an unfinished Python prototype exploring a job-discovery and application-assistance pipeline. It collects job listings from several applicant-tracking systems (ATS), normalizes and enriches the data, experiments with semantic categorization, and parses application forms.

> **Status:** This project is unfinished and is unlikely to be completed. Similar options already exist, so I do not currently plan to turn this prototype into a maintained or production-ready product. The repository is shared as an engineering project and a record of the design and implementation work.

This is **not** a turnkey application. Some components are experiments, some integrations need credentials or additional setup, and the API routes currently return mock results rather than invoking the included Gemini generation functions.

## What it explores

- Collecting listings from **Lever, Ashby, and Greenhouse**.
- Reconciling newly collected jobs with persisted records.
- Normalizing multiple locations and workplace types.
- Fetching descriptions and extracting requirement-oriented sections.
- Embedding job text locally and comparing it with occupation and seniority labels.
- Storing normalized records and vectors in PostgreSQL with pgvector.
- Parsing Ashby and Lever application-form HTML into structured question records.
- Prototyping constrained LLM-generated answers and resume content.

## Architecture

```text
 Lever / Ashby / Greenhouse
              |
      ATS-specific adapters
              |
              v
      jobs2 staging table
              |
      reconcile new/stale jobs
              |
              v
 PostgreSQL + pgvector <---- location normalization/cache
              |
    job-detail enrichment
              |
       BGE embeddings
   category/seniority matching

 Ashby / Lever form HTML
              |
     form question parsers
              |
      FastAPI (prototype)
    mock responses currently
```

### Collection and enrichment

The adapters in `lever/`, `ashby/`, and `greenhouse/` handle ATS-specific request formats and map results into shared job fields. Collection uses asynchronous requests, bounded concurrency, and retries. `JobScraper/` coordinates staging, reconciliation, location handling, and detail enrichment.

The staging table (`jobs2`) is used to compare a scrape with existing records. The primary job identity is board + company identifier + job identifier; locations are stored separately so one listing can be associated with multiple locations.

### Location categorization architecture

Location handling is a normalization and geocoding pipeline, not an ML classification model. It converts the ATS-provided location strings into city, region, and country fields for filtering and storage.

1. **Normalize the raw string.** `process_string` uppercases text, removes punctuation, and expands a hand-maintained set of city, country, and regional abbreviations.
2. **Filter known noise and check the cache.** Previously recognized noise words are removed, then `cached_locations` is queried for normalized values.
3. **Resolve uncached entries.** Nominatim, Geoapify, and OpenCage workers process locations that have not yet been resolved. Provider credentials are read from the environment where required.
4. **Validate the result.** `validify_location` checks whether tokens from the original string appear in the returned city, region, or country; unmatched components are cleared rather than retained as confident results.
5. **Persist reusable results.** Resolved locations are written to `cached_locations`; unresolved location words are recorded in `bad_words` for future handling.

This design reduces repeated geocoding calls and makes location normalization explicit. It is heuristic and provider-dependent: abbreviations need maintenance, ambiguous strings can be misresolved, and the implementation does not guarantee a consistent provider precedence.

### Job categorization architecture

Job categorization uses nearest-vector matching rather than a trained classifier.

1. **Extract a requirements summary.** Board-specific detail retrievers collect job content. `sections_to_requirements` selects sections whose headings match requirement-related terms.
2. **Build the text to classify.** The job title and extracted requirements are combined; emoji are removed from requirements text.
3. **Generate a local embedding.** `MLModels/VectorEmbedder.py` loads `BAAI/bge-base-en-v1.5` through Transformers and creates a normalized 768-dimensional CLS-token embedding.
4. **Compare against reference vectors.** `CategorizeAndEmbed` loads category and seniority label embeddings from PostgreSQL and uses dot products to find the highest-scoring category and seniority.
5. **Store the result.** The job's category ID, seniority ID, requirements, and embedding are written to `jobs_data`.

`Setup/main.py` seeds the category vectors from `Setup/summarized_occupations.csv` and creates seniority vectors for `intern`, `junior`, `intermediate`, `senior`, and `manager`. This is a lightweight semantic-matching experiment: it has no learned decision boundary, confidence threshold, or documented accuracy evaluation. Its output depends on the seed labels and the embedding model.

The schema is defined in `Setup/main.py` and uses PostgreSQL with pgvector. `asyncpg` provides asynchronous database access, and bulk `COPY` operations are used for batches.

### Application-form and LLM experiments

The parsers in `test/ashbyApplication.py` and `test/leverApplication.py` turn captured application-form HTML into question identifiers, types, and, where available, answer choices. The `Api/` package includes Pydantic payload models and Gemini-based generation code; the generation code builds structured response models from parsed questions.

**Important current behavior:** `/automate_application` calls `mock_generate_answers`, and `/generate_resume` calls `mock_generate_resume`. The Gemini generation functions are not wired into these routes. The API startup also creates a small Playwright page pool, but the current route handlers do not use it.

## Design decisions and trade-offs

| Decision | Rationale | Trade-off |
|---|---|---|
| ATS-specific adapters with shared output fields | Isolates differences in board APIs and page formats from downstream processing | A source-site change can still break an individual adapter |
| Staging before reconciliation | Separates the latest scrape from the persisted job records | The current database setup and pipeline need hardening before repeated or production use |
| Separate job and location records | Supports listings that advertise more than one location | Requires explicit reconciliation of location variants |
| Local BGE embeddings | Avoids a hosted embedding call for this prototype and enables local inference | Requires a large model download and local compute; similarity quality is unmeasured |
| pgvector alongside relational tables | Keeps vectors close to the metadata used by the pipeline | Couples storage to PostgreSQL and the pgvector extension |
| Dynamic structured response schemas | Constrains the LLM experiment to detected fields and allowed choices | Does not itself guarantee truthful, safe, or appropriate application answers |
| Async I/O and bounded concurrency | Improves throughput for network-bound collection without unbounded fan-out | Requires careful management of retries, provider limits, and partial failures |

## Technology

- **Python / asyncio** — pipeline orchestration and concurrent I/O
- **FastAPI / Pydantic** — prototype HTTP API and request/response schemas
- **PostgreSQL / pgvector / asyncpg** — relational storage, vector columns, and async access
- **HTTPX / BeautifulSoup** — ATS HTTP collection and HTML parsing
- **Playwright** — browser-backed form snapshot experiments
- **PyTorch / Transformers** — local embedding inference
- **Google Gemini SDK** — experimental structured generation code
- **Docker Compose** — local PostgreSQL service

## Repository map

```text
Api/              FastAPI routes, payload models, and generation experiments
CompanyScraper/   Company discovery utilities
JobScraper/       Collection orchestration, location handling, enrichment
MLModels/         Embedding and semantic classification code
Setup/            Database schema initialization and category seed data
ashby/            Ashby listing and detail adapters
greenhouse/       Greenhouse listing and detail adapters
lever/            Lever listing and detail adapters
test/             Form parsers and captured HTML fixtures
util/             Database, HTTP, and HTML utilities
docker-compose.yml  Local PostgreSQL service definition
```

## Setup

These steps describe a local development environment, not a production deployment. Run commands from the repository root.

### Requirements

- Python **3.11+** (the code uses `asyncio.timeout`).
- Docker with Docker Compose, if using the provided database service.
- Internet access for ATS/geocoding calls and the initial model download.
- API keys for geocoding providers if exercising those code paths.

### 1. Create an environment and install Python packages

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
```

On macOS/Linux, create and activate the environment with:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Then run the same `python -m pip` install commands. The dependency list in `requirements.txt` may need adjustment for your environment; Playwright's browser and the spaCy language model are separate downloads.

Install browser and language resources if using the corresponding experiments:

```bash
python -m playwright install chromium
python -m spacy download en_core_web_sm
```

### 2. Configure environment variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

On macOS/Linux:

```bash
cp .env.example .env
```

Set local values as needed:

```dotenv
DB_Password=replace-with-a-local-password
DB_Username=myuser
DB_Host=localhost
geo_apify_key=
opencage_key=
RUNNING_IN_DOCKER=false
```

Keep real credentials in `.env`, never in source control. The local model cache and Python cache files are also excluded by `.gitignore`.

### 3. Start PostgreSQL

Start the provided local database service:

```bash
docker compose up -d db
```

The service exposes PostgreSQL on port `5432`. The Compose configuration uses `DB_Password` from `.env`; its database user is `myuser`.

### 4. Initialize the database (destructive)

If you intend to explore the scraping pipeline, initialize its schema:

```bash
python -m Setup.main
```

**This drops and recreates the `auto_applier` database.** Run it only against a disposable local database; never point it at data you need to preserve. Initialization also generates occupation and seniority embeddings, downloading the BGE model if it is not already cached.

The Compose service initially creates a database named `mydatabase`; the setup script separately creates `auto_applier`, which `util/dbmanager.py` uses. Review credentials, database permissions, and the container's pgvector installation command before relying on this setup.

### 5. Try the API prototype

The intended local command is:

```bash
uvicorn Api.main:app --host 127.0.0.1 --port 8000
```

The current source imports `GeminiApiKey` from `Api/generate_resume.py`, but that module is not included in this repository. As a result, the API will not start from a clean checkout until that import is resolved. Once it starts, FastAPI's interactive schema is at `http://127.0.0.1:8000/docs`; Chromium must be installed because the API initializes Playwright at startup. Both routes currently return mock-generated data, and CORS is permissive.

The scraper modules have independent entry points, but the overall pipeline is not packaged as a stable command-line application. Inspect the selected module and its configuration before running it against external sites or a database.


