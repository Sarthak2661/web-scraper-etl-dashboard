from __future__ import annotations

import unittest
from pathlib import Path

from src.analytics.powerbi import POWERBI_TABLES
from src.analytics.powerbi_warehouse import DBT_EXPORT_QUERIES


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class RepositorySafetyTests(unittest.TestCase):
    def test_security_policy_is_present(self) -> None:
        policy = (PROJECT_ROOT / "SECURITY.md").read_text(encoding="utf-8")

        self.assertIn("Reporting A Vulnerability", policy)
        self.assertIn("Deployment Scope", policy)

    def test_powerbi_parameter_does_not_expose_a_user_directory(self) -> None:
        expressions = (
            PROJECT_ROOT
            / "powerbi"
            / "SkillSync.SemanticModel"
            / "definition"
            / "expressions.tmdl"
        ).read_text(encoding="utf-8-sig")

        self.assertNotIn("C:\\Users\\", expressions)
        self.assertIn('PowerBIExportPath = "powerbi\\export"', expressions)

    def test_airflow_uses_reliable_source_defaults(self) -> None:
        compose = (PROJECT_ROOT / "docker-compose.airflow.yml").read_text(encoding="utf-8")

        self.assertIn("MARKET_INTEL_JOB_SOURCE_MODE:-curated", compose)
        self.assertIn("MARKET_INTEL_COURSE_SOURCE_MODE:-hybrid", compose)

    def test_dbt_export_covers_the_complete_powerbi_contract(self) -> None:
        self.assertEqual(set(DBT_EXPORT_QUERIES), set(POWERBI_TABLES))


if __name__ == "__main__":
    unittest.main()
