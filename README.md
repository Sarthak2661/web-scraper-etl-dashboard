# SkillSync: Technology Job Market Intelligence

[![Live Demo](https://img.shields.io/badge/Live_Demo-Open_SkillSync-E4572E?style=for-the-badge&logo=vercel&logoColor=white)](https://skill-sync-ssmind.vercel.app/)

[![CI](https://github.com/Sarthak2661/SkillSync/actions/workflows/ci.yml/badge.svg)](https://github.com/Sarthak2661/SkillSync/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)
![Docker Ready](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)
![Release v2.5](https://img.shields.io/badge/release-v2.5-2E7D32)

SkillSync is a technology labor-market intelligence application. It collects job postings and learning resources, extracts role and skill signals, validates each pipeline run, and turns the results into dashboards, APIs, warehouse models, and historical trend data.

The current scope covers data, software engineering, AI/ML, cloud and platform engineering, databases, cybersecurity, IT operations, and technology consulting. It is designed for learners and job seekers who want evidence for what to learn next, and as a portfolio demonstration of production-minded data engineering and analytics.

See the [v2.5 release](https://github.com/Sarthak2661/SkillSync/releases/tag/v2.5) for the current release notes and verification summary.

## The Problem

Job descriptions mix languages, frameworks, platforms, methods, and credentials. Course catalogs answer "what can I study?", while job boards answer "what is being advertised?" They rarely connect those two questions.

SkillSync brings both sides together to answer:

- Which skills appear most often within a target role family?
- Which retained jobs match a selected location and reported salary band?
- Is learning supply keeping pace with hiring demand?
- Which skills are rising across repeated pipeline runs?
- Which certifications and practice projects support a selected skill?
- Which sources and records are trustworthy enough to include?

The data is suitable for demonstrating the engineering and analytical workflow. It is not a statistically representative view of the entire labor market.

## Product Tour

The screenshots below were captured from the [live Vercel deployment](https://skill-sync-ssmind.vercel.app/) using its current public data snapshot.

### Dashboard

![SkillSync Next.js dashboard](docs/screenshots/next_dashboard_desktop.png)

### Mobile View

![SkillSync mobile dashboard](docs/screenshots/next_dashboard_mobile.png)

### Skill Explorer

![SkillSync skill explorer](docs/screenshots/next_skill_explorer.png)

### Weekly Briefing

![SkillSync weekly briefing](docs/screenshots/next_weekly_reports.png)

<details>
<summary>More screenshots</summary>

![SkillSync landing page](docs/screenshots/next_landing_desktop.png)

![SkillSync trend lab](docs/screenshots/TrendsLab.png)

![SkillSync learning and certification path](docs/screenshots/learning_cert_path.png)

![SkillSync data and methodology page](docs/screenshots/next_data_methodology.png)

![SkillSync FastAPI endpoints](docs/screenshots/FASTAPI%20endpoints.png)

![SkillSync dbt lineage](docs/screenshots/dbt_lineage.png)

</details>

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        J["Job APIs and curated snapshots"]
        C["Learning catalogs and APIs"]
        R["O*NET and BLS references"]
    end

    subgraph Pipeline
        I["Source connectors"]
        T["Clean and extract skills"]
        Q["Quality checks and quarantine"]
        S["Score and snapshot trends"]
    end

    subgraph Warehouse
        P["PostgreSQL"]
        D["dbt star schema and tests"]
    end

    subgraph Serving
        A["FastAPI"]
        N["Next.js"]
        B["Power BI"]
    end

    J --> I
    C --> I
    R --> S
    I --> T --> Q --> S
    S -->|"Validated rows"| P --> D
    S -->|"Completed CSV snapshots"| A --> N
    D -->|"Canonical export"| B
    S -. "Offline export fallback" .-> B
```

### Supported Paths

| Area | Primary path | Lightweight fallback |
| --- | --- | --- |
| Product UI | Next.js at port 3000 | Streamlit legacy profile at port 8501 |
| Orchestration | Airflow daily DAG | `scheduler.py` or a one-time `pipeline.py` run |
| Analytics model | PostgreSQL and dbt | Processed CSV snapshots |
| Power BI export | dbt-backed warehouse export | pandas export from the latest completed run |

The fallback paths are deliberate: they let a reviewer run the project without Airflow, PostgreSQL, dbt, or Power BI Desktop. New product work should target Next.js and FastAPI rather than the legacy Streamlit interface.

## Pipeline Flow

1. **Ingest:** source connectors collect jobs, courses, learning paths, and certification references.
2. **Persist raw data:** each run writes timestamped JSONL extracts.
3. **Transform:** records are normalized and classified into technology role families.
4. **Extract skills:** a rule-based taxonomy identifies languages, platforms, frameworks, methods, and tools.
5. **Validate:** checks cover required fields, duplicates, trusted domains, freshness, salary ranges, sample size, and skill coverage.
6. **Gate and quarantine:** high-severity failures can block warehouse loading; invalid rows are written separately for diagnosis.
7. **Model:** PostgreSQL and dbt create staging models, facts, dimensions, marts, and relationship tests.
8. **Serve:** FastAPI feeds the Next.js application; completed snapshots also support Streamlit and offline Power BI export.
9. **Track history:** run and connector logs capture timestamps, counts, duration, errors, and quality status.

Run IDs include UTC microseconds and a random suffix. Dataset writes use atomic replacement, log appends use an inter-process lock, and API reads are pinned to the latest completed run. This prevents overlapping manual, scheduler, and Airflow runs from exposing partially written datasets.

## Technology Stack

- **Frontend:** Next.js 16, React 19, TypeScript, Recharts, and Lucide icons.
- **API:** FastAPI with pandas-backed read models.
- **Data pipeline:** Python 3.13, requests, BeautifulSoup, and modular source connectors.
- **Orchestration:** Apache Airflow in Docker; local scheduler fallback.
- **Warehouse:** PostgreSQL 17 with dbt staging, facts, dimensions, marts, and tests.
- **Reporting:** Power BI Project files and a 15-table CSV export contract.
- **Quality:** custom validation, configurable warehouse gates, quarantine outputs, and unit tests.
- **Delivery:** Docker Compose and GitHub Actions.

## Project Structure

```text
api/                  FastAPI routes and query contracts
airflow/              Daily orchestration DAG
dashboard/            Legacy Streamlit fallback
dbt/                  Staging, intermediate, facts, dimensions, marts, and tests
docs/                 Methodology, source notes, runbook, release notes, screenshots
frontend/             Primary Next.js product interface
powerbi/              PBIP semantic model, report, and export documentation
scripts/              PowerShell, CMD, Bash, and smoke-check helpers
src/analytics/        Scoring, trends, recommendations, API and Power BI read models
src/config/           Environment-based settings
src/domain/           Technology role and skill taxonomy
src/etl/              Atomic file IO and transformations
src/ingestion/        Job, course, learning, and certification connectors
src/orchestration/    Reusable pipeline stages
src/quality/          Validation, gates, and quarantine rules
src/warehouse/        PostgreSQL schema and loader
tests/                Unit, contract, safety, and pipeline tests
pipeline.py           One-time end-to-end ETL entry point
scheduler.py          Lightweight recurring scheduler
export_powerbi.py     Power BI export entry point
```

## Quick Start With Docker

Prerequisites: Docker Desktop with Compose and at least 6 GB of memory if the Airflow profile is used.

```powershell
git clone https://github.com/Sarthak2661/SkillSync.git
cd SkillSync
copy .env.example .env
docker compose up --build
```

Open:

- Product UI: `http://127.0.0.1:3000`
- FastAPI docs: `http://127.0.0.1:8000/docs`
- PostgreSQL: `localhost:5434`

The default source modes are deterministic and do not require API keys. The Compose credentials are for local development only. Override them before any real deployment, and do not expose the services directly to an untrusted network.

Stop the stack with `docker compose down`.

### Full Airflow Path

```powershell
docker compose -f docker-compose.yml -f docker-compose.airflow.yml --profile airflow up --build
```

Open `http://127.0.0.1:8080`, sign in with the local development credentials `admin` / `admin`, enable `skillsync_market_intel_pipeline`, and trigger it. The DAG runs daily and executes ingestion, transformation, quality checks, PostgreSQL loading, dbt models and tests, and Power BI export in dependency order.

Airflow runs inside Docker; it does not need to be installed on Windows.

## Local Setup

Prerequisites: Python 3.13 and Node.js 20.9 or newer. PostgreSQL is optional.

```powershell
git clone https://github.com/Sarthak2661/SkillSync.git
cd SkillSync
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env

cd frontend
npm.cmd ci
cd ..

python pipeline.py
python export_powerbi.py
python scripts\smoke_check.py
```

Start FastAPI and Next.js in separate terminals:

```powershell
.\scripts\run_api.ps1
.\scripts\run_dashboard.ps1
```

If PowerShell blocks scripts, use the matching `.cmd` files. On macOS, Linux, or WSL, use `bash scripts/run_api.sh` and `bash scripts/run_dashboard.sh`.

## Configuration

Copy `.env.example` to `.env`. The reliable first-run defaults are:

```text
MARKET_INTEL_JOB_SOURCE_MODE=curated
MARKET_INTEL_COURSE_SOURCE_MODE=hybrid
MARKET_INTEL_CERTIFICATION_SOURCE_MODE=curated
MARKET_INTEL_COURSE_SOURCE_LIMIT=200
MARKET_INTEL_LOAD_TO_POSTGRES=false
MARKET_INTEL_READ_FROM_POSTGRES=false
```

Optional live integrations:

```text
MARKET_INTEL_ADZUNA_APP_ID=
MARKET_INTEL_ADZUNA_APP_KEY=
MARKET_INTEL_ADZUNA_COUNTRY=us
MARKET_INTEL_YOUTUBE_API_KEY=
MARKET_INTEL_GITHUB_TOKEN=
MARKET_INTEL_CREDENTIAL_ENGINE_API_KEY=
MARKET_INTEL_PRACTICE_RATE_LIMIT_ENABLED=true
MARKET_INTEL_PRACTICE_RATE_LIMIT_REQUESTS=30
MARKET_INTEL_PRACTICE_RATE_LIMIT_WINDOW_SECONDS=60
```

Important source modes:

| Setting | Common values |
| --- | --- |
| `MARKET_INTEL_JOB_SOURCE_MODE` | `curated`, `adzuna`, `arbeitnow`, `remotive`, `hn`, `job_apis`, `all` |
| `MARKET_INTEL_COURSE_SOURCE_MODE` | `hybrid`, `microsoft`, `freecodecamp`, `github_learning`, `official_live`, `all` |
| `MARKET_INTEL_CERTIFICATION_SOURCE_MODE` | `curated`, `freecodecamp`, `credential_engine`, `all` |

`all` modes make live network calls and may return different counts or partial results. Connector status is recorded in `logs/source_runs.csv`, including row count, duration, error type, and timestamp.

The dashboard provides country, city, and annual salary filters for India, the United States, United Kingdom, Ireland, Germany, and United Arab Emirates. The curated snapshot covers every market for a reliable first run. With Adzuna credentials configured, set `MARKET_INTEL_ADZUNA_COUNTRIES=us,gb,de,in` to collect the markets supported by that API; Arbeitnow, Remotive, and HN can contribute additional international or remote records.

Salary ranges stay in the posting's local currency (`INR`, `USD`, `GBP`, `EUR`, or `AED`). Select a country before applying a salary band. SkillSync does not perform exchange-rate or purchasing-power conversion, so it does not rank salaries across currencies.

Country selectors also show sample confidence. Fewer than 10 retained postings are marked `demo only`; larger samples progress through `limited`, `directional`, and `broader` labels. These labels describe collected sample size, not statistical representativeness.

## Persistent Public History

The local application reads CSV snapshots by default. A hosted deployment should use a managed PostgreSQL database so run history survives restarts and can be shared by the scheduled pipeline and read-only API.

1. Create a managed PostgreSQL database and save its connection string as the GitHub Actions secret `MARKET_INTEL_DB_URL`.
2. Optionally add `MARKET_INTEL_ADZUNA_APP_ID` and `MARKET_INTEL_ADZUNA_APP_KEY` as Actions secrets. Arbeitnow, Remotive, and HN do not require keys.
3. Open GitHub Actions and manually run **Daily market snapshot** once. The workflow then runs every day at 02:17 UTC using live job APIs and official learning sources.
4. Give the hosted FastAPI service the same database URL and set `MARKET_INTEL_READ_FROM_POSTGRES=true`.
5. Start the hosted API with only `uvicorn api.main:app --host 0.0.0.0 --port $PORT`. Do not run `pipeline.py` in the web-service start command.
6. Confirm `/runs`, `/source-runs`, and `/skill-trends` show persisted warehouse data before reconnecting or redeploying the frontend.

The scheduled workflow skips cleanly when `MARKET_INTEL_DB_URL` is not configured, so forks do not fail immediately. Local CSV mode remains available by leaving `MARKET_INTEL_READ_FROM_POSTGRES=false`.

## PostgreSQL, dbt, And Power BI

To load a local PostgreSQL warehouse:

```text
MARKET_INTEL_LOAD_TO_POSTGRES=true
MARKET_INTEL_DB_URL=postgresql://postgres:<your-password>@localhost:5432/job_market_intel
```

Then run `python pipeline.py`. The loader writes validated records to the `market_intel` schema. Rows with missing required values, duplicate identities or URLs, or invalid salary ranges are written to `data/processed/*_quarantine_<run_id>.csv`.

The default quality gate blocks warehouse loading when a check has `status=fail` and `severity=high`. Its behavior is configurable through the `MARKET_INTEL_QUALITY_GATE_*` settings in `.env.example`.

Run the dbt project against the Compose warehouse:

```powershell
docker compose --profile analytics run --rm dbt build
docker compose --profile analytics run --rm dbt docs generate
```

The dbt model contains:

- Facts: job skill mentions, course skill coverage, and skill trend history.
- Dimensions: skill, role, location, source, and time.
- Marts: skill opportunity, role-skill demand, and role-readiness inputs.
- Tests: null, uniqueness, accepted-value, and relationship checks.

Power BI has two export modes:

- **Canonical:** `docker compose --profile analytics up --build powerbi-dbt-export` exports tested dbt relations.
- **Offline fallback:** `python export_powerbi.py` builds the same file contract from the latest completed processed run.

Open the PBIP under `powerbi/` and set `PowerBIExportPath` to the clone's absolute `powerbi/export` directory on first use. See [powerbi/README.md](powerbi/README.md) for relationships, DAX measures, refresh steps, and screenshots.

## API And Product Pages

FastAPI exposes health, run history, connector status, KPIs, skill gaps, trends, weekly reports, jobs, courses, certifications, practice projects, quality results, and source metadata. Interactive documentation is available at `/docs`.

`/runs/latest` and `/datasets` return dataset names, run IDs, filenames, and API download links rather than host filesystem paths. CSV downloads use the allow-listed `/datasets/{dataset_name}/download` route. The GitHub-backed practice endpoint has a configurable in-process rate limit; use an API gateway or reverse proxy for distributed production throttling.

The Next.js application includes:

- Market overview and role-family filters.
- Skill explorer and skill detail pages.
- Historical trends and weekly market briefings.
- Learning and certification paths.
- GitHub practice-project recommendations.
- Source, quality, and pipeline-run pages.
- Methodology and confidence definitions.

Market endpoints and pages support `demo`, `live`, `curated`, and `all` data scopes. Source confidence labels are `live_verified`, `live_broad`, `curated_demo`, `fallback_learning`, and `test_source`.

## Scoring And Reference Data

The Skill Opportunity Index is scaled to 0-100:

```text
50
+ 0.35 * demand_score
+ 0.25 * growth_score
+ 0.25 * salary_premium_score
- 0.20 * course_supply_score
- 0.15 * saturation_score
```

Demand and course supply come from the current dataset. O*NET occupation mappings and BLS wage and employment projections support growth and salary inputs where a clean mapping exists; maintained fallbacks are used otherwise. The extraction taxonomy remains project-defined and rule-based.

Detailed definitions, attribution, and caveats are in [docs/methodology.md](docs/methodology.md).

## Testing

```powershell
python -m unittest discover -s tests
python scripts\smoke_check.py

cd frontend
npm.cmd audit --omit=dev
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run test:e2e
```

The Playwright suite uses an installed Chrome browser locally and covers landing-to-dashboard navigation, country and salary filtering, and the path from a skill signal to its learning evidence. CI installs Chromium and runs the same journeys against a deterministic local API fixture. On a machine without Chrome, install Chromium with `npx playwright install chromium`, set `PLAYWRIGHT_BUNDLED_CHROMIUM=true`, and rerun the suite.

GitHub Actions runs Python tests, a deterministic ETL run, the Power BI export, Compose validation, frontend checks, and a PostgreSQL-backed dbt build.

## Security

- Secrets are read from environment variables and `.env` is ignored by Git.
- CORS origins are configurable.
- Docker application containers run as non-root users.
- API endpoints are intentionally unauthenticated for the local portfolio demo.
- Default database and Airflow credentials must be replaced before deployment.

See [SECURITY.md](SECURITY.md) for the supported scope and reporting guidance.

## Known Limitations

- The included dataset is demo-scale and must not be presented as representative labor-market research.
- The bundled market rows are curated examples for repeatable demonstrations, not a representative sample of each national labor market.
- Salary filters exclude postings without salary data. Values remain in local currency and are not normalized for exchange rates, taxes, or purchasing power.
- Live APIs can change schema, enforce rate limits, time out, or return partial results.
- HN Who's Hiring is semi-structured and therefore labeled `live_broad`.
- YouTube falls back to local learning records when no API key is configured.
- Skill extraction and role classification are rules-based; ambiguous wording can produce false positives or missed skills.
- O*NET mappings support the methodology but do not make every technology-to-occupation relationship authoritative.
- Historical trend claims become meaningful only after several comparable scheduled runs.
- The offline pandas Power BI model is a convenience fallback; dbt is the canonical analytical model.
- Authentication, authorization, rate limiting, managed secrets, HTTPS, and production monitoring are outside the current local-demo scope.

## Additional Documentation

- [Runbook](docs/runbook.md)
- [Methodology](docs/methodology.md)
- [Source notes](docs/source_notes.md)
- [Project notes](docs/project_notes.md)
- [Roadmap](docs/roadmap.md)
- [Usability test plan](docs/usability-test-plan.md)
- [Power BI guide](powerbi/README.md)
- [Security policy](SECURITY.md)

## License

This project is available under the [MIT License](LICENSE).
