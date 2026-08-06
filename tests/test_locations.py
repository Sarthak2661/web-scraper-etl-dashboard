from __future__ import annotations

import unittest

import pandas as pd

from src.analytics.model import filter_jobs
from src.domain.locations import normalize_market_location
from src.etl.transform import normalize_job_postings
from src.ingestion.base import RawRecord
from datetime import datetime, timezone


class MarketLocationTests(unittest.TestCase):
    def test_supported_cities_map_to_country_and_currency(self) -> None:
        cases = {
            "Bengaluru India": ("IN", "India", "Bengaluru", "INR"),
            "New York NY": ("US", "United States", "New York", "USD"),
            "London United Kingdom": ("GB", "United Kingdom", "London", "GBP"),
            "Dublin Ireland": ("IE", "Ireland", "Dublin", "EUR"),
            "Berlin Germany": ("DE", "Germany", "Berlin", "EUR"),
            "Dubai UAE": ("AE", "United Arab Emirates", "Dubai", "AED"),
        }
        for location, expected in cases.items():
            with self.subTest(location=location):
                result = normalize_market_location(location)
                self.assertEqual((result.country_code, result.country, result.city, result.currency), expected)

    def test_remote_only_location_is_not_assigned_to_a_country(self) -> None:
        result = normalize_market_location("Remote")
        self.assertEqual(result.country_code, "")
        self.assertEqual(result.city, "")

    def test_normalized_jobs_keep_local_salary_currency(self) -> None:
        record = RawRecord(
            source_name="test_source",
            source_type="job_posting",
            source_url="https://example.com/job",
            collected_at=datetime.now(timezone.utc),
            payload={
                "external_id": "job-1",
                "title": "Data Engineer",
                "company": "Example",
                "location": "Bengaluru India",
                "remote_type": "Hybrid",
                "salary_min": 2000000,
                "salary_max": 3000000,
                "description": "Python SQL Airflow",
                "url": "https://example.com/job",
            },
        )
        row = normalize_job_postings([record]).iloc[0]
        self.assertEqual(row["country_code"], "IN")
        self.assertEqual(row["city"], "Bengaluru")
        self.assertEqual(row["salary_currency"], "INR")

    def test_country_city_and_local_salary_filters_compose(self) -> None:
        jobs = pd.DataFrame([
            {"title": "India role", "country_code": "IN", "city": "Bengaluru", "salary_min": 2000000, "salary_max": 3000000},
            {"title": "UK role", "country_code": "GB", "city": "London", "salary_min": 65000, "salary_max": 85000},
        ])
        result = filter_jobs(jobs, country="IN", city="Bengaluru", salary_min=2500000)
        self.assertEqual(result["title"].tolist(), ["India role"])


if __name__ == "__main__":
    unittest.main()
