"""Offline negative cases use mocks only. No network call is permitted here."""
import unittest
from unittest.mock import patch

import assessment as a
from observe import check

ENV = {"COMPOSE_PROJECT_NAME": "forge-audit9", "FORGE_DB": "forge_test", "FORGE_PORT": "18089",
       "COMPOSE_FILE": "compose.yaml:infrastructure/test.yaml"}


class Scope(unittest.TestCase):
    def test_only_issued_identifiers(self):
        for bad in ["https://example.invalid", "//example.invalid", "/api/jobs/unissued",
                    "/api/jobs?limit=500", "/api/jobs/../auth"]:
            with self.assertRaises(RuntimeError):
                a.safe_route(bad, set())

    @patch.dict("os.environ", ENV, clear=True)
    def test_wrong_target(self):
        for docker, binding in [("tcp://example.invalid", ""), ("unix:///local", "0.0.0.0:18089"),
                                ("unix:///local", "127.0.0.1:8000")]:
            with patch("subprocess.check_output", side_effect=[docker, binding]), self.assertRaises(RuntimeError):
                a.verify_target()

    @patch.dict("os.environ", {"FORGE_DB": "forge"}, clear=True)
    def test_refuse_persistent_project(self):
        with self.assertRaises(RuntimeError):
            a.verify_target()

    def test_budget(self):
        run = a.Run()
        with patch.object(run.conn, "request") as request:
            run.rows = [None] * a.MAX_CALLS
            with self.assertRaises(RuntimeError):
                run.call("test", "/health")
            run.rows.clear()
            run.end = 0
            with self.assertRaises(RuntimeError):
                run.call("test", "/health")
            request.assert_not_called()

    def test_unexpected_status_and_response(self):
        for status, raw in [(302, b""), (503, b""), (200, b'[{"unexpected":1}]'),
                            (200, b"x" * (a.MAX_BYTES + 1))]:
            run = a.Run()
            with patch.object(run, "conn") as conn, self.assertRaises(RuntimeError):
                response = conn.getresponse.return_value
                response.status = status
                response.read.return_value = raw
                run.call("test", "/api/jobs")
            self.assertEqual(len(run.rows), 1)

    def test_missing_event_is_not_a_pass(self):
        data = {"authentication": 0}
        with patch("builtins.print"), self.assertRaisesRegex(RuntimeError, "discrepancy"):
            check(data, data, [{"scenario": "anonymous", "status": "401"}])

    def test_failures_not_counted_as_blocks(self):
        from report import summarize
        rows = [dict(status=s, ms=1, bytes=10, records=0) for s in (200, 429, 404, 503)]
        self.assertTrue(summarize(rows)[0].startswith("4 | 1 | 1 | 1 | 1 |"))
