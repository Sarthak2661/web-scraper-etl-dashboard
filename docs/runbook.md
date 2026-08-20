# Local Runbook

This is the short version I use when I want to run the project from a fresh terminal and check that the outputs still look right.

## Docker First Run

Start Docker Desktop, then run this from the project folder:

```powershell
docker compose up --build
```

This starts PostgreSQL, runs the pipeline once, exports Power BI CSV files, starts FastAPI, and starts the Next.js frontend.

Open:

- FastAPI docs: `http://127.0.0.1:8000/docs`
- Product UI: `http://127.0.0.1:3000`

Manual steps you may still need:

- Start Docker Desktop before running Compose.
- Add Adzuna or YouTube API keys to `.env` only if you want those optional live sources.
- Add a GitHub token only if you need higher rate limits for freeCodeCamp, learning-path, or practice-project requests.
- Request Credential Engine Graph Search approval before setting its optional API key.
- If ports `5434`, `8000`, or `3000` are already busy, stop the conflicting local service or change the port mapping in `docker-compose.yml`.

## First Run

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
cd frontend
npm.cmd install
cd ..
python pipeline.py
python export_powerbi.py
python scripts\smoke_check.py
```

Expected result: the smoke check should print the latest run ID, job count, course count, skill count, quality warning count, and Power BI CSV count.

## Start The Apps

Use two terminals.

Terminal 1:

```powershell
.\scripts\run_api.ps1
```

Open `http://127.0.0.1:8000/docs`.

Terminal 2:

```powershell
.\scripts\run_dashboard.ps1
```

Open `http://127.0.0.1:3000/`.

If PowerShell blocks scripts, use the `.cmd` files in `scripts/` instead.

## If The Dashboard Shows Only A Few Rows

Check the source modes in `.env`.

The default `.env.example` uses curated jobs and hybrid courses so a first run is quick and repeatable. To opt into every configured source, including live network calls, use:

```text
MARKET_INTEL_JOB_SOURCE_MODE=all
MARKET_INTEL_COURSE_SOURCE_MODE=all
MARKET_INTEL_CERTIFICATION_SOURCE_MODE=all
MARKET_INTEL_COURSE_SOURCE_LIMIT=200
```

`all` still works without a Credential Engine key; that connector is skipped. To enable it, add the approved key to `.env`:

```text
MARKET_INTEL_CREDENTIAL_ENGINE_API_KEY=<your-approved-key>
```

To restore the dependable default modes, use:

```powershell
$env:MARKET_INTEL_JOB_SOURCE_MODE="curated"
$env:MARKET_INTEL_COURSE_SOURCE_MODE="hybrid"
python pipeline.py
python export_powerbi.py
```

The small `3 jobs / 9 courses` result usually means the pipeline ran with the seed job and fallback course modes. Restore `curated` jobs and `hybrid` courses for the repeatable portfolio dataset.

## If Port 8000 Or 3000 Is Busy

Find the process using the port:

```powershell
netstat -ano | findstr :8000
netstat -ano | findstr :3000
```

Then stop the process by PID:

```powershell
Stop-Process -Id <PID> -Force
```

Restart the API or dashboard after that.

## PostgreSQL Check

The project can run without PostgreSQL, but this is the check I use before saying the warehouse path works.

```powershell
docker compose up -d postgres
$env:MARKET_INTEL_LOAD_TO_POSTGRES="true"
$env:MARKET_INTEL_DB_URL="postgresql://postgres:<your-password>@localhost:5432/job_market_intel"
python pipeline.py
```

After the run, the tables should exist under the `market_intel` schema.

## Airflow Orchestration With Docker

`scheduler.py` is kept as a simple local fallback. For a more realistic portfolio run, use the Airflow DAG.

Start PostgreSQL, Airflow metadata DB, Airflow webserver, and Airflow scheduler:

```powershell
docker compose -f docker-compose.yml -f docker-compose.airflow.yml --profile airflow up --build
```

Open Airflow at `http://localhost:8080`.

Default login:

```text
username: admin
password: admin
```

Enable or trigger the DAG named `skillsync_market_intel_pipeline`.

The DAG tasks are:

1. `ingest` - collects job and course records and writes raw JSONL files.
2. `transform` - creates cleaned jobs, courses, skill summary, trend history, and certification files.
3. `quality_checks` - writes the data quality summary.
4. `optional_postgresql_load` - loads validated warehouse tables when quality gates pass.
5. `dbt_build_and_test` - builds and tests the canonical warehouse reporting model.
6. `export_powerbi_files` - exports those dbt relations into the PBIP CSV contract.

For PostgreSQL loading inside Docker, use this environment value:

```text
MARKET_INTEL_LOAD_TO_POSTGRES=true
```

The Airflow compose file points the warehouse URL at the Docker `postgres` service automatically.
It defaults to curated jobs and hybrid courses, matching the standard Compose first-run behavior.

## dbt With A Host PostgreSQL Database

The default Compose setup loads and models the same Docker PostgreSQL database. If `MARKET_INTEL_DOCKER_DB_URL` points to PostgreSQL 17 on Windows, set the dbt connection to the same host database before running dbt:

```powershell
$env:DBT_POSTGRES_HOST="host.docker.internal"
$env:DBT_POSTGRES_PORT="5432"
$env:DBT_POSTGRES_USER="postgres"
$env:DBT_POSTGRES_PASSWORD="<your-password>"
$env:DBT_POSTGRES_DB="job_market_intel"
docker compose --profile analytics run --rm dbt build
```

Without these matching values, the pipeline can load Windows PostgreSQL while dbt tests the isolated Docker database.

## Persistent Hosted History

Do not run `pipeline.py` as part of the hosted web service's start command. A restart-based pipeline creates isolated snapshots and does not provide dependable daily history.

1. Create a managed PostgreSQL database that both GitHub Actions and the hosted API can reach.
2. Add its connection string to the repository Actions secret `MARKET_INTEL_DB_URL`.
3. Add optional `MARKET_INTEL_ADZUNA_APP_ID` and `MARKET_INTEL_ADZUNA_APP_KEY` secrets for Adzuna coverage.
4. In GitHub Actions, run **Daily market snapshot** once. It will continue on its daily UTC schedule.
5. Configure the hosted API with the same `MARKET_INTEL_DB_URL` and `MARKET_INTEL_READ_FROM_POSTGRES=true`.
6. Use this web-service start command:

```text
uvicorn api.main:app --host 0.0.0.0 --port $PORT
```

Verify `/runs` contains more than one durable run after the second scheduled execution. `/source-runs` should also show connector status, duration, row count, and errors for each run.

## Quick QA Checklist

- `python -m unittest discover -s tests`
- `python scripts\smoke_check.py`
- `python export_powerbi.py`
- `cd frontend; npm.cmd run typecheck; npm.cmd run lint; npm.cmd run build`
- Next.js product UI opens at `http://127.0.0.1:3000/`
- FastAPI docs open at `http://127.0.0.1:8000/docs`
- `logs/pipeline_runs.csv` has a new timestamped row after each pipeline run
