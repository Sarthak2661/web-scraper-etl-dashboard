import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

import api.main as api_main
from src.analytics.model import latest_dataset_catalog
from src.config.settings import settings
from src.security.rate_limit import SlidingWindowRateLimiter


class ApiSafetyTests(unittest.TestCase):
    def test_dataset_catalog_returns_safe_metadata_instead_of_host_paths(self) -> None:
        run_id = "20260807_120000_000001_abcdef12"
        dataset = "job_postings_clean"
        original_processed_dir = settings.processed_dir
        try:
            with TemporaryDirectory() as temp_dir:
                settings.processed_dir = Path(temp_dir)
                path = settings.processed_dir / f"{dataset}_{run_id}.csv"
                path.write_text("title\nData Engineer\n", encoding="utf-8")
                with (
                    patch("src.analytics.model.settings.read_from_postgres", False),
                    patch("src.analytics.model.latest_completed_run_id", return_value=run_id),
                ):
                    catalog = latest_dataset_catalog()
        finally:
            settings.processed_dir = original_processed_dir

        entry = catalog[dataset]
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry["filename"], path.name)
        self.assertEqual(entry["run_id"], run_id)
        self.assertEqual(
            entry["download_url"],
            f"/datasets/{dataset}/download?run_id={run_id}",
        )
        self.assertNotIn(temp_dir, str(entry))

    def test_download_route_rejects_unknown_dataset_names(self) -> None:
        with self.assertRaises(HTTPException) as caught:
            api_main.download_dataset("../.env", run_id=None)

        self.assertEqual(caught.exception.status_code, 404)

    def test_practice_rate_limit_returns_retry_after(self) -> None:
        request = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"))
        limiter = SlidingWindowRateLimiter()
        with (
            patch.object(api_main, "PRACTICE_RATE_LIMITER", limiter),
            patch.object(api_main.settings, "practice_rate_limit_enabled", True),
            patch.object(api_main.settings, "practice_rate_limit_requests", 1),
            patch.object(api_main.settings, "practice_rate_limit_window_seconds", 60),
        ):
            api_main._enforce_practice_rate_limit(request)
            with self.assertRaises(HTTPException) as caught:
                api_main._enforce_practice_rate_limit(request)

        self.assertEqual(caught.exception.status_code, 429)
        self.assertEqual(caught.exception.headers["Retry-After"], "60")

    def test_sample_confidence_is_conservative_for_small_markets(self) -> None:
        self.assertEqual(api_main._sample_confidence(3)["sample_confidence"], "demo_only")
        self.assertEqual(api_main._sample_confidence(38)["sample_confidence"], "directional")

    def test_rate_limiter_bounds_the_number_of_client_buckets(self) -> None:
        limiter = SlidingWindowRateLimiter(max_keys=2)

        limiter.retry_after("client-1", limit=5, window_seconds=60, now=1)
        limiter.retry_after("client-2", limit=5, window_seconds=60, now=1)
        limiter.retry_after("client-3", limit=5, window_seconds=60, now=1)

        self.assertLessEqual(len(limiter._events), 2)


if __name__ == "__main__":
    unittest.main()
