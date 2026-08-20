from __future__ import annotations

from dataclasses import asdict, dataclass
from io import StringIO
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse

import pandas as pd

from src.analytics.model import (
    DATASET_NAMES,
    build_kpis,
    dataframe_to_records,
    filter_courses,
    filter_jobs,
    filter_skill_gaps,
    filter_skill_trends,
    latest_dataset_catalog,
    latest_run_id,
    load_trend_history,
    load_latest_outputs,
    quality_summary,
    skill_profile,
    source_summary,
)
from src.analytics.github_practice import recommend_practice_projects
from src.analytics.certifications import build_certification_recommendations
from src.analytics.source_confidence import SOURCE_VIEW_OPTIONS, filter_by_sources
from src.analytics.weekly_report import build_weekly_reports
from src.domain.technology import ROLE_FAMILIES
from src.config.settings import settings
from src.etl.io import latest_processed_file
from src.etl.transform import build_skill_gap_summary
from src.security.rate_limit import SlidingWindowRateLimiter
from src.warehouse.postgres import (
    load_warehouse_dataset,
    load_warehouse_run_history,
    load_warehouse_source_runs,
)


app = FastAPI(
    title="SkillSync API",
    description="API for market demand, learning paths, practice issues, trends, and quality checks.",
    version="2.0.0",
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

SOURCE_VIEW_NAMES = {
    "demo": "Demo-safe data",
    "live": "Live sources only",
    "curated": "Curated market snapshot",
    "all": "All sources",
}
COUNTRY_ORDER = {code: index for index, code in enumerate(["IN", "US", "GB", "IE", "DE", "AE"])}
PRACTICE_RATE_LIMITER = SlidingWindowRateLimiter()


@dataclass(frozen=True)
class ScopeFilters:
    source_view: Annotated[str, Query(pattern="^(demo|live|curated|all)$")] = "all"
    role_family: Annotated[
        str | None,
        Query(description="Filter by technology role family."),
    ] = None
    location: Annotated[
        str | None,
        Query(max_length=120, description="Filter jobs by location text, such as Remote or Boston MA."),
    ] = None
    country: Annotated[
        str | None,
        Query(pattern="^(IN|US|GB|IE|DE|AE)$", description="Filter by supported market country code."),
    ] = None
    city: Annotated[
        str | None,
        Query(max_length=80, description="Filter by normalized city name within the selected country."),
    ] = None
    salary_min: Annotated[
        int | None,
        Query(ge=0, le=20000000, description="Minimum overlapping annual salary in the selected market currency."),
    ] = None
    salary_max: Annotated[
        int | None,
        Query(ge=0, le=20000000, description="Maximum overlapping annual salary in the selected market currency."),
    ] = None


def scoped_outputs(
    source_view: str = "all",
    role_family: str | None = None,
    location: str | None = None,
    salary_min: int | None = None,
    salary_max: int | None = None,
    country: str | None = None,
    city: str | None = None,
) -> dict[str, pd.DataFrame]:
    outputs = load_latest_outputs()
    view_name = SOURCE_VIEW_NAMES.get(source_view, "All sources")
    config = SOURCE_VIEW_OPTIONS[view_name]
    if view_name == "All sources" and not any([role_family, location, country, city, salary_min, salary_max]):
        return outputs

    scoped = outputs.copy()
    jobs = filter_by_sources(outputs["jobs"], config["jobs"])
    courses = filter_by_sources(outputs["courses"], config["courses"])
    scoped["jobs"] = filter_jobs(
        jobs,
        role_family=role_family,
        location=location,
        country=country,
        city=city,
        salary_min=salary_min,
        salary_max=salary_max,
        limit=max(len(jobs), 1),
    )
    scoped["courses"] = filter_courses(courses, role_family=role_family, limit=max(len(courses), 1))
    history = load_trend_history()
    if config["jobs"] is not None and not history.empty and "source_name" in history:
        history = history[history["source_name"].isin(config["jobs"])].copy()
    scoped["trend_history"] = filter_skill_trends(
        history,
        location=location,
        country=country,
        city=city,
        role_family=role_family,
        salary_min=salary_min,
        salary_max=salary_max,
        limit=max(len(history), 1),
    )
    scoped["skill_gaps"] = build_skill_gap_summary(scoped["jobs"], scoped["courses"])
    scoped["certifications"] = (
        build_certification_recommendations(scoped["skill_gaps"])
        if not scoped["skill_gaps"].empty
        else outputs["certifications"].iloc[0:0].copy()
    )
    return scoped


def scoped_outputs_for(scope: ScopeFilters) -> dict[str, pd.DataFrame]:
    return scoped_outputs(
        scope.source_view,
        scope.role_family,
        scope.location,
        scope.salary_min,
        scope.salary_max,
        scope.country,
        scope.city,
    )


@app.get("/")
def root() -> dict[str, object]:
    return {
        "message": "SkillSync API is running",
        "run_pipeline": "python pipeline.py",
        "docs": "/docs",
        "endpoints": [
            "/health",
            "/runs/latest",
            "/runs",
            "/source-runs",
            "/scheduler",
            "/kpis",
            "/skill-gaps",
            "/skill-trends",
            "/weekly-reports",
            "/skills/{skill}",
            "/job-facets",
            "/jobs",
            "/courses",
            "/quality",
            "/certifications",
            "/practice-projects",
            "/sources",
            "/role-families",
            "/datasets",
        ],
    }


@app.get("/health")
def health() -> dict[str, object]:
    catalog = latest_dataset_catalog()
    missing = [name for name, metadata in catalog.items() if metadata is None]
    return {
        "status": "ok" if not missing else "missing_data",
        "latest_run_id": latest_run_id(),
        "missing_datasets": missing,
    }


@app.get("/runs/latest")
def latest_run() -> dict[str, object]:
    outputs = load_latest_outputs()
    return {
        "run_id": latest_run_id(),
        "datasets": latest_dataset_catalog(),
        "record_counts": {name: int(len(df)) for name, df in outputs.items()},
    }

@app.get("/runs")
def run_history(limit: int = Query(50, ge=1, le=500)) -> list[dict[str, Any]]:
    if settings.read_from_postgres:
        warehouse_runs = load_warehouse_run_history(limit)
        if not warehouse_runs.empty:
            return dataframe_to_records(warehouse_runs)
    path = PROJECT_ROOT / "logs" / "pipeline_runs.csv"
    if not path.exists():
        return []
    runs = pd.read_csv(path)
    if "run_timestamp" in runs:
        runs = runs.sort_values("run_timestamp", ascending=False)
    return dataframe_to_records(runs.head(limit))



@app.get("/source-runs")
def source_run_history(
    limit: int = Query(200, ge=1, le=2000),
    run_id: str | None = Query(None, description="Filter source activity by pipeline run ID."),
) -> list[dict[str, Any]]:
    if settings.read_from_postgres:
        warehouse_runs = load_warehouse_source_runs(limit, run_id=run_id)
        if not warehouse_runs.empty:
            return dataframe_to_records(warehouse_runs)
    path = PROJECT_ROOT / "logs" / "source_runs.csv"
    if not path.exists():
        return []
    source_runs = pd.read_csv(path)
    if run_id and "run_id" in source_runs:
        source_runs = source_runs[source_runs["run_id"].astype(str) == run_id]
    if "completed_at" in source_runs:
        source_runs = source_runs.sort_values("completed_at", ascending=False)
    return dataframe_to_records(source_runs.head(limit))

@app.get("/scheduler")
def scheduler_status() -> dict[str, Any]:
    runs = run_history(limit=1)
    latest = runs[0].get("run_timestamp") if runs else None
    next_run = None
    if latest:
        parsed = pd.to_datetime(latest, errors="coerce", utc=True)
        if pd.notna(parsed):
            next_run = (parsed + pd.Timedelta(minutes=settings.schedule_interval_minutes)).isoformat()
    return {
        "interval_minutes": settings.schedule_interval_minutes,
        "run_on_start": settings.scheduler_run_on_start,
        "latest_run_timestamp": latest,
        "estimated_next_run": next_run,
    }


@app.get("/weekly-reports")
def weekly_reports(
    scope: Annotated[ScopeFilters, Depends()],
    limit: int = Query(12, ge=1, le=52),
) -> list[dict[str, Any]]:
    outputs = scoped_outputs_for(scope)
    runs_path = PROJECT_ROOT / "logs" / "pipeline_runs.csv"
    runs = pd.read_csv(runs_path) if runs_path.exists() else pd.DataFrame()
    trends = outputs.get("trend_history")
    if trends is None:
        trends = load_trend_history()
    return build_weekly_reports(
        trends,
        outputs["skill_gaps"],
        runs,
        limit=limit,
    )


@app.get("/kpis")
def kpis(
    scope: Annotated[ScopeFilters, Depends()],
) -> dict[str, Any]:
    return build_kpis(scoped_outputs_for(scope))


@app.get("/skill-gaps")
def skill_gaps(
    scope: Annotated[ScopeFilters, Depends()],
    status: str | None = Query(None, description="Filter by status, such as High opportunity."),
    category: str | None = Query(None, description="Filter by skill category."),
    min_gap: int | None = Query(None, description="Minimum gap score."),
    min_opportunity: int | None = Query(None, ge=0, le=100, description="Minimum Skill Opportunity Index."),
    label: str | None = Query(None, description="Filter by opportunity label, such as High-value."),
    limit: int = Query(100, ge=1, le=1000),
) -> list[dict[str, Any]]:
    outputs = scoped_outputs_for(scope)
    df = filter_skill_gaps(
        outputs["skill_gaps"],
        status=status,
        category=category,
        min_gap=min_gap,
        min_opportunity=min_opportunity,
        label=label,
        limit=limit,
    )
    return dataframe_to_records(df)


@app.get("/skill-trends")
def skill_trends(
    scope: Annotated[ScopeFilters, Depends()],
    skill: str | None = Query(None, description="Filter by skill, such as Python or SQL."),
    source_name: str | None = Query(None, description="Filter by source name."),
    role_category: str | None = Query(None, description="Filter by role category."),
    limit: int = Query(1000, ge=1, le=10000),
) -> list[dict[str, Any]]:
    history = load_trend_history()
    view_name = SOURCE_VIEW_NAMES.get(scope.source_view, "All sources")
    source_names = SOURCE_VIEW_OPTIONS[view_name]["jobs"]
    if source_names is not None and not history.empty and "source_name" in history:
        history = history[history["source_name"].isin(source_names)]
    df = filter_skill_trends(
        history,
        skill=skill,
        source_name=source_name,
        location=scope.location,
        country=scope.country,
        city=scope.city,
        role_category=role_category,
        limit=limit,
        role_family=scope.role_family,
        salary_min=scope.salary_min,
        salary_max=scope.salary_max,
    )
    return dataframe_to_records(df)


@app.get("/skills/{skill}")
def skill_detail(
    skill: str,
    scope: Annotated[ScopeFilters, Depends()],
) -> dict[str, Any]:
    return skill_profile(skill, scoped_outputs_for(scope))


@app.get("/job-facets")
def job_facets(
    scope: Annotated[ScopeFilters, Depends()],
) -> dict[str, Any]:
    jobs = scoped_outputs_for(scope)["jobs"]
    location_counts = (
        jobs["location"].fillna("Unknown").astype(str).value_counts()
        if not jobs.empty and "location" in jobs
        else pd.Series(dtype=int)
    )
    salary_lower = pd.to_numeric(jobs.get("salary_min", pd.Series(dtype=float)), errors="coerce")
    salary_upper = pd.to_numeric(jobs.get("salary_max", pd.Series(dtype=float)), errors="coerce")
    salary_rows = pd.concat([salary_lower, salary_upper], axis=1).dropna(how="all")
    countries: list[dict[str, Any]] = []
    if not jobs.empty and "country_code" in jobs:
        known = jobs[jobs["country_code"].fillna("").astype(str).str.strip() != ""].copy()
        groups = sorted(known.groupby("country_code", sort=False), key=lambda item: COUNTRY_ORDER.get(str(item[0]), 99))
        for country_code, group in groups:
            country_name = _first_text(group, "country")
            currency = _first_text(group, "salary_currency")
            city_counts = (
                group[group["city"].fillna("").astype(str).str.strip() != ""]["city"].value_counts()
                if "city" in group
                else pd.Series(dtype=int)
            )
            lower = pd.to_numeric(group.get("salary_min", pd.Series(dtype=float)), errors="coerce")
            upper = pd.to_numeric(group.get("salary_max", pd.Series(dtype=float)), errors="coerce")
            salaries = pd.concat([lower, upper], axis=1).dropna(how="all")
            countries.append({
                "country_code": str(country_code),
                "country": country_name,
                "currency": currency,
                "job_count": int(len(group)),
                "salary_records": int(len(salaries)),
                "salary_min": int(salaries.min().min()) if not salaries.empty else None,
                "salary_max": int(salaries.max().max()) if not salaries.empty else None,
                **_sample_confidence(len(group)),
                "cities": [{"city": name, "job_count": int(count)} for name, count in city_counts.items()],
            })
    return {
        "countries": countries,
        "locations": [
            {"location": location, "job_count": int(count)}
            for location, count in location_counts.items()
        ],
        "salary_min": int(salary_rows.min().min()) if not salary_rows.empty else None,
        "salary_max": int(salary_rows.max().max()) if not salary_rows.empty else None,
        "salary_records": int(len(salary_rows)),
        "salary_currency": "MIXED",
        "salary_note": "Annual salary in the selected country's local currency; postings without salary are excluded when a salary filter is active.",
    }


def _first_text(frame: pd.DataFrame, column: str) -> str:
    if column not in frame:
        return ""
    values = frame[column].dropna().astype(str)
    values = values[values.str.strip() != ""]
    return values.iloc[0] if not values.empty else ""


def _sample_confidence(job_count: int) -> dict[str, str]:
    if job_count < 10:
        return {
            "sample_confidence": "demo_only",
            "sample_note": "Too few postings for market-level conclusions; use this view to test the filters.",
        }
    if job_count < 30:
        return {
            "sample_confidence": "limited",
            "sample_note": "A limited sample that should be treated as illustrative, not representative.",
        }
    if job_count < 100:
        return {
            "sample_confidence": "directional",
            "sample_note": "Useful for directional exploration, but not representative labor-market research.",
        }
    return {
        "sample_confidence": "broader",
        "sample_note": "A broader collected sample that still depends on source and time coverage.",
    }


@app.get("/jobs")
def jobs(
    scope: Annotated[ScopeFilters, Depends()],
    skill: str | None = Query(None, description="Filter jobs containing a skill."),
    company: str | None = Query(None, description="Filter by company text."),
    remote_type: str | None = Query(None, description="Filter by Remote, Hybrid, or On-site."),
    limit: int = Query(100, ge=1, le=1000),
) -> list[dict[str, Any]]:
    outputs = scoped_outputs_for(scope)
    df = filter_jobs(outputs["jobs"], skill=skill, company=company, remote_type=remote_type, limit=limit)
    return dataframe_to_records(df)


@app.get("/courses")
def courses(
    scope: Annotated[ScopeFilters, Depends()],
    skill: str | None = Query(None, description="Filter courses containing a skill."),
    platform: str | None = Query(None, description="Filter by learning platform."),
    level: str | None = Query(None, description="Filter by level text."),
    limit: int = Query(100, ge=1, le=1000),
) -> list[dict[str, Any]]:
    outputs = scoped_outputs_for(scope)
    df = filter_courses(outputs["courses"], skill=skill, platform=platform, level=level, limit=limit)
    return dataframe_to_records(df)


@app.get("/certifications")
def certifications(
    scope: Annotated[ScopeFilters, Depends()],
    skill: str | None = Query(None, description="Filter by skill."),
    free_or_paid: str | None = Query(None, description="Filter by Free or Paid."),
    limit: int = Query(100, ge=1, le=1000),
) -> list[dict[str, Any]]:
    outputs = scoped_outputs_for(scope)
    df = outputs["certifications"].copy()
    if skill and "skill" in df:
        df = df[df["skill"].fillna("").astype(str).str.contains(skill, case=False, regex=False)]
    if free_or_paid and "free_or_paid" in df:
        df = df[df["free_or_paid"].fillna("").astype(str).str.lower() == free_or_paid.lower()]
    if "recommendation_score" in df:
        df = df.sort_values("recommendation_score", ascending=False)
    return dataframe_to_records(df.head(limit))


@app.get("/practice-projects")
def practice_projects(
    request: Request,
    skill: str = Query(..., min_length=1, description="Skill topic, such as dbt or Airflow."),
    limit: int = Query(8, ge=1, le=20),
) -> dict[str, Any]:
    """Return recently updated, beginner-friendly issues from skill-tagged GitHub repositories."""
    _enforce_practice_rate_limit(request)
    return asdict(recommend_practice_projects(skill=skill, limit=limit))


def _enforce_practice_rate_limit(request: Request) -> None:
    if not settings.practice_rate_limit_enabled:
        return
    client_host = request.client.host if request.client else "unknown"
    retry_after = PRACTICE_RATE_LIMITER.retry_after(
        key=client_host,
        limit=settings.practice_rate_limit_requests,
        window_seconds=settings.practice_rate_limit_window_seconds,
    )
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="Practice project requests are temporarily limited. Try again shortly.",
            headers={"Retry-After": str(retry_after)},
        )


@app.get("/quality")
def quality(
    status: str | None = Query(None, description="Filter by pass, warning, or fail."),
    severity: str | None = Query(None, description="Filter by low, medium, or high."),
) -> list[dict[str, Any]]:
    outputs = load_latest_outputs()
    df = quality_summary(outputs["quality"], status=status, severity=severity)
    return dataframe_to_records(df)


@app.get("/sources")
def sources(
    scope: Annotated[ScopeFilters, Depends()],
) -> list[dict[str, Any]]:
    return source_summary(scoped_outputs_for(scope))


@app.get("/datasets")
def datasets() -> dict[str, dict[str, str] | None]:
    return latest_dataset_catalog()


@app.get("/datasets/{dataset_name}/download")
def download_dataset(
    dataset_name: str,
    run_id: str | None = Query(None, max_length=80, pattern=r"^[A-Za-z0-9_-]+$"),
) -> Response:
    allowed_datasets = set(DATASET_NAMES.values())
    if dataset_name not in allowed_datasets:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    selected_run = run_id or latest_run_id()
    path = latest_processed_file(dataset_name, run_id=selected_run)
    if path is not None:
        return FileResponse(path, media_type="text/csv", filename=path.name)
    if settings.read_from_postgres and selected_run:
        warehouse_data = load_warehouse_dataset(dataset_name, selected_run)
        if not warehouse_data.empty:
            csv_buffer = StringIO()
            warehouse_data.to_csv(csv_buffer, index=False)
            filename = f"{dataset_name}_{selected_run}.csv"
            return StreamingResponse(
                iter([csv_buffer.getvalue()]),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            )
    raise HTTPException(status_code=404, detail="Dataset not found for this run.")


@app.get("/role-families")
def role_families() -> dict[str, object]:
    outputs = load_latest_outputs()
    jobs = outputs["jobs"]
    counts = jobs["role_family"].value_counts().to_dict() if "role_family" in jobs else {}
    return {"role_families": list(ROLE_FAMILIES), "job_counts": counts}
