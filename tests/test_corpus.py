"""Semantic corpus gates, including real isolated Lean compilation (no mocks)."""
from copy import deepcopy
import json
import shutil
import subprocess
import sys
import unittest
from uuid import uuid4

from jsonschema import Draft202012Validator, ValidationError
from method_loop import registry
from method_loop.corpus_builder import (ROOT, PAIRS, check_probe, check_public,
                                       summarize_corpus, validate_corpus)
from method_loop.curate_audits import PRIVATE, read, strings
from method_loop.memory_exporter import CATALOG, SKILL


class PairedCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(ROOT/PAIRS)
        cls.schema = read(ROOT/"corpus/schema.json")

    def test_schema_and_source_coverage(self):
        Draft202012Validator.check_schema(self.schema)
        Draft202012Validator(self.schema).validate(self.rows)
        result = validate_corpus(compile_lean=False)
        expected = {t["full_name"] for t in registry.index_lean_theorems() if t["kind"] == "theorem"}
        seeds = [r for r in self.rows if r["source_layer"] == "method_loop_kernel_seed"]
        self.assertEqual(len(self.rows), 60)
        self.assertEqual(result["summary"]["semantic_status"],
                         dict(equivalent=37, drifted=21, inconclusive=2))
        self.assertEqual(len(seeds), 37)
        self.assertEqual({r["lean_module"]["full_name"] for r in seeds}, expected)
        self.assertEqual(result["seed_anchors_checked"], 37)

    def test_harvested_seed_and_multiline_probe_boundaries(self):
        seed_ids = {f"PAIR-ML-{i:03}" for i in range(28, 38)}
        harvested = [r for r in self.rows if (r["lean_module"] or {}).get("module") ==
                     "MethodLoop.HarvestedLemmas"]
        self.assertEqual({r["id"] for r in harvested}, seed_ids)
        probe_categories = dict(zip(
            (f"PROBE-DRIFT-{i:03}" for i in range(15, 22)),
            ("missing_definitions", "quantifier_mismatch", "junk_values", "convention_drift",
             "incomplete_witness", "isolated_arithmetic", "skipped_core_theorems"),
        ))
        probes = [r for r in self.rows if r["id"] in probe_categories]
        self.assertEqual({r["id"] for r in probes}, set(probe_categories))
        for row in [*harvested, *probes]:
            with self.subTest(pair=row["id"]):
                self.assertEqual(sum(r["family_id"] == row["family_id"] for r in self.rows), 1)
                self.assertEqual(row["seen_status"], "seen_debug_or_seed")
                if row["id"] in probe_categories:
                    self.assertEqual(row["drift_categories"], [probe_categories[row["id"]]])
                    self.assertTrue(12 <= len(row["lean_code"].splitlines()) <= 28)
                    self.assertEqual(row["semantic_status"], "drifted")

    def test_real_lean_kernel_and_seven_category_gate(self):
        # Full validation builds MethodLoop, prints every seed's axioms, then
        # starts a fresh lake env lean --stdin process for every compiled probe.
        report = validate_corpus()
        probes = [r for r in self.rows if r["source_layer"] == "deidentified_drift_probe" and r["compiled"]]
        self.assertTrue(report["kernel_checked"])
        self.assertEqual(len(report["probe_checks"]), 23)
        self.assertEqual({p["id"] for p in report["probe_checks"]}, {p["id"] for p in probes})
        self.assertTrue(all(p["returncode"] == 0 and p["axioms_checked"] for p in report["probe_checks"]))
        categories = {r["category"] for r in read(ROOT/"methods/review_fidelity_cards.json")}
        drifted = [r for r in probes if r["semantic_status"] == "drifted"]
        self.assertEqual(categories, {c for r in drifted for c in r["drift_categories"]})
        self.assertEqual(len(categories), 7)

    def test_false_compilation_and_illegal_proofs_are_rejected(self):
        row = deepcopy(next(r for r in self.rows if r["id"] == "PROBE-DRIFT-001"))
        for proof in ("sorry", "admit", "axiom forged : False", "exact False.elim (by assumption)"):
            with self.subTest(proof=proof):
                row["lean_code"] = "namespace CorpusProbe\ntheorem probe : False := by " + proof + "\nend CorpusProbe"
                with self.assertRaises(ValueError):
                    check_probe(row)

    def test_authority_and_quarantine_schema_boundaries(self):
        validator = Draft202012Validator(self.schema)
        seed_id = self.rows[0]["id"]
        changes = [
            (seed_id, "label_authority", "dual_human_adjudicated"),
            (seed_id, "compiled", False),
            (seed_id, "drift_categories", ["junk_values"]),
            ("PROBE-INC-002", "usage_role", "sft_rl_seed_anchor"),
            ("PROBE-DRIFT-007", "drift_categories", []),
            ("PROBE-DRIFT-007", "label_authority", "dual_human_adjudicated"),
            ("PROBE-DRIFT-007", "seen_status", "unseen_holdout"),
        ]
        for pair_id, key, value in changes:
            with self.subTest(pair_id=pair_id, key=key):
                rows = deepcopy(self.rows)
                next(row for row in rows if row["id"] == pair_id)[key] = value
                with self.assertRaises(ValidationError):
                    validator.validate(rows)

    def test_anchor_ids_and_family_leakage_fail_closed(self):
        for key, value in (("lean_code", "theorem forged : True"),
                           ("lean_module", {"module": "MethodLoop.Track1Graph", "full_name": "MethodLoop.Track1Graph.missing"})):
            rows = deepcopy(self.rows)
            rows[0][key] = value
            with self.assertRaisesRegex(ValueError, "anchor"):
                validate_corpus(rows=rows, compile_lean=False)
        rows = deepcopy(self.rows)
        rows[-1]["id"] = rows[-2]["id"]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_corpus(rows=rows, compile_lean=False)
        rows = deepcopy(self.rows)
        holdout = deepcopy(next(row for row in self.rows if row["id"] == "PROBE-INC-002"))
        holdout.update(id="PROBE-INC-999", source_layer="public_calibration",
                       label_authority="machine_candidate_only", seen_status="unseen_holdout", compiled=False)
        rows.append(holdout)
        with self.assertRaisesRegex(ValueError, "Family leakage"):
            validate_corpus(rows=rows, compile_lean=False)

    def test_privacy_regex_and_withheld_windows(self):
        # The same tree-wide PRIVATE regex used by test_repo_integrity applies
        # to all corpus fields, including keys and Lean snippets.
        self.assertFalse(any(PRIVATE.search(s) for s in strings(self.rows)))
        # Inherit workspace ACLs rather than creating an owner-only Windows temp directory.
        source = ROOT/"lean/.lake"/f"corpus-test-{uuid4().hex}"
        source.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, source)
        check_public(self.rows, source)
        rows = deepcopy(self.rows)
        rows[0]["audit_rationale"] = "Q:" + "/private/material"
        with self.assertRaisesRegex(ValueError, "Private material"):
            check_public(rows, source)
        path = source/"runs/synthetic/result.json"
        path.parent.mkdir(parents=True)
        withheld = "SYNTHETIC_WITHHELD_WINDOW_MARKER_1234567890"
        path.write_text(json.dumps({"claims": [{"status": "fail", "quote": withheld}]}), encoding="utf8")
        rows = deepcopy(self.rows)
        rows[-1]["audit_rationale"] = "partial: " + withheld[3:29]
        with self.assertRaisesRegex(ValueError, "overlap"):
            check_public(rows, source)

    def test_cli_summary_and_export_agree(self):
        summary = summarize_corpus(self.rows)
        output = subprocess.check_output([sys.executable, "-X", "utf8", "-m", "method_loop", "corpus-stats"],
                                         cwd=ROOT, encoding="utf8")
        self.assertEqual(json.loads(output), summary)
        md = subprocess.check_output([sys.executable, "-X", "utf8", "-m", "method_loop", "corpus-stats", "--format", "md"],
                                     cwd=ROOT, encoding="utf8")
        self.assertIn("| drifted |", md)
        self.assertEqual(read(ROOT/CATALOG)["paired_corpus"], summary)
        skill = (ROOT/SKILL).read_text("utf8")
        for status, count in summary["semantic_status"].items():
            self.assertIn(f"{status} {count}", skill)


if __name__ == "__main__":
    unittest.main()
