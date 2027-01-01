"""Fail-closed release checks using temporary local files and fake Docker responses."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import release
import rollback_assets as assets


class RollbackTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.target = "src-example"
        self.folder = self.directory / "rollback" / self.target
        self.root = self.folder / "monitoring"
        self.root.mkdir(parents=True)
        (self.root / "alerts.yml").write_text("original")
        (self.folder / "runtime.tar").write_bytes(b"fixture")
        self.cfg = {"services": {s: {"image": s} for s in assets.RUNTIME}}
        self.manifest = {"compose": "example", "schema": "0004", "images": {}}
        self.metadata = {"release": self.target, "compose": "example",
                         "files": assets.contents(self.root), "refs": assets.runtime_refs(self.cfg),
                         "archive": assets.checksum(self.folder / "runtime.tar"),
                         "topology": [["compose.yaml", "fixture"]]}
        (self.folder / "metadata.json").write_text(json.dumps(self.metadata))

    def verify_snapshot(self):
        with patch.object(assets, "topology", return_value=[("compose.yaml", "fixture")]):
            assets.validate(self.directory, self.target, self.cfg, self.manifest)

    def test_bad_archive_rejected_before_docker(self):
        (self.folder / "runtime.tar").write_bytes(b"corrupt")
        with self.assertRaisesRegex(RuntimeError, "archive changed"):
            self.verify_snapshot()

    def test_changed_rules_rejected(self):
        (self.root / "alerts.yml").write_text("changed")
        with self.assertRaisesRegex(RuntimeError, "snapshot changed"):
            self.verify_snapshot()

    def test_changed_compose_rejected(self):
        with patch.object(assets, "topology", return_value=[("compose.yaml", "changed")]):
            with self.assertRaisesRegex(RuntimeError, "topology changed"):
                assets.validate(self.directory, self.target, self.cfg, self.manifest)

    def test_retagged_runtime_rejected_without_overwrite(self):
        with patch.object(assets, "run", return_value="unexpected") as docker:
            with self.assertRaisesRegex(RuntimeError, "Changed runtime tag"):
                assets.require_images({"app": "app"}, {"app": "expected"}, "archive")
            self.assertEqual(docker.call_count, 1)

    def test_schema_mismatch_rejected(self):
        with patch.object(release, "verified_manifest", return_value=self.manifest), \
             patch.object(release, "schema", return_value="0003"):
            with self.assertRaisesRegex(RuntimeError, "Incompatible schema"):
                release.check_fallback(self.directory, self.target)

    def test_failed_candidate_never_authorizes_rollback(self):
        row = {"version": self.target, "outcome": "failed", "smoke": "failed"}
        (self.directory / "history.jsonl").write_text(json.dumps(row))
        with self.assertRaisesRegex(RuntimeError, "No successful smoke"):
            release.verified_manifest(self.directory, self.target)

    def exercise_rollout(self, failure, *, preflight=False):
        from contextlib import ExitStack

        state = {"current": "baseline", "verified": "baseline", "previous": "older"}
        cfg = {"services": {"db": {"environment": {"POSTGRES_DB": "forge_test"}}}}
        with ExitStack() as stack:
            stack.enter_context(patch.dict(release.os.environ))
            for name in ("dc", "run", "image_ids", "save"):
                stack.enter_context(patch.object(release, name))
            for name in ("capture", "overlay"):
                stack.enter_context(patch.object(assets, name))
            for name, value in (("version", "candidate"), ("spec", "example"),
                                ("schema", "0004"), ("config", cfg)):
                stack.enter_context(patch.object(release, name, return_value=value))
            precheck = stack.enter_context(patch.object(
                release, "check_fallback", return_value=(self.manifest, self.root)))
            if preflight:
                precheck.side_effect = RuntimeError("preflight")
            roll = stack.enter_context(patch.object(release, "roll_services", side_effect=failure))
            smoke = stack.enter_context(patch.object(release, "smoke"))
            stack.enter_context(patch.object(release, "base_url"))
            stack.enter_context(patch("builtins.print"))
            with self.assertRaises(RuntimeError):
                release.deploy("deploy", state, self.directory)
        records = (self.directory / "history.jsonl").read_text().splitlines()
        self.assertEqual(state["verified"], "baseline")
        return roll.call_count, smoke.call_count, [
            (event["action"], event["outcome"]) for event in map(json.loads, records)]

    def test_preflight_failure_does_not_switch(self):
        self.assertEqual(self.exercise_rollout([], preflight=True),
                         (0, 0, [("deploy", "failed")]))

    def test_startup_failure_restores_baseline_and_still_raises(self):
        self.assertEqual(self.exercise_rollout([RuntimeError("startup"), None]),
                         (2, 1, [("deploy", "failed"), ("auto-rollback", "passed")]))

    def test_recovery_failure_does_not_recurse(self):
        self.assertEqual(self.exercise_rollout([RuntimeError("startup"), RuntimeError("restore")]),
                         (2, 0, [("deploy", "failed"), ("auto-rollback", "failed")]))
