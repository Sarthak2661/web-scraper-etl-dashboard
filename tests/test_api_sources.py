from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from src.analytics.model import (
    filter_courses,
    filter_jobs,
    load_latest_outputs,
    load_trend_history,
    normalize_trend_roles,
    source_summary,
)
from api.main import ScopeFilters, app, certifications, scoped_outputs, skill_detail, source_run_history
from src.etl.transform import build_skill_gap_summary


class SourceSummaryTests(unittest.TestCase):
    @patch("src.analytics.model.load_latest_warehouse_outputs")
    def test_latest_outputs_prefer_warehouse_when_enabled(self, load_warehouse) -> None:
        warehouse_outputs = {"jobs": pd.DataFrame([{"title": "Warehouse role"}])}
        load_warehouse.return_value = warehouse_outputs

        with patch("src.analytics.model.settings.read_from_postgres", True):
            outputs = load_latest_outputs()

        self.assertIs(outputs, warehouse_outputs)

    @patch("api.main.load_warehouse_source_runs")
    def test_source_run_history_prefers_warehouse_when_enabled(self, load_warehouse_runs) -> None:
        load_warehouse_runs.return_value = pd.DataFrame(
            [{"run_id": "hosted-run", "source_name": "arbeitnow_jobs", "status": "success"}]
        )

        with patch("api.main.settings.read_from_postgres", True):
            records = source_run_history(limit=20, run_id=None)

        self.assertEqual(records[0]["run_id"], "hosted-run")
        load_warehouse_runs.assert_called_once_with(20, run_id=None)

    @patch("src.analytics.model.completed_run_ids", return_value={"complete"})
    @patch("src.analytics.model.read_all_dataframes")
    def test_trend_history_excludes_unfinished_runs(self, read_history, _completed_runs) -> None:
        read_history.return_value = pd.DataFrame(
            [
                {"run_id": "complete", "skill": "SQL"},
                {"run_id": "in-progress", "skill": "Python"},
            ]
        )

        with patch("src.analytics.model.settings.read_from_postgres", False):
            trends = load_trend_history()

        self.assertEqual(trends["run_id"].tolist(), ["complete"])

    def test_scope_filters_are_shared_query_parameters(self) -> None:
        schema = app.openapi()
        scoped_routes = {
            "/weekly-reports",
            "/kpis",
            "/skill-gaps",
            "/skill-trends",
            "/skills/{skill}",
            "/job-facets",
            "/jobs",
            "/courses",
            "/certifications",
            "/sources",
        }

        for route in scoped_routes:
            with self.subTest(route=route):
                parameters = {
                    parameter["name"]: parameter
                    for parameter in schema["paths"][route]["get"]["parameters"]
                }
                self.assertIn("source_view", parameters)
                self.assertIn("role_family", parameters)
                self.assertIn("location", parameters)
                self.assertIn("country", parameters)
                self.assertIn("city", parameters)
                self.assertIn("salary_min", parameters)
                self.assertIn("salary_max", parameters)
                self.assertEqual(
                    parameters["source_view"]["schema"]["pattern"],
                    "^(demo|live|curated|all)$",
                )

    def test_empty_skill_gap_summary_keeps_stable_schema(self) -> None:
        summary = build_skill_gap_summary(pd.DataFrame(), pd.DataFrame())

        self.assertTrue(summary.empty)
        self.assertIn("opportunity_index", summary.columns)
        self.assertIn("target_job_roles", summary.columns)

    def test_source_summary_keeps_confidence_labels(self) -> None:
        outputs = {
            "jobs": pd.DataFrame(
                [
                    {"source_name": "arbeitnow", "source_confidence": "live_verified"},
                    {"source_name": "arbeitnow", "source_confidence": "live_verified"},
                ]
            ),
            "courses": pd.DataFrame(
                [{"source_name": "seed_courses", "source_confidence": "fallback_learning"}]
            ),
        }

        rows = source_summary(outputs)

        self.assertEqual(
            rows,
            [
                {
                    "dataset": "jobs",
                    "source_name": "arbeitnow",
                    "source_confidence": "live_verified",
                    "record_count": 2,
                },
                {
                    "dataset": "courses",
                    "source_name": "seed_courses",
                    "source_confidence": "fallback_learning",
                    "record_count": 1,
                },
            ],
        )

    @patch("api.main.build_certification_recommendations")
    @patch("api.main.build_skill_gap_summary")
    @patch("api.main.load_latest_outputs")
    def test_scoped_outputs_filters_live_sources_without_mutating_raw_data(
        self,
        load_outputs,
        build_gaps,
        build_certifications,
    ) -> None:
        jobs = pd.DataFrame(
            [
                {"source_name": "arbeitnow_jobs", "title": "Live role"},
                {"source_name": "curated_data_jobs", "title": "Curated role"},
            ]
        )
        courses = pd.DataFrame(
            [
                {"source_name": "microsoft_learn_catalog", "title": "Live course"},
                {"source_name": "open_course_catalog", "title": "Curated course"},
            ]
        )
        load_outputs.return_value = {
            "jobs": jobs,
            "courses": courses,
            "skill_gaps": pd.DataFrame(),
            "certifications": pd.DataFrame(),
        }
        build_gaps.return_value = pd.DataFrame([{"skill": "SQL"}])
        build_certifications.return_value = pd.DataFrame([{"skill": "SQL"}])

        scoped = scoped_outputs("live")

        self.assertEqual(scoped["jobs"]["source_name"].tolist(), ["arbeitnow_jobs"])
        self.assertEqual(scoped["courses"]["source_name"].tolist(), ["microsoft_learn_catalog"])
        self.assertEqual(jobs["source_name"].tolist(), ["arbeitnow_jobs", "curated_data_jobs"])

    def test_role_family_filters_jobs_and_courses(self) -> None:
        jobs = pd.DataFrame(
            [
                {"title": "Backend Engineer", "role_family": "Software Engineering"},
                {"title": "Oracle DBA", "role_family": "Database"},
            ]
        )
        courses = pd.DataFrame(
            [
                {"title": "React", "role_families": "Software Engineering"},
                {"title": "PostgreSQL Admin", "role_families": "Database|Data & Analytics"},
            ]
        )

        filtered_jobs = filter_jobs(jobs, role_family="Database")
        filtered_courses = filter_courses(courses, role_family="Database")

        self.assertEqual(filtered_jobs["title"].tolist(), ["Oracle DBA"])
        self.assertEqual(filtered_courses["title"].tolist(), ["PostgreSQL Admin"])

    def test_job_filters_use_location_text_and_salary_overlap(self) -> None:
        jobs = pd.DataFrame(
            [
                {"title": "Remote API Engineer", "location": "Remote", "salary_min": 90000, "salary_max": 120000},
                {"title": "Boston Platform Engineer", "location": "Boston, MA", "salary_min": 130000, "salary_max": 165000},
                {"title": "Chicago Analyst", "location": "Chicago, IL", "salary_min": None, "salary_max": None},
            ]
        )

        remote = filter_jobs(jobs, location="remote")
        salary_band = filter_jobs(jobs, salary_min=115000, salary_max=140000)

        self.assertEqual(remote["title"].tolist(), ["Remote API Engineer"])
        self.assertEqual(
            salary_band["title"].tolist(),
            ["Remote API Engineer", "Boston Platform Engineer"],
        )

    def test_legacy_trend_roles_are_normalized(self) -> None:
        trends = pd.DataFrame([
            {"role_category": "Data Engineering", "role_family": None},
            {"role_category": "Data Science", "role_family": ""},
        ])

        normalized = normalize_trend_roles(trends)

        self.assertEqual(normalized["role_category"].tolist(), ["Data Engineer", "Data Scientist"])
        self.assertEqual(normalized["role_family"].tolist(), ["Data & Analytics", "AI & Machine Learning"])

    @patch("api.main.skill_profile")
    @patch("api.main.scoped_outputs")
    def test_skill_detail_passes_role_family_to_scope(self, scoped, profile) -> None:
        scoped.return_value = {"jobs": pd.DataFrame()}
        profile.return_value = {"skill": "Python"}

        result = skill_detail(
            "Python",
            scope=ScopeFilters(source_view="curated", role_family="Software Engineering"),
        )

        self.assertEqual(result, {"skill": "Python"})
        scoped.assert_called_once_with("curated", "Software Engineering", None, None, None, None, None)

    @patch("api.main.scoped_outputs")
    def test_certifications_accepts_role_family_without_runtime_error(self, scoped) -> None:
        scoped.return_value = {
            "certifications": pd.DataFrame([
                {"skill": "Kubernetes", "certification": "CKA", "recommendation_score": 80}
            ])
        }

        rows = certifications(
            scope=ScopeFilters(source_view="curated", role_family="Cloud & Platform"),
            skill=None,
            free_or_paid=None,
            limit=100,
        )

        self.assertEqual(rows[0]["certification"], "CKA")
        scoped.assert_called_once_with("curated", "Cloud & Platform", None, None, None, None, None)

    def test_source_run_history_filters_and_sorts_activity(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_dir = Path(temp_dir) / "logs"
            log_dir.mkdir()
            pd.DataFrame(
                [
                    {
                        "run_id": "run-2",
                        "source_name": "remotive_jobs",
                        "status": "failed",
                        "completed_at": "2026-07-20T10:02:00+00:00",
                    },
                    {
                        "run_id": "run-1",
                        "source_name": "arbeitnow_jobs",
                        "status": "success",
                        "completed_at": "2026-07-20T10:01:00+00:00",
                    },
                ]
            ).to_csv(log_dir / "source_runs.csv", index=False)

            with patch("api.main.PROJECT_ROOT", Path(temp_dir)):
                rows = source_run_history(limit=10, run_id="run-2")

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source_name"], "remotive_jobs")
        self.assertEqual(rows[0]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
