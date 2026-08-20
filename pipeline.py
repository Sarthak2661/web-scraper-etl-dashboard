from __future__ import annotations

from collections.abc import Callable

from src.config.settings import settings
from src.ingestion.base import SourceConnector
from src.ingestion.course_sources import (
    CompositeCourseSource,
    MicrosoftLearnCourseSource,
    OfficialLearningCatalogSource,
    OpenCourseCatalogSource,
    UniversityOpenCourseSource,
    VendorDocsCourseSource,
    YouTubeLearningSource,
)
from src.ingestion.learning_sources import FreeCodeCampCurriculumSource, GitHubLearningPathSource
from src.ingestion.curated_job_source import CuratedDataJobsSource, CuratedTechnologyJobsSource
from src.ingestion.job_sources import (
    AdzunaJobsSource,
    ArbeitnowJobsSource,
    CompositeJobSource,
    EnterpriseAnalyticsJobsSource,
    HackerNewsWhoIsHiringSource,
    RemotiveJobsSource,
    StartupDataJobsSource,
)
from src.ingestion.seed_sources import SeedCourseListingSource, SeedJobPostingSource
from src.orchestration.pipeline_steps import (
    ingest_sources,
    load_postgres_if_enabled,
    run_quality_checks,
    transform_raw_records,
    write_run_log_from_paths,
)


def run_pipeline() -> dict[str, str]:
    ingested = ingest_sources(get_job_source(), get_course_source())
    run_id = ingested["run_id"]
    transformed = transform_raw_records(ingested["raw_jobs"], ingested["raw_courses"], run_id)
    quality = run_quality_checks(
        transformed["clean_jobs"],
        transformed["clean_courses"],
        transformed["skill_gap_summary"],
        run_id,
    )
    warehouse_status = load_postgres_if_enabled(
        clean_jobs_path=quality["validated_jobs"],
        clean_courses_path=quality["validated_courses"],
        skill_gap_path=transformed["skill_gap_summary"],
        skill_trend_path=transformed["skill_trend_history"],
        certification_path=transformed["certification_recommendations"],
        quality_path=quality["quality_summary"],
        run_id=run_id,
        source_run_log_path=ingested["source_run_log"],
    )

    outputs = {
        "run_id": run_id,
        "raw_jobs": ingested["raw_jobs"],
        "raw_courses": ingested["raw_courses"],
        "clean_jobs": transformed["clean_jobs"],
        "source_run_log": ingested["source_run_log"],
        "clean_courses": transformed["clean_courses"],
        "skill_gap_summary": transformed["skill_gap_summary"],
        "skill_trend_history": transformed["skill_trend_history"],
        "certification_recommendations": transformed["certification_recommendations"],
        "quality_summary": quality["quality_summary"],
        "quality_gate": quality["quality_gate"],
        "quarantined_jobs": quality["quarantined_jobs"],
        "quarantined_courses": quality["quarantined_courses"],
        "postgres": warehouse_status,
    }
    write_run_log_from_paths(
        run_id=run_id,
        clean_jobs_path=transformed["clean_jobs"],
        clean_courses_path=transformed["clean_courses"],
        skill_gap_path=transformed["skill_gap_summary"],
        skill_trend_path=transformed["skill_trend_history"],
        warehouse_status=warehouse_status,
        quality_gate_status=quality["quality_gate"],
    )
    return outputs


SourceFactory = Callable[[], SourceConnector]


def _curated_jobs() -> SourceConnector:
    return CompositeJobSource([CuratedDataJobsSource(), CuratedTechnologyJobsSource()])


def _official_job_apis() -> SourceConnector:
    return CompositeJobSource(
        [
            AdzunaJobsSource(),
            ArbeitnowJobsSource(),
            RemotiveJobsSource(),
            HackerNewsWhoIsHiringSource(),
        ]
    )


def _all_job_sources() -> SourceConnector:
    return CompositeJobSource(
        [
            CuratedDataJobsSource(),
            CuratedTechnologyJobsSource(),
            StartupDataJobsSource(),
            EnterpriseAnalyticsJobsSource(),
            AdzunaJobsSource(),
            ArbeitnowJobsSource(),
            RemotiveJobsSource(),
            HackerNewsWhoIsHiringSource(),
        ]
    )


JOB_SOURCE_REGISTRY: dict[str, SourceFactory] = {
    "seed": SeedJobPostingSource,
    "curated": _curated_jobs,
    "curated_data": _curated_jobs,
    "portfolio": _curated_jobs,
    "startup": StartupDataJobsSource,
    "startup_data": StartupDataJobsSource,
    "enterprise": EnterpriseAnalyticsJobsSource,
    "enterprise_analytics": EnterpriseAnalyticsJobsSource,
    "adzuna": AdzunaJobsSource,
    "adzuna_jobs": AdzunaJobsSource,
    "arbeitnow": ArbeitnowJobsSource,
    "arbeitnow_jobs": ArbeitnowJobsSource,
    "remotive": RemotiveJobsSource,
    "remotive_jobs": RemotiveJobsSource,
    "hn": HackerNewsWhoIsHiringSource,
    "hackernews": HackerNewsWhoIsHiringSource,
    "hackernews_who_is_hiring": HackerNewsWhoIsHiringSource,
    "job_apis": _official_job_apis,
    "official_apis": _official_job_apis,
    "api_jobs": _official_job_apis,
    "all": _all_job_sources,
    "all_demo": _all_job_sources,
    "portfolio_all": _all_job_sources,
    "five_sources": _all_job_sources,
}


def _hybrid_courses() -> SourceConnector:
    return CompositeCourseSource(
        [
            SeedCourseListingSource(),
            OpenCourseCatalogSource(),
            VendorDocsCourseSource(),
            UniversityOpenCourseSource(),
            OfficialLearningCatalogSource(),
        ]
    )


def _all_course_sources() -> SourceConnector:
    return CompositeCourseSource(
        [
            YouTubeLearningSource(),
            OpenCourseCatalogSource(),
            OfficialLearningCatalogSource(),
            VendorDocsCourseSource(),
            UniversityOpenCourseSource(),
            MicrosoftLearnCourseSource(),
            FreeCodeCampCurriculumSource(),
            GitHubLearningPathSource(),
        ]
    )


def _official_live_courses() -> SourceConnector:
    return CompositeCourseSource(
        [MicrosoftLearnCourseSource(), FreeCodeCampCurriculumSource(), GitHubLearningPathSource()]
    )


def _microsoft_open_courses() -> SourceConnector:
    return CompositeCourseSource([MicrosoftLearnCourseSource(), OpenCourseCatalogSource()])


COURSE_SOURCE_REGISTRY: dict[str, SourceFactory] = {
    "seed": SeedCourseListingSource,
    "open": OpenCourseCatalogSource,
    "open_catalog": OpenCourseCatalogSource,
    "curated_open": OpenCourseCatalogSource,
    "vendor": VendorDocsCourseSource,
    "vendor_docs": VendorDocsCourseSource,
    "university": UniversityOpenCourseSource,
    "university_open": UniversityOpenCourseSource,
    "youtube": YouTubeLearningSource,
    "youtube_learning": YouTubeLearningSource,
    "freecodecamp": FreeCodeCampCurriculumSource,
    "freecodecamp_curriculum": FreeCodeCampCurriculumSource,
    "github_learning": GitHubLearningPathSource,
    "github_learning_paths": GitHubLearningPathSource,
    "roadmaps": GitHubLearningPathSource,
    "hybrid": _hybrid_courses,
    "portfolio": _hybrid_courses,
    "multi": _hybrid_courses,
    "all": _all_course_sources,
    "all_demo": _all_course_sources,
    "portfolio_all": _all_course_sources,
    "five_sources": _all_course_sources,
    "official_live": _official_live_courses,
    "live_learning": _official_live_courses,
    "microsoft_open": _microsoft_open_courses,
    "microsoft_hybrid": _microsoft_open_courses,
    "microsoft": MicrosoftLearnCourseSource,
    "microsoft_learn": MicrosoftLearnCourseSource,
    "learn": MicrosoftLearnCourseSource,
}


def _get_source(mode: str, registry: dict[str, SourceFactory], source_type: str) -> SourceConnector:
    normalized_mode = mode.strip().lower()
    try:
        factory = registry[normalized_mode]
    except KeyError as error:
        supported_modes = ", ".join(sorted(registry))
        raise ValueError(
            f"Unsupported {source_type} source mode '{mode}'. Use one of: {supported_modes}."
        ) from error
    return factory()


def get_job_source() -> SourceConnector:
    return _get_source(settings.job_source_mode, JOB_SOURCE_REGISTRY, "job")


def get_course_source() -> SourceConnector:
    return _get_source(settings.course_source_mode, COURSE_SOURCE_REGISTRY, "course")


def main() -> None:
    outputs = run_pipeline()
    print("Pipeline run complete.")
    for name, path in outputs.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
