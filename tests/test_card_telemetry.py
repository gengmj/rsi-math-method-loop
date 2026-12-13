"""Unit tests for AlphaEvolve-style card telemetry, utility ranking, and deprecation."""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator
from method_loop import __main__ as cli
from method_loop import cards, registry


class CardTelemetryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "methods").mkdir()
        self.lib = self.root / "methods" / "library.json"
        library = json.loads(registry.METHODS_FILE.read_text(encoding="utf-8"))
        for card in library["methods"]:
            card.pop("telemetry", None)
        self.lib.write_text(json.dumps(library, ensure_ascii=False), encoding="utf-8")
        self.schema = json.loads((registry.REPO_ROOT / "methods" / "schema.json").read_text(encoding="utf-8"))
        self.submissions = self.root / "submissions"

    def _submission(self, name, **meta):
        path = self.submissions / name / "meta.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    def test_utility_and_outcome_state_transitions(self):
        methods = registry.load_methods(self.lib)
        target_id = methods[0]["id"]
        for invalid in ({"passed": "false"}, {"passed": True, "token_delta": float("nan")}):
            with self.assertRaises(ValueError):
                registry.record_card_outcome(target_id, methods_file=self.lib, **invalid)
        self.assertEqual(registry.compute_card_utility(methods[0]), 0.0)

        # Positive outcome keeps card active and raises utility.
        tel = registry.record_card_outcome(target_id, passed=True, token_delta=-12000, methods_file=self.lib)
        self.assertEqual(tel["status"], "active")
        self.assertEqual(tel["hits"], 1)
        self.assertEqual(tel["pass_with_card"], 1)
        data = json.loads(self.lib.read_text(encoding="utf-8"))
        Draft202012Validator(self.schema).validate(data)
        updated = next(m for m in data["methods"] if m["id"] == target_id)
        self.assertGreater(registry.compute_card_utility(updated), 0.0)

        # One sentinel hurt moves card to watch; second moves to deprecated.
        tel_w = registry.record_card_outcome(target_id, passed=False, token_delta=5000, sentinel_hurt=True, methods_file=self.lib)
        self.assertEqual(tel_w["status"], "watch")
        tel_d = registry.record_card_outcome(target_id, passed=False, token_delta=8000, sentinel_hurt=True, methods_file=self.lib)
        self.assertEqual(tel_d["status"], "deprecated")
        self.assertEqual(tel_d["sentinel_hurt"], 2)

    def test_deprecated_excluded_and_utility_breaks_ties(self):
        # Create two synthetic cards with identical keywords to verify utility ranking and deprecation filter.
        synth_lib = self.root / "methods" / "synth_library.json"
        base_card = {
            "track": "official",
            "name": "Synthetic tie card",
            "bottleneck_pattern": "zetaalpha betagamma",
            "core_transformation": "zetaalpha transform",
            "required_hypotheses": ["H"],
            "failure_conditions": ["F"],
            "variant_directions": [],
            "lean_theorems": ["Sub.S0.solution"],
            "lean_counterexamples": [],
            "keywords": ["zetaalpha", "betagamma", "deltagamma", "epsilongamma"],
        }
        payload = {
            "version": "1",
            "methods": [
                dict(base_card, id="M-SYNTH-01"),
                dict(base_card, id="M-SYNTH-02"),
                dict(base_card, id="M-SYNTH-03"),
            ],
        }
        synth_lib.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        # Make M-SYNTH-02 high utility, M-SYNTH-01 deprecated.
        registry.record_card_outcome("M-SYNTH-02", passed=True, token_delta=-40000, methods_file=synth_lib)
        registry.record_card_outcome("M-SYNTH-01", passed=False, token_delta=20000, sentinel_hurt=True, methods_file=synth_lib)
        registry.record_card_outcome("M-SYNTH-01", passed=False, token_delta=20000, sentinel_hurt=True, methods_file=synth_lib)

        hit = registry.retrieve_dual_entry("zetaalpha betagamma deltagamma epsilongamma", methods_file=synth_lib)
        ids = [m["id"] for m in hit["methods"]]
        self.assertNotIn("M-SYNTH-01", ids)
        self.assertEqual(ids[0], "M-SYNTH-02")

        hit_all = registry.retrieve_dual_entry(
            "zetaalpha betagamma deltagamma epsilongamma",
            methods_file=synth_lib,
            include_deprecated=True,
        )
        self.assertIn("M-SYNTH-02", [m["id"] for m in hit_all["methods"]])

        summary = registry.summarize_card_telemetry(synth_lib)
        self.assertEqual(summary["total_cards"], 3)
        self.assertEqual(summary["tracked_cards"], 2)
        self.assertEqual(summary["by_status"]["deprecated"], 1)

    def test_cli_card_telemetry_outputs_json_and_md(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["card-telemetry", "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertGreaterEqual(parsed["total_cards"], 1)

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc2 = cli.main(["card-telemetry", "--format", "md"])
        self.assertEqual(rc2, 0)
        self.assertIn("Utility", buf_md.getvalue())

    def test_sync_card_telemetry_aggregates_and_replaces_only_matched_cards(self):
        active, watch, deprecated, untouched, pending = [m["id"] for m in registry.load_methods(self.lib)[:5]]
        registry.record_card_outcome(active, passed=False, sentinel_hurt=True, methods_file=self.lib)
        old = registry.record_card_outcome(untouched, passed=True, token_delta=-100, methods_file=self.lib)
        self._submission("01", learned_cards=[active, active, "M-UNKNOWN-99", [], None],
                         compile_passed=True, token_delta=-90, target="9999.00001",
                         task_id="private-task-01", errors=["Q:" + "/private/withheld failure text"])
        self._submission("02", learned_cards=[active], compile_passed=False, status="已提交")
        self._submission("03", learned_cards=[active, watch], compile_passed=1, status="失败",
                         token_delta="100", sentinel_hurt=1)
        self._submission("04", learned_cards=[watch], token_delta=True, sentinel_hurt=True)
        for i in range(5):
            self._submission(f"negative-{i}", learned_cards=[deprecated], status="失败", token_delta=50)
        self._submission("pending", learned_cards=[active, pending], status="生成中", sentinel_hurt=True)
        self._submission("not-a-list", learned_cards=pending, compile_passed=True)

        summary = registry.sync_card_telemetry_from_submissions(self.submissions, self.lib)
        rows = {c["id"]: c for c in summary["cards"]}
        fields = ("hits", "pass_with_card", "fail_with_card", "avg_token_delta", "sentinel_hurt", "status")
        for mid, expected in ((active, (3, 2, 1, -30.0, 0, "active")),
                              (watch, (2, 0, 2, 0.0, 1, "watch")),
                              (deprecated, (5, 0, 5, 50.0, 0, "deprecated"))):
            with self.subTest(card=mid):
                self.assertEqual(tuple(rows[mid][k] for k in fields), expected)
        self.assertEqual(summary["tracked_cards"], 4)
        self.assertEqual(rows[pending]["hits"], 0)
        public_text = self.lib.read_text(encoding="utf-8")
        data = json.loads(public_text)
        Draft202012Validator(self.schema).validate(data)
        methods = {m["id"]: m for m in data["methods"]}
        self.assertEqual(methods[untouched]["telemetry"], old)
        self.assertNotIn("telemetry", methods[pending])
        for secret in ("9999.00001", "private-task-01", "withheld failure text"):
            self.assertNotIn(secret, public_text)

    def test_sync_same_snapshot_keeps_counts_utility_and_timestamp(self):
        mid = registry.load_methods(self.lib)[0]["id"]
        self._submission("sample", learned_cards=[mid], compile_passed=True, token_delta=-123)
        with patch.object(cards, "_now", side_effect=["2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"]):
            first = registry.sync_card_telemetry_from_submissions(self.submissions, self.lib)
            first_bytes = self.lib.read_bytes()
            second = registry.sync_card_telemetry_from_submissions(self.submissions, self.lib)
        self.assertEqual(first, second)
        self.assertEqual(first_bytes, self.lib.read_bytes())

    def test_terminal_receipts_rebuild_the_online_ledger(self):
        mid, other = [m["id"] for m in registry.load_methods(self.lib)[:2]]
        for i, (passed, delta, hurt) in enumerate([(True, -30, False), (False, 10, True)]):
            registry.record_card_outcome(mid, passed, delta, hurt, self.lib)
            self._submission(str(i), status="已提交", compile_passed=True, learned_cards=[other],
                             card_telemetry_outcome=dict(cards=[mid, mid], passed=passed,
                                                         token_delta=delta, sentinel_hurt=hurt))
        online = registry.summarize_card_telemetry(self.lib)
        row = next(c for c in online["cards"] if c["id"] == mid)
        self.assertEqual((row["hits"], row["pass_with_card"], row["fail_with_card"]), (2, 1, 1))
        saved = self.lib.read_bytes()
        self.assertEqual(registry.sync_card_telemetry_from_submissions(self.submissions, self.lib), online)
        self.assertEqual(self.lib.read_bytes(), saved)
        # Start from an empty ledger too: a no-op sync would otherwise pass.
        data = json.loads(saved)
        for method in data["methods"]:
            method.pop("telemetry", None)
        self.lib.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(registry.sync_card_telemetry_from_submissions(self.submissions, self.lib), online)

    def test_legacy_rejections_and_unavailable_compiler(self):
        mid, other = [m["id"] for m in registry.load_methods(self.lib)[:2]]
        for i, status in enumerate(("待审核", "已提交")):
            self._submission(str(i), status=status, compile_passed=True, review_passed=False,
                             telemetry_updated=[mid], learned_cards=[other])
        for i, status in enumerate(("未配置官方工程", "编译不可用")):
            self._submission(f"skip-{i}", compile_status=status, learned_cards=[mid])
        summary = registry.sync_card_telemetry_from_submissions(self.submissions, self.lib)
        rows = {c["id"]: c for c in summary["cards"]}
        self.assertEqual((rows[mid]["pass_with_card"], rows[mid]["fail_with_card"]), (0, 2))
        self.assertEqual(rows[other]["hits"], 0)

    def test_cli_card_telemetry_ingests_snapshot(self):
        mid = registry.load_methods(self.lib)[0]["id"]
        self._submission("sample", learned_cards=[mid], status="已提交")
        shutil.copytree(registry.REPO_ROOT / "method_loop", self.root / "method_loop",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(registry.REPO_ROOT / "methods" / "schema.json", self.lib.parent)
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "method_loop", "card-telemetry",
             "--ingest-submissions", str(self.submissions), "--format", "json"],
            cwd=self.root, check=True, capture_output=True, encoding="utf-8",
        )
        summary = json.loads(result.stdout)
        row = next(c for c in summary["cards"] if c["id"] == mid)
        self.assertEqual((row["hits"], row["pass_with_card"], row["status"]), (1, 1, "active"))
        self.assertEqual(summary, registry.summarize_card_telemetry(self.lib))


if __name__ == "__main__":
    unittest.main()
