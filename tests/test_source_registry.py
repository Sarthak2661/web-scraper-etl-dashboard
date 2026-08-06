from __future__ import annotations

import unittest
from unittest.mock import patch

from pipeline import COURSE_SOURCE_REGISTRY, JOB_SOURCE_REGISTRY, get_course_source, get_job_source
from src.config.settings import settings
from src.ingestion.seed_sources import SeedCourseListingSource, SeedJobPostingSource


class SourceRegistryTests(unittest.TestCase):
    def test_every_job_mode_builds_a_connector(self) -> None:
        for mode, factory in JOB_SOURCE_REGISTRY.items():
            with self.subTest(mode=mode):
                self.assertTrue(callable(factory().fetch))

    def test_every_course_mode_builds_a_connector(self) -> None:
        for mode, factory in COURSE_SOURCE_REGISTRY.items():
            with self.subTest(mode=mode):
                self.assertTrue(callable(factory().fetch))

    def test_job_mode_is_normalized_before_lookup(self) -> None:
        with patch.object(settings, "job_source_mode", " SEED "):
            self.assertIsInstance(get_job_source(), SeedJobPostingSource)

    def test_course_mode_is_normalized_before_lookup(self) -> None:
        with patch.object(settings, "course_source_mode", " SEED "):
            self.assertIsInstance(get_course_source(), SeedCourseListingSource)

    def test_unknown_job_mode_lists_supported_values(self) -> None:
        with patch.object(settings, "job_source_mode", "missing"):
            with self.assertRaisesRegex(ValueError, "Unsupported job source mode 'missing'"):
                get_job_source()

    def test_unknown_course_mode_lists_supported_values(self) -> None:
        with patch.object(settings, "course_source_mode", "missing"):
            with self.assertRaisesRegex(ValueError, "Unsupported course source mode 'missing'"):
                get_course_source()


if __name__ == "__main__":
    unittest.main()
