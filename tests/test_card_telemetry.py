"""Unit tests for AlphaEvolve-style card telemetry, utility ranking, and deprecation."""
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from jsonschema import Draft202012Validator
from method_loop import __main__ as cli
from method_loop import registry


class CardTelemetryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "methods").mkdir()
        self.lib = self.root / "methods" / "library.json"
        shutil.copy(registry.METHODS_FILE, self.lib)
        self.schema = json.loads((registry.REPO_ROOT / "methods" / "schema.json").read_text(encoding="utf-8"))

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


if __name__ == "__main__":
    unittest.main()
