from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import ConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = ConfigDict(
        env_prefix="MARKET_INTEL_",
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_url: str | None = None
    read_from_postgres: bool = False
    user_agent: str = "JobMarketSkillGapBot/0.1"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    raw_dir: Path = PROJECT_ROOT / "data" / "raw"
    processed_dir: Path = PROJECT_ROOT / "data" / "processed"
    api_data_limit: int = 500
    load_to_postgres: bool = False
    quality_gate_enabled: bool = True
    quality_gate_block_statuses: str = "fail"
    quality_gate_block_severities: str = "high"
    powerbi_export_source: str = "processed"
    job_source_mode: str = "seed"
    course_source_mode: str = "hybrid"
    course_source_url: str = "https://learn.microsoft.com/api/catalog/?type=modules&locale=en-us"
    course_source_limit: int = 200
    youtube_api_key: str | None = None
    youtube_source_limit: int = 12
    adzuna_app_id: str | None = None
    adzuna_app_key: str | None = None
    adzuna_country: str = "us"
    adzuna_countries: str = ""
    job_api_source_limit: int = 25
    github_token: str | None = None
    github_repository_limit: int = 5
    github_cache_minutes: int = 15
    github_updated_within_days: int = 180
    github_learning_path_limit: int = 10
    github_learning_path_min_stars: int = 10
    practice_rate_limit_enabled: bool = True
    practice_rate_limit_requests: int = 30
    practice_rate_limit_window_seconds: int = 60
    certification_source_mode: str = "curated"
    credential_engine_api_key: str | None = None
    credential_engine_api_url: str = "https://apps.credentialengine.org/assistant/search/ctdl"
    credential_engine_source_limit: int = 25
    schedule_interval_minutes: int = 1440
    scheduler_run_on_start: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def adzuna_country_list(self) -> list[str]:
        configured = self.adzuna_countries or self.adzuna_country
        return list(dict.fromkeys(code.strip().lower() for code in configured.split(",") if code.strip()))

    @property
    def quality_gate_statuses(self) -> set[str]:
        return self._normalized_csv(self.quality_gate_block_statuses)

    @property
    def quality_gate_severities(self) -> set[str]:
        return self._normalized_csv(self.quality_gate_block_severities)

    @staticmethod
    def _normalized_csv(value: str) -> set[str]:
        return {item.strip().lower() for item in value.split(",") if item.strip()}


settings = Settings()
