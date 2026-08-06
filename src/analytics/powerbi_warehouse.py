from __future__ import annotations

from typing import Any

import pandas as pd
import psycopg2


LATEST_RUN_QUERY = "select max(run_id) from market_intel.skill_gap_summary"

DBT_EXPORT_QUERIES = {
    "fact_job_skill_mentions": """
        select * from analytics.fact_job_skill_mentions where run_id = %s
    """,
    "fact_course_skill_coverage": """
        select * from analytics.fact_course_skill_coverage where run_id = %s
    """,
    "fact_skill_trend_history": "select * from analytics.fact_skill_trend_history",
    "dim_skill": """
        select skill_key, skill, category, taxonomy_source, onet_evidence_status
        from analytics.dim_skill
    """,
    "dim_role": "select role_key, role_name, role_family from analytics.dim_role",
    "dim_location": "select location_key, location from analytics.dim_location",
    "dim_source": "select source_key, source_name, source_confidence from analytics.dim_source",
    "dim_time": "select time_key, run_id, run_timestamp, year, month, week, day from analytics.dim_time",
    "mart_skill_opportunity": """
        select * from analytics.mart_skill_opportunity where run_id = %s
    """,
    "mart_role_skill_demand": "select * from analytics.mart_role_skill_demand",
    "mart_role_readiness_inputs": "select * from analytics.mart_role_readiness_inputs",
    "fact_jobs": """
        select
            run_id, job_key, source_name, source_confidence, external_id, title, company,
            location, role_category, role_family, remote_type, salary_min, salary_max,
            posted_at, url, skill_confidence, skill_count, collected_at
        from staging.stg_jobs
        where run_id = %s
    """,
    "fact_courses": """
        select
            run_id,
            md5(concat_ws('|', run_id, source_name, external_id)) as course_key,
            source_name, source_confidence, external_id, title, platform, level, rating,
            duration_minutes, subjects, roles, products, last_modified, url, role_families,
            skill_confidence, skill_count, collected_at
        from market_intel.course_listings
        where run_id = %s
    """,
    "fact_certification_recommendations": """
        select
            run_id, skill, certification_name, provider, level, free_or_paid,
            estimated_cost_usd, target_roles, url, priority_score, source_name,
            source_confidence, last_verified, role_families, opportunity_index,
            opportunity_label, job_demand, target_job_roles, market_priority,
            recommendation_score
        from market_intel.certification_recommendations
        where run_id = %s
    """,
    "fact_quality_checks": """
        select run_id, dataset, check_name, status, severity, records_checked, failed_count, message
        from market_intel.quality_checks
        where run_id = %s
    """,
}

RUN_SCOPED_TABLES = {
    "fact_job_skill_mentions",
    "fact_course_skill_coverage",
    "mart_skill_opportunity",
    "fact_jobs",
    "fact_courses",
    "fact_certification_recommendations",
    "fact_quality_checks",
}


def load_dbt_powerbi_tables(db_url: str | None) -> dict[str, pd.DataFrame]:
    if not db_url:
        raise RuntimeError(
            "MARKET_INTEL_DB_URL is required when MARKET_INTEL_POWERBI_EXPORT_SOURCE=dbt."
        )

    try:
        with psycopg2.connect(db_url) as connection:
            latest = _query_dataframe(connection, LATEST_RUN_QUERY)
            run_id = latest.iat[0, 0] if not latest.empty else None
            if not run_id:
                raise RuntimeError("The warehouse has no completed SkillSync runs to export.")

            return {
                table_name: _query_dataframe(
                    connection,
                    query,
                    (run_id,) if table_name in RUN_SCOPED_TABLES else None,
                )
                for table_name, query in DBT_EXPORT_QUERIES.items()
            }
    except psycopg2.Error as error:
        raise RuntimeError(
            "Could not export the dbt reporting model. Run the PostgreSQL load and `dbt build` "
            "before using MARKET_INTEL_POWERBI_EXPORT_SOURCE=dbt."
        ) from error


def _query_dataframe(
    connection: Any,
    query: str,
    parameters: tuple[object, ...] | None = None,
) -> pd.DataFrame:
    with connection.cursor() as cursor:
        cursor.execute(query, parameters)
        columns = [description.name for description in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=columns)
