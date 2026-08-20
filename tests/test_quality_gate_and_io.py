from __future__ import annotations

import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from src.config.settings import settings
from src.etl.io import append_dataframe, parse_run_timestamp, run_timestamp, save_dataframe_to_path
from src.orchestration.pipeline_steps import load_postgres_if_enabled
from src.quality.checks import _missing_required
from src.quality.gate import blocking_quality_checks, split_invalid_rows


class QualityGateTests(unittest.TestCase):
    def test_gate_selects_only_configured_status_and_severity(self) -> None:
        quality = pd.DataFrame(
            [
                {"check_name": "required", "status": "fail", "severity": "high"},
                {"check_name": "duplicates", "status": "fail", "severity": "medium"},
                {"check_name": "sample", "status": "warning", "severity": "high"},
            ]
        )

        blocked = blocking_quality_checks(quality, statuses={"fail"}, severities={"high"})

        self.assertEqual(blocked["check_name"].tolist(), ["required"])

    def test_invalid_rows_are_quarantined_with_reasons(self) -> None:
        jobs = pd.DataFrame(
            [
                {
                    "source_name": "source",
                    "external_id": "j1",
                    "title": "Engineer",
                    "company": "Example",
                    "url": "https://example.com/jobs/1",
                    "salary_min": 100000,
                    "salary_max": 140000,
                },
                {
                    "source_name": "source",
                    "external_id": "j2",
                    "title": "Engineer",
                    "company": None,
                    "url": "https://example.com/jobs/2",
                    "salary_min": 150000,
                    "salary_max": 100000,
                },
            ]
        )
        courses = pd.DataFrame(
            [
                {
                    "source_name": "source-a",
                    "external_id": "c1",
                    "title": "SQL",
                    "platform": "Example",
                    "url": "https://example.com/courses/sql",
                },
                {
                    "source_name": "source-b",
                    "external_id": "c2",
                    "title": "SQL duplicate",
                    "platform": "Example",
                    "url": "https://example.com/courses/sql/",
                },
            ]
        )

        valid_jobs, quarantined_jobs, valid_courses, quarantined_courses = split_invalid_rows(
            jobs,
            courses,
        )

        self.assertEqual(len(valid_jobs), 1)
        self.assertEqual(len(quarantined_jobs), 1)
        self.assertIn("missing_required_fields", quarantined_jobs.loc[0, "quarantine_reasons"])
        self.assertIn("invalid_salary_range", quarantined_jobs.loc[0, "quarantine_reasons"])
        self.assertEqual(len(valid_courses), 1)
        self.assertEqual(quarantined_courses.loc[0, "quarantine_reasons"], "duplicate_url")

    def test_blank_required_values_fail_the_quality_check(self) -> None:
        result = _missing_required(
            pd.DataFrame([{"external_id": "j1", "title": "  "}]),
            "jobs",
            ["external_id", "title"],
        )

        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["failed_count"], 1)

    @patch("src.orchestration.pipeline_steps.load_pipeline_outputs")
    def test_high_severity_failure_blocks_postgres_load(self, load_outputs) -> None:
        with TemporaryDirectory() as temp_dir:
            quality_path = Path(temp_dir) / "quality.csv"
            pd.DataFrame(
                [{"status": "fail", "severity": "high", "check_name": "required"}]
            ).to_csv(quality_path, index=False)
            with (
                patch.object(settings, "load_to_postgres", True),
                patch.object(settings, "quality_gate_enabled", True),
                patch.object(settings, "quality_gate_block_statuses", "fail"),
                patch.object(settings, "quality_gate_block_severities", "high"),
            ):
                status = load_postgres_if_enabled(
                    clean_jobs_path="unused.csv",
                    clean_courses_path="unused.csv",
                    skill_gap_path="unused.csv",
                    skill_trend_path="unused.csv",
                    certification_path="unused.csv",
                    quality_path=str(quality_path),
                    run_id="run-1",
                )

        self.assertEqual(status, "blocked_quality_gate")
        load_outputs.assert_not_called()

    @patch("src.orchestration.pipeline_steps.load_pipeline_outputs")
    def test_disabled_gate_allows_postgres_load(self, load_outputs) -> None:
        with TemporaryDirectory() as temp_dir:
            paths = {}
            for name in ["jobs", "courses", "gaps", "trends", "certifications"]:
                path = Path(temp_dir) / f"{name}.csv"
                pd.DataFrame([{"value": name}]).to_csv(path, index=False)
                paths[name] = path
            quality_path = Path(temp_dir) / "quality.csv"
            pd.DataFrame([{"status": "fail", "severity": "high"}]).to_csv(
                quality_path,
                index=False,
            )
            with (
                patch.object(settings, "load_to_postgres", True),
                patch.object(settings, "quality_gate_enabled", False),
            ):
                status = load_postgres_if_enabled(
                    clean_jobs_path=str(paths["jobs"]),
                    clean_courses_path=str(paths["courses"]),
                    skill_gap_path=str(paths["gaps"]),
                    skill_trend_path=str(paths["trends"]),
                    certification_path=str(paths["certifications"]),
                    quality_path=str(quality_path),
                    run_id="run-1",
                )

        self.assertEqual(status, "loaded")
        load_outputs.assert_called_once()
        call_kwargs = load_outputs.call_args.kwargs
        self.assertEqual(call_kwargs["pipeline_run_df"].loc[0, "run_id"], "run-1")
        self.assertEqual(call_kwargs["pipeline_run_df"].loc[0, "postgres"], "loaded")
        self.assertTrue(call_kwargs["source_runs_df"].empty)


class ConcurrentIoTests(unittest.TestCase):
    def test_run_ids_are_unique_and_keep_a_parseable_timestamp(self) -> None:
        run_ids = {run_timestamp() for _ in range(100)}

        self.assertEqual(len(run_ids), 100)
        self.assertTrue(all(parse_run_timestamp(run_id) is not None for run_id in run_ids))

    def test_dataframe_write_is_atomic(self) -> None:
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "output.csv"
            save_dataframe_to_path(pd.DataFrame([{"value": 1}]), path)

            self.assertEqual(pd.read_csv(path)["value"].tolist(), [1])
            self.assertEqual(list(path.parent.glob(".*.tmp")), [])

    def test_concurrent_log_appends_do_not_drop_rows(self) -> None:
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runs.csv"

            def append_row(value: int) -> None:
                append_dataframe(pd.DataFrame([{"run": value}]), path)

            with ThreadPoolExecutor(max_workers=8) as executor:
                list(executor.map(append_row, range(20)))

            rows = pd.read_csv(path)

        self.assertEqual(sorted(rows["run"].tolist()), list(range(20)))


if __name__ == "__main__":
    unittest.main()
