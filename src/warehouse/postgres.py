from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from src.config.settings import settings


SCHEMA_NAME = "market_intel"

WAREHOUSE_DATASETS = {
    "job_postings_clean": "job_postings",
    "course_listings_clean": "course_listings",
    "skill_gap_summary": "skill_gap_summary",
    "skill_trend_history": "skill_trend_history",
    "certification_recommendations": "certification_recommendations",
    "quality_summary": "quality_checks",
}


DDL_STATEMENTS = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME};",
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.job_postings (
        run_id TEXT NOT NULL,
        source_name TEXT,
        source_confidence TEXT,
        external_id TEXT,
        title TEXT,
        company TEXT,
        location TEXT,
        country_code TEXT,
        country TEXT,
        city TEXT,
        role_category TEXT,
        role_family TEXT,
        remote_type TEXT,
        salary_min NUMERIC,
        salary_max NUMERIC,
        salary_currency TEXT,
        posted_at TEXT,
        url TEXT,
        skills TEXT,
        skill_categories TEXT,
        skill_match_terms TEXT,
        skill_confidence NUMERIC,
        skill_count INT,
        collected_at TIMESTAMPTZ,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, source_name, external_id)
    );
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.course_listings (
        run_id TEXT NOT NULL,
        source_name TEXT,
        source_confidence TEXT,
        external_id TEXT,
        title TEXT,
        platform TEXT,
        level TEXT,
        rating NUMERIC,
        duration_minutes NUMERIC,
        subjects TEXT,
        roles TEXT,
        products TEXT,
        last_modified TEXT,
        url TEXT,
        skills TEXT,
        role_families TEXT,
        skill_categories TEXT,
        skill_match_terms TEXT,
        skill_confidence NUMERIC,
        skill_count INT,
        collected_at TIMESTAMPTZ,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, source_name, external_id)
    );
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.skill_gap_summary (
        run_id TEXT NOT NULL,
        skill TEXT NOT NULL,
        category TEXT,
        job_demand INT,
        course_supply INT,
        gap_score INT,
        demand_supply_ratio NUMERIC,
        demand_score INT,
        growth_score INT,
        salary_premium_score INT,
        course_supply_score INT,
        saturation_score INT,
        opportunity_index INT,
        opportunity_label TEXT,
        market_direction TEXT,
        target_job_roles TEXT,
        taxonomy_source TEXT,
        onet_evidence_status TEXT,
        onet_workplace_examples TEXT,
        role_families TEXT,
        onet_soc_codes TEXT,
        onet_occupations TEXT,
        onet_wage_median_annual NUMERIC,
        onet_growth_outlook TEXT,
        bls_growth_percent NUMERIC,
        bls_wage_year INT,
        bls_projection_period TEXT,
        onet_projected_openings NUMERIC,
        onet_reference_url TEXT,
        status TEXT,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, skill)
    );
    """,
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS source_confidence TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS role_category TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS role_family TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS country_code TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS country TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS city TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.job_postings ADD COLUMN IF NOT EXISTS salary_currency TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.course_listings ADD COLUMN IF NOT EXISTS source_confidence TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS demand_score INT;",
    f"ALTER TABLE {SCHEMA_NAME}.course_listings ADD COLUMN IF NOT EXISTS role_families TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS role_families TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS growth_score INT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS salary_premium_score INT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS course_supply_score INT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS saturation_score INT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS opportunity_index INT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS opportunity_label TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS market_direction TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS target_job_roles TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS taxonomy_source TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_evidence_status TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_workplace_examples TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_soc_codes TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_occupations TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_wage_median_annual NUMERIC;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_growth_outlook TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS bls_growth_percent NUMERIC;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS bls_wage_year INT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS bls_projection_period TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_projected_openings NUMERIC;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_gap_summary ADD COLUMN IF NOT EXISTS onet_reference_url TEXT;",
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.quality_checks (
        run_id TEXT NOT NULL,
        dataset TEXT NOT NULL,
        check_name TEXT NOT NULL,
        status TEXT,
        severity TEXT,
        records_checked INT,
        failed_count INT,
        message TEXT,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, dataset, check_name)
    );
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.skill_trend_history (
        run_id TEXT NOT NULL,
        run_timestamp TIMESTAMPTZ,
        source_name TEXT NOT NULL,
        skill TEXT NOT NULL,
        job_count INT,
        course_count INT,
        salary_min_avg NUMERIC,
        salary_max_avg NUMERIC,
        location TEXT NOT NULL,
        country_code TEXT,
        country TEXT,
        city TEXT,
        salary_currency TEXT,
        role_category TEXT NOT NULL,
        role_family TEXT,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, source_name, skill, location, role_category)
    );
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.certification_recommendations (
        run_id TEXT NOT NULL,
        skill TEXT NOT NULL,
        certification_name TEXT NOT NULL,
        provider TEXT,
        level TEXT,
        free_or_paid TEXT,
        estimated_cost_usd NUMERIC,
        target_roles TEXT,
        url TEXT,
        priority_score INT,
        role_families TEXT,
        source_name TEXT,
        source_confidence TEXT,
        last_verified DATE,
        opportunity_index NUMERIC,
        opportunity_label TEXT,
        job_demand NUMERIC,
        target_job_roles TEXT,
        market_priority NUMERIC,
        recommendation_score INT,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, skill, certification_name)
    );
    """,
    f"ALTER TABLE {SCHEMA_NAME}.certification_recommendations ADD COLUMN IF NOT EXISTS source_name TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.certification_recommendations ADD COLUMN IF NOT EXISTS source_confidence TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.certification_recommendations ADD COLUMN IF NOT EXISTS last_verified DATE;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_trend_history ADD COLUMN IF NOT EXISTS role_family TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_trend_history ADD COLUMN IF NOT EXISTS country_code TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_trend_history ADD COLUMN IF NOT EXISTS country TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_trend_history ADD COLUMN IF NOT EXISTS city TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.skill_trend_history ADD COLUMN IF NOT EXISTS salary_currency TEXT;",
    f"ALTER TABLE {SCHEMA_NAME}.certification_recommendations ADD COLUMN IF NOT EXISTS role_families TEXT;",
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.pipeline_runs (
        run_id TEXT PRIMARY KEY,
        run_timestamp TIMESTAMPTZ NOT NULL,
        job_records INT,
        course_records INT,
        unique_skills INT,
        trend_rows INT,
        top_opportunity_skill TEXT,
        postgres TEXT,
        quality_gate TEXT,
        loaded_at TIMESTAMPTZ DEFAULT NOW()
    );
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.source_runs (
        run_id TEXT NOT NULL,
        source_name TEXT NOT NULL,
        source_type TEXT NOT NULL,
        status TEXT,
        record_count INT,
        started_at TIMESTAMPTZ,
        completed_at TIMESTAMPTZ,
        duration_ms INT,
        error_type TEXT,
        error_message TEXT,
        loaded_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (run_id, source_name, source_type)
    );
    """,
)


def load_pipeline_outputs(
    run_id: str,
    jobs_df: pd.DataFrame,
    courses_df: pd.DataFrame,
    skill_gap_df: pd.DataFrame,
    skill_trend_df: pd.DataFrame,
    certification_df: pd.DataFrame,
    quality_df: pd.DataFrame,
    pipeline_run_df: pd.DataFrame | None = None,
    source_runs_df: pd.DataFrame | None = None,
) -> None:
    if not settings.db_url:
        raise RuntimeError("MARKET_INTEL_DB_URL is required when MARKET_INTEL_LOAD_TO_POSTGRES=true.")

    with psycopg2.connect(settings.db_url) as conn:
        with conn.cursor() as cur:
            for statement in DDL_STATEMENTS:
                cur.execute(statement)

            _insert_dataframe(cur, f"{SCHEMA_NAME}.job_postings", run_id, jobs_df)
            _insert_dataframe(cur, f"{SCHEMA_NAME}.course_listings", run_id, courses_df)
            _insert_dataframe(cur, f"{SCHEMA_NAME}.skill_gap_summary", run_id, skill_gap_df)
            _insert_dataframe(cur, f"{SCHEMA_NAME}.skill_trend_history", None, skill_trend_df)
            _insert_dataframe(cur, f"{SCHEMA_NAME}.certification_recommendations", run_id, certification_df)
            _insert_dataframe(cur, f"{SCHEMA_NAME}.quality_checks", run_id, quality_df)
            if pipeline_run_df is not None:
                _insert_dataframe(cur, f"{SCHEMA_NAME}.pipeline_runs", None, pipeline_run_df)
            if source_runs_df is not None:
                _insert_dataframe(cur, f"{SCHEMA_NAME}.source_runs", None, source_runs_df)


def latest_warehouse_run_id() -> str | None:
    if not settings.db_url:
        return None
    try:
        with psycopg2.connect(settings.db_url) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT run_id FROM {SCHEMA_NAME}.pipeline_runs ORDER BY run_timestamp DESC LIMIT 1"
                )
                row = cur.fetchone()
    except psycopg2.Error:
        return None
    return str(row[0]) if row else None


def load_latest_warehouse_outputs() -> dict[str, pd.DataFrame]:
    run_id = latest_warehouse_run_id()
    if not settings.db_url or not run_id:
        return {}

    output_names = {
        "jobs": "job_postings_clean",
        "courses": "course_listings_clean",
        "skill_gaps": "skill_gap_summary",
        "skill_trends": "skill_trend_history",
        "certifications": "certification_recommendations",
        "quality": "quality_summary",
    }
    try:
        with psycopg2.connect(settings.db_url) as conn:
            return {
                output_name: _query_dataframe(
                    conn,
                    f"SELECT * FROM {SCHEMA_NAME}.{WAREHOUSE_DATASETS[dataset_name]} WHERE run_id = %s",
                    (run_id,),
                )
                for output_name, dataset_name in output_names.items()
            }
    except psycopg2.Error:
        return {}


def load_warehouse_trend_history() -> pd.DataFrame:
    if not settings.db_url:
        return pd.DataFrame()
    try:
        with psycopg2.connect(settings.db_url) as conn:
            return _query_dataframe(
                conn,
                f"SELECT * FROM {SCHEMA_NAME}.skill_trend_history ORDER BY run_timestamp",
            )
    except psycopg2.Error:
        return pd.DataFrame()


def load_warehouse_run_history(limit: int) -> pd.DataFrame:
    if not settings.db_url:
        return pd.DataFrame()
    try:
        with psycopg2.connect(settings.db_url) as conn:
            return _query_dataframe(
                conn,
                f"SELECT * FROM {SCHEMA_NAME}.pipeline_runs ORDER BY run_timestamp DESC LIMIT %s",
                (limit,),
            )
    except psycopg2.Error:
        return pd.DataFrame()


def load_warehouse_source_runs(limit: int, run_id: str | None = None) -> pd.DataFrame:
    if not settings.db_url:
        return pd.DataFrame()
    where_clause = "WHERE run_id = %s" if run_id else ""
    params: tuple[Any, ...] = (run_id, limit) if run_id else (limit,)
    try:
        with psycopg2.connect(settings.db_url) as conn:
            return _query_dataframe(
                conn,
                f"SELECT * FROM {SCHEMA_NAME}.source_runs {where_clause} ORDER BY completed_at DESC LIMIT %s",
                params,
            )
    except psycopg2.Error:
        return pd.DataFrame()


def load_warehouse_dataset(dataset_name: str, run_id: str) -> pd.DataFrame:
    table_name = WAREHOUSE_DATASETS.get(dataset_name)
    if not settings.db_url or table_name is None:
        return pd.DataFrame()
    try:
        with psycopg2.connect(settings.db_url) as conn:
            return _query_dataframe(
                conn,
                f"SELECT * FROM {SCHEMA_NAME}.{table_name} WHERE run_id = %s",
                (run_id,),
            )
    except psycopg2.Error:
        return pd.DataFrame()


def _query_dataframe(conn, sql: str, params: tuple[Any, ...] = ()) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
        columns = [column.name for column in cur.description]
    return pd.DataFrame(rows, columns=columns)


def _insert_dataframe(cur, table_name: str, run_id: str | None, df: pd.DataFrame) -> None:
    if df.empty:
        return

    df_to_load = df.copy()
    if run_id is not None:
        df_to_load.insert(0, "run_id", run_id)
    columns = list(df_to_load.columns)
    values = [_normalize_row(row) for row in df_to_load.itertuples(index=False, name=None)]

    column_sql = ", ".join(columns)
    sql = f"""
        INSERT INTO {table_name} ({column_sql})
        VALUES %s
        ON CONFLICT DO NOTHING
    """
    execute_values(cur, sql, values, page_size=500)


def _normalize_row(row: Iterable[Any]) -> tuple[Any, ...]:
    return tuple(_normalize_value(value) for value in row)


def _normalize_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, Decimal):
        return value
    if hasattr(value, "item"):
        return value.item()
    return value
