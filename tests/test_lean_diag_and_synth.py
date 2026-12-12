import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from method_loop import fail_synth, lean_diag
from method_loop.curate_audits import PRIVATE, strings

ROOT = lean_diag.REPO_ROOT


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        # A normal mkdir inherits workspace permissions on Windows.
        folder = ROOT / "lean/.lake"
        folder.mkdir(exist_ok=True)
        self.scratch = folder / f"diag-test-{os.getpid()}-{self._testMethodName}"
        self.scratch.mkdir()
        self.addCleanup(self.scratch.rmdir)

    def file(self, name, content):
        path = self.scratch / name
        path.write_text(content, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def run_cli(self, *args):
        proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "method_loop", *map(str, args)],
                              cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30)
        return proc.returncode, json.loads(proc.stdout)


class DiagnosticsTests(WorkspaceTest):
    def test_guard_coordinates_and_nested_comments(self):
        src = "/- sorry\n  /- #check -/ axiom\n-/  unsafe -- native_decide\n  sorry /- admit -/ #eval"
        mask = lean_diag.mask_comments(src)
        self.assertEqual(len(mask), len(src))
        self.assertEqual([i for i, c in enumerate(mask) if c == "\n"],
                         [i for i, c in enumerate(src) if c == "\n"])
        rows = lean_diag.guard_detailed(src)
        self.assertEqual([(r["line"], r["col"], r["rule"]) for r in rows],
                         [(3, 5, "unsafe"), (4, 3, "sorry"), (4, 21, "#eval")])
        self.assertEqual(rows[0]["snippet"], "-/  unsafe -- native_decide")
        rules = "sorry admit axiom unsafe implemented_by extern native_decide #eval #check #print set_option"
        self.assertEqual([r["rule"] for r in lean_diag.guard_detailed(rules)], rules.split())
        self.assertEqual(lean_diag.guard_detailed("unsorry safe native_decide'"), [])
        self.assertEqual(lean_diag.guard_detailed('def a := "-- /-" \n sorry')[0]["line"], 2)
        self.assertEqual(lean_diag.guard_detailed('def a := r#" \\" /- "# \n sorry')[0]["line"], 2)
        self.assertEqual(len(lean_diag.guard_detailed(" " * 90 + "sorry")[0]["snippet"]), 80)

    def test_signature_locks_target_polarity_and_grouping(self):
        positive = "∀ n : Nat, 0 ≤ n"
        for name in ("solution", "counterexample"):
            candidate = f"theorem {name} : ¬ (({positive})) := by trivial"
            result = lean_diag.check_source(candidate, positive, no_compile=True)
            self.assertEqual(result["error_class"], "polarity_flip")
            self.assertEqual(result["next_action"], "fallback_gate1_or_refute")
        src = f"theorem solution : {positive} := by trivial"
        self.assertEqual(lean_diag.check_source(src, f"¬ ({positive})", "negative",
                                                no_compile=True)["error_class"], "polarity_flip")
        refutation = "theorem solution : Not (False) := fun h => h"
        self.assertEqual(lean_diag.signature_diagnostics(refutation, "False", "negative"), [])
        self.assertEqual(lean_diag.signature_diagnostics(refutation, "¬ False", "negative"), [])
        self.assertEqual(lean_diag.signature_diagnostics(src, "∀ n : Nat, 0   ≤ n"), [])
        let_type = "(let x := 3; x = 3)"
        self.assertEqual(lean_diag.signature_diagnostics(f"theorem solution : {let_type} := rfl", let_type), [])
        for candidate, target in (
            ("theorem solution : (P → Q) → R := p", "P → Q → R"),
            ("theorem solution : Tru e := p", "True"),
            ('def text := "theorem solution : True := True.intro"', "True"),
            ("theorem counterexample : ¬ False := by trivial", positive),
        ):
            with self.subTest(candidate=candidate):
                result = lean_diag.check_source(candidate, target, no_compile=True)
                self.assertEqual(result["error_class"], "signature_mismatch")
                self.assertEqual(result["next_action"], "fix_signature")
                self.assertIsNone(result["compile_ok"])
        with patch("method_loop.lean_diag.subprocess.run") as run:
            self.assertEqual(lean_diag.check_source("sorry", positive)["error_class"], "guard_violation")
            run.assert_not_called()

    def test_classify_all_classes_and_parse_positions_types_goals(self):
        expected = {
            "": "ok", "Forbidden Lean token: sorry": "guard_violation",
            "Declared theorem has opposite target polarity": "polarity_flip",
            "Missing locked theorem solution signature": "signature_mismatch",
            "unexpected end of input": "syntax_or_parse", "Unknown constant x": "api_or_identifier",
            "Type mismatch": "type_mismatch", "unsolved goals": "tactic_stall",
            "maximum number of heartbeats": "timeout_or_heartbeats",
            "Disallowed axioms: untrusted": "axiom_violation", "unknown module prefix": "compile_unavailable",
        }
        for message, kind in expected.items():
            self.assertEqual(lean_diag.classify(message), kind)
        output = (
            "Check.lean:4:3: error(lean.typeMismatch): Type mismatch\n  true\nhas type\n  Bool\n"
            "of sort Type but is expected to have type\n  n = n\nof sort Prop\n"
            "Check.lean:6:0: warning: not an error\n"
            "Check.lean:7:0: error: unsolved goals\n" +
            "\n\n".join(f"case goal{i}\n⊢ P{i}" for i in range(8)) +
            "\n'solution' does not depend on any axioms\n"
        )
        rows, goals = lean_diag.parse_diagnostics(output, line_offset=2)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["line"], rows[0]["col"], rows[0]["expected"], rows[0]["got"]),
                         (2, 4, "n = n", "Bool"))
        self.assertEqual(goals, [f"case goal{i}\n⊢ P{i}" for i in range(5)])

    def test_fingerprint_stalls_on_two_consecutive_or_three_total(self):
        state = self.file("state.json", '{"history":[]}')
        def check(src):
            return lean_diag.check_source(src, no_compile=True, state_file=state)
        first, repeat = check("sorry"), check("\n  sorry")
        self.assertRegex(first["fingerprint"], r"^[0-9a-f]{12}$")
        self.assertEqual(first["fingerprint"], repeat["fingerprint"])
        self.assertFalse(first["stalled"])
        self.assertEqual((repeat["consecutive_repeats"], repeat["total_repeats"], repeat["stalled"]),
                         (2, 2, True))
        state.write_text('{"history":[]}', encoding="utf-8")
        results = [check(src) for src in ("sorry", "admit", "sorry", "admit", "sorry")]
        self.assertFalse(any(r["stalled"] for r in results[:-1]))
        end = results[-1]
        self.assertEqual((end["consecutive_repeats"], end["total_repeats"], end["stalled"]), (1, 3, True))
        self.assertEqual(len(json.loads(state.read_text())["history"]), 5)

    def test_axiom_audit_fails_closed_for_disallowed_or_missing_reports(self):
        source = "theorem solution : True := True.intro"
        for output, deps in (("'solution' depends on axioms: [propext, sorryAx]\n", ["propext", "sorryAx"]),
                             ("", [])):
            with patch("method_loop.lean_diag.subprocess.run",
                       return_value=subprocess.CompletedProcess([], 0, stdout=output, stderr="")) as run:
                result = lean_diag.check_source(source, "True")
                self.assertEqual(run.call_args.args[0][:3], ["lake", "env", "lean"])
                self.assertEqual(result["error_class"], "axiom_violation")
                self.assertEqual(result["next_action"], "remove_disallowed_axiom")
                self.assertEqual(result["axioms"], deps)

    def test_cli_diag_json_and_exit_codes(self):
        path = self.file("candidate.lean", "theorem solution : True := True.intro\n")
        code, result = self.run_cli("diag", path, "--expected-type", "True", "--no-compile")
        self.assertEqual((code, result["gate_ok"], result["compile_ok"]), (0, True, None))
        code, result = self.run_cli("diag", path, "--expected-type", "True", "--polarity", "negative")
        self.assertEqual((code, result["error_class"]), (1, "polarity_flip"))
        code, result = self.run_cli("diag", path, "--lean-dir", self.scratch / "missing")
        self.assertEqual((code, result["error_class"]), (2, "compile_unavailable"))
        code, result = self.run_cli("diag", self.scratch / "missing.lean")
        self.assertEqual((code, result["error"]), (2, "parameter_or_environment"))
        code, result = self.run_cli("diag", path, "--polarity", "invalid")
        self.assertEqual((code, result["error"]), (2, "parameter_or_environment"))


class SynthesisTests(WorkspaceTest):
    def test_cli_synth_sorts_counts_and_marks_all_drafts_for_signoff(self):
        stats = self.file("counts.json", json.dumps(dict(
            review_categories=dict(convention_drift=9, junk_values=4, missing_definitions=4),
            kernel_error_classes=dict(type_mismatch=4, tactic_stall=11),
            ignored_text="Q:" + "/private/sentinel",
        )))
        files = ("drifted_probe_drafts.json", "hard_regression_drafts.json", "synth_manifest.json")
        for name in files:
            self.addCleanup((self.scratch / name).unlink, missing_ok=True)
        code, manifest = self.run_cli("fail-synth", "--stats", stats, "--out-dir", self.scratch)
        self.assertEqual(code, 0, manifest)
        drift, hard, disk_manifest = [json.loads((self.scratch / f).read_text(encoding="utf-8")) for f in files]
        self.assertEqual(manifest, disk_manifest)
        self.assertEqual((manifest["scan_passed"], manifest["hits"]), (True, 0))
        for obj in (drift, hard, manifest, *drift["probes"], *hard["tasks"]):
            self.assertTrue(obj["requires_human_signoff"])
            self.assertFalse(any(PRIVATE.search(s) for s in strings(obj)))
        self.assertEqual(len(drift["probes"]), 7)
        self.assertEqual(len(hard["tasks"]), 6)
        self.assertEqual([p["drift_categories"][0] for p in drift["probes"][:3]],
                         ["convention_drift", "junk_values", "missing_definitions"])
        self.assertEqual([t["error_class"] for t in hard["tasks"][:2]], ["tactic_stall", "type_mismatch"])
        self.assertTrue(all(not p["compiled"] for p in drift["probes"]))

    def test_privacy_hit_prevents_all_writes(self):
        cls = "tactic_stall"
        template = dict(fail_synth.HARD_REGRESSION_TEMPLATES[cls], id="Q:" + "/private/sentinel")
        with patch.dict(fail_synth.HARD_REGRESSION_TEMPLATES, {cls: template}):
            with self.assertRaisesRegex(ValueError, "privacy scan failed"):
                fail_synth.synthesize_drafts({}, {}, out_dir=self.scratch)
        self.assertEqual(list(self.scratch.iterdir()), [])


class KernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        version = subprocess.check_output(["lake", "env", "lean", "--version"],
                                          cwd=ROOT / "lean", encoding="utf-8", timeout=30)
        if not version.startswith("Lean (version 4.36.0,"):
            raise AssertionError("Acceptance requires Lean v4.36.0")

    def test_all_signed_off_regressions_replay_in_the_real_kernel(self):
        path = ROOT / "benchmarks/signed_fail_regression_tasks.json"
        suite = json.loads(path.read_text(encoding="utf-8"))
        self.assertIs(suite["signed_off"], True)
        self.assertEqual((suite["signed_off_at"], suite["pool"]), ("2026-12-12", "offline_replay_regression"))
        expected = dict(reg_tactic_linear="tactic_stall", reg_api_mul_comm="api_or_identifier",
                        reg_type_nat_bool="type_mismatch", reg_syntax_incomplete="syntax_or_parse",
                        reg_guard_sorry="guard_violation", reg_polarity_flip="polarity_flip")
        self.assertEqual({t["id"]: t["error_class"] for t in suite["tasks"]}, expected)
        self.assertEqual(len(suite["tasks"]), len(expected))
        for task in suite["tasks"]:
            with self.subTest(task=task["id"]):
                self.assertIs(task["requires_human_signoff"], False)
                for key in ("initial_source", "solution_source"):
                    self.assertNotIn("import Mathlib", task[key])
                bad = lean_diag.check_source(task["initial_source"], task["target_type"])
                self.assertEqual(bad["error_class"], task["error_class"], bad)
                self.assertIs(bad["compile_ok"], False if bad["gate_ok"] else None)
                fixed = lean_diag.check_source(task["solution_source"], task["target_type"])
                self.assertIs(fixed["compile_ok"], True, fixed)
                self.assertEqual(fixed["error_class"], "ok")
                self.assertLessEqual(set(fixed["axioms"]), lean_diag.AXIOMS)
                if task["id"] == "reg_api_mul_comm":
                    # Lean reports a zero-based Unicode column, not a byte offset.
                    self.assertEqual(bad["diagnostics"][0]["col"], task["initial_source"].index("Nat.unknown") + 1)

    def test_real_axiom_report_and_template_replays(self):
        allowed = lean_diag.check_source("theorem solution : (True = True) := propext Iff.rfl")
        self.assertTrue(allowed["compile_ok"], allowed)
        self.assertEqual(allowed["axioms"], ["propext"])
        for key, probe in fail_synth.DRIFT_PROBE_TEMPLATES.items():
            with self.subTest(probe=key):
                result = lean_diag.check_source(probe["lean_code"])
                self.assertTrue(result["compile_ok"], result)
        for key, task in fail_synth.HARD_REGRESSION_TEMPLATES.items():
            with self.subTest(task=key):
                initial = lean_diag.check_source(task["initial_source"], task["target_type"])
                self.assertEqual(initial["error_class"], key, initial)
                fixed = lean_diag.check_source(task["solution_source"], task["target_type"])
                self.assertTrue(fixed["compile_ok"], fixed)

    def test_hard_regressions_replay_failures_and_audit_solutions(self):
        path = ROOT / "benchmarks/hard_regression_tasks.json"
        suite = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(suite["schema_version"], 1)
        self.assertIs(suite["signed_off"], True)
        self.assertEqual((suite["signed_off_at"], suite["pool"]), ("2026-12-12", "offline_replay_hard_regression"))
        self.assertFalse(any(PRIVATE.search(s) for s in strings(suite)))
        expected = dict(reg_hard_foldr_hom="tactic_stall", reg_hard_filter_nodup="api_or_identifier",
                        reg_hard_ternary_int_cast="type_mismatch", reg_hard_cover_syntax="syntax_or_parse",
                        reg_hard_helper_sorry="guard_violation", reg_hard_sum_polarity="polarity_flip")
        tasks = suite["tasks"]
        self.assertEqual(len(tasks), len(expected))
        self.assertEqual({t["id"]: t["error_class"] for t in tasks}, expected)
        self.assertEqual(len({t["family_id"] for t in tasks}), len(tasks))
        for task in tasks:
            with self.subTest(task=task["id"]):
                self.assertIs(task["requires_human_signoff"], False)
                for key in ("initial_source", "solution_source"):
                    self.assertTrue(15 <= len(task[key].splitlines()) <= 35, key)
                    self.assertNotRegex(task[key], r"(?m)^\s*import\s")
                bad = lean_diag.check_source(task["initial_source"], task["target_type"])
                self.assertEqual(bad["error_class"], expected[task["id"]], bad)
                # Guard and polarity failures stop before Lean; the other four
                # must fail at the real compiler, not at the signature gate.
                preflight = bad["error_class"] in {"guard_violation", "polarity_flip"}
                self.assertIs(bad["gate_ok"], not preflight)
                self.assertIs(bad["compile_ok"], None if preflight else False)
                fixed = lean_diag.check_source(task["solution_source"], task["target_type"])
                self.assertIs(fixed["gate_ok"], True)
                self.assertIs(fixed["compile_ok"], True, fixed)
                self.assertEqual(fixed["error_class"], "ok")
                self.assertLessEqual(set(fixed["axioms"]), lean_diag.AXIOMS)
