import unittest

from src.config.settings import Settings


class SettingsTests(unittest.TestCase):
    def test_cors_origins_are_trimmed_and_empty_values_are_removed(self) -> None:
        settings = Settings(cors_origins="http://localhost:3000, ,http://127.0.0.1:3000")

        self.assertEqual(
            settings.cors_origin_list,
            ["http://localhost:3000", "http://127.0.0.1:3000"],
        )

    def test_quality_gate_values_are_normalized(self) -> None:
        settings = Settings(
            quality_gate_block_statuses=" FAIL, warning ",
            quality_gate_block_severities=" HIGH, medium ",
        )

        self.assertEqual(settings.quality_gate_statuses, {"fail", "warning"})
        self.assertEqual(settings.quality_gate_severities, {"high", "medium"})

    def test_powerbi_uses_processed_fallback_by_default(self) -> None:
        settings = Settings()

        self.assertEqual(settings.powerbi_export_source, "processed")


if __name__ == "__main__":
    unittest.main()
