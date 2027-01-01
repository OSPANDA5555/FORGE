import unittest
from unittest.mock import patch

from checks import execute
from policy import REQUIRED, disposition, eligible


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.results = dict.fromkeys(REQUIRED, "success")

    def test_clean(self):
        self.assertTrue(eligible(self.results))

    def test_failed_regression(self):
        self.assertFalse(eligible(dict(self.results, regression="failure")))

    def test_incomplete(self):
        for outcome in ("skipped", "cancelled", "failure"):
            self.assertFalse(eligible(dict(self.results, secrets=outcome)))
        del self.results["static"]
        self.assertFalse(eligible(self.results))

    def test_blocking_scan(self):
        for level in ("HIGH", "CRITICAL", "UNKNOWN", "SECRET"):
            self.assertEqual(disposition(level), "block")

    def test_warning(self):
        for level in ("MEDIUM", "moderate", "LOW"):
            self.assertEqual(disposition(level), "warning")

    @patch("checks.shutil.which", return_value=None)
    def test_missing_scanner(self, _):
        with self.assertRaisesRegex(RuntimeError, "Missing required tool"):
            execute("trivy", "--version")
        self.assertFalse(eligible(dict(self.results, containers="failure")))
