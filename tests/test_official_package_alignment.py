"""Whole-paper preflight and modelling-card admission regressions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from jsonschema import validate

from method_loop import cards, lean_diag


NAT_CORE = (
    "def claim_1 : Prop := ∀ n : Nat, n + 0 = n\n"
    "theorem prove_claim_1 : claim_1 := Nat.add_zero\n"
)
MATHLIB_PREAMBLE = "import Mathlib.Data.Nat.Basic\n"
OPEN_REASON = "尚未找到归纳步骤所需的界，已检查零和一个元素的情形。"
SKIPPED = {"label": "Theorem 2", "why": "The limiting construction in Definition 4 has not been modelled."}


def claim(k):
    return dict(name=f"claim_{k}", label=f"Theorem {k}", original="For every n, n + 0 = n.",
                plain="Adding zero to a natural number leaves it unchanged.")


class OfficialGuardTest(unittest.TestCase):
    def test_strip_comments_does_not_join_tokens_or_leave_nested_text(self):
        source = 'def/- outside /- inside -/ -- still block\n-/x := "-- text" -- line\n'
        stripped = lean_diag.strip_comments(source)
        self.assertEqual([s.strip() for s in stripped.splitlines()], ["def", 'x := "-- text"'])
        self.assertEqual(stripped.index("x :="), source.index("x :="))
        self.assertEqual(lean_diag.strip_comments("def/- gap -/x").split(), ["def", "x"])

    def test_official_guard_checks_raw_source_with_precise_coordinates(self):
        source = (
            "\r\nimport MethodLoop\r\nimport Mathlib2.Algebra\r\n"
            '-- "text" sorry\r\nnamespace X\r\nnative_decide\r\nbv_decide\r\n'
            "#eval x\r\n@[inline] def a := 0\r\nset_option pp.universes true in\r\n"
            "\u202e\r\nimport Mathlib\r\n"
        )
        rows = lean_diag.official_guard_detailed(source, allowed_audit=("MethodLoop", "Mathlib2.Algebra"))
        expected = [
            ("import", 2, 8), ("import", 3, 8), ('"', 4, 4), ('"', 4, 9),
            ("sorry", 4, 11), ("namespace", 5, 1), ("native", 6, 1),
            ("bv_decide", 7, 1), ("#eval", 8, 1), ("attribute", 9, 1),
            ("set_option", 10, 1), ("control", 11, 1), ("import", 12, 1),
        ]
        self.assertEqual([(r["rule"], r["line"], r["col"]) for r in rows], expected)
        self.assertEqual(rows[2]["snippet"], '-- "text" sorry')
        self.assertTrue(all(r["message"] for r in rows))

    def test_import_attribute_option_and_byte_limit_policy(self):
        valid = (
            "import Mathlib\nimport Audit.A1\n\n"
            "set_option maxRecDepth 1000 in\n@[local simp] theorem a : True := True.intro\n"
            "set_option synthInstance.maxHeartbeats 500 in\n@[simp] theorem b : True := True.intro\n"
        )
        self.assertEqual(lean_diag.official_guard_detailed(valid, allowed_audit=("Audit.A1",)), [])
        self.assertTrue(lean_diag.official_guard_detailed(valid))
        self.assertTrue(lean_diag.official_guard_detailed(NAT_CORE))
        self.assertEqual(lean_diag.official_guard_detailed(NAT_CORE, require_mathlib_import=False), [])
        self.assertEqual(lean_diag.official_guard_detailed("import Mathlib\n--" + "中" * 700_000)[0]["rule"], "size")


class PackageTest(unittest.TestCase):
    def test_claim_and_open_rules(self):
        source = MATHLIB_PREAMBLE + NAT_CORE + "def claim_2 : Prop := True\ndef claim_3 : Prop := True\n"
        source += "theorem prove_claim_3 : claim_3 := True.intro\n"
        source += "/- theorem prove_claim_2 : claim_2 := True.intro -/\n"
        meta = dict(claims=[claim(1), dict(claim(2), open=OPEN_REASON), claim(3)])
        self.assertEqual(lean_diag.attached_proofs(source), [("prove", "claim_1"), ("prove", "claim_3")])
        self.assertEqual(lean_diag.package_problems(meta, source), [])
        result = lean_diag.check_package(meta, source, no_compile=True)
        self.assertTrue(result["ok"])
        self.assertIsNone(result["compile_ok"])
        self.assertEqual((result["open_count"], result["max_open_allowed"]), (1, 1))

        meta["claims"][1]["open"] = "证  不 出"
        self.assertTrue(any("at least 15" in p for p in lean_diag.package_problems(meta, source)))
        del meta["claims"][1]["open"]
        self.assertTrue(any("at least 15" in p for p in lean_diag.package_problems(meta, source)))
        meta["claims"][1]["open"] = OPEN_REASON
        source = source.replace("theorem prove_claim_3", "-- theorem prove_claim_3")
        meta["claims"][2]["open"] = OPEN_REASON
        self.assertTrue(any("exceed" in p for p in lean_diag.package_problems(meta, source)))

    def test_reject_duplicate_proofs_names_and_unlisted_definitions(self):
        meta = dict(claims=[claim(1), claim(1)])
        source = NAT_CORE + (
            "theorem refute_claim_1 : ¬ claim_1 := by intro h; exact False.elim (by contradiction)\n"
            "def claim_2 : Prop := True\n"
            "theorem prove_claim_2 : claim_2 := True.intro\n"
        )
        problems = lean_diag.package_problems(meta, source)
        for text in ("Duplicate claim name", "more than one", "undeclared claim_2", "not listed in claims"):
            self.assertTrue(any(text in p for p in problems), problems)
        self.assertTrue(lean_diag.package_problems(dict(claims=[dict(claim(1), plain=" ")]), NAT_CORE))
        self.assertTrue(lean_diag.package_problems(dict(claims=[claim(1)]), NAT_CORE.replace(": Prop", "")))

    def test_all_skipped_needs_numbered_specific_reasons_and_no_file(self):
        meta = dict(claims=[], skipped=[SKIPPED])
        result = lean_diag.check_package(meta)
        self.assertTrue(result["ok"])
        self.assertIsNone(result["compile_ok"])
        self.assertEqual(result["skipped_count"], 1)
        self.assertTrue(lean_diag.package_problems(dict(claims=[]), ""))
        self.assertTrue(lean_diag.package_problems(dict(claims=[], skipped=[{"why": "specific"}]), ""))
        for why in ("其余结果", "超出范围", "只验算了有限范围", "时间不够",
                    "Out of scope.", "Time", "Other results", "超出范围，时间不够。"):
            with self.subTest(why=why):
                problems = lean_diag.package_problems(dict(meta, skipped=[dict(SKIPPED, why=why)]), "")
                self.assertTrue(any("specific reason" in p for p in problems))

    def test_lean_core_kernel_and_axiom_reports_for_proof_and_refutation(self):
        meta = dict(claims=[claim(1), claim(2)])
        src = NAT_CORE + "def claim_2 : Prop := False\ntheorem refute_claim_2 : ¬ claim_2 := id\n"
        result = lean_diag.check_package(meta, src, require_mathlib_import=False)
        self.assertTrue(result["compile_ok"], result)
        self.assertTrue(result["ok"])
        self.assertEqual(result["axioms"], {
            "AuditPkg.claim_1": [], "AuditPkg.prove_claim_1": [],
            "AuditPkg.claim_2": [], "AuditPkg.refute_claim_2": [],
        })
        wrong = lean_diag.check_package(
            meta, src.replace("¬ claim_2 := id", "True := True.intro"), require_mathlib_import=False)
        self.assertTrue(wrong["gate_ok"])
        self.assertFalse(wrong["compile_ok"])
        self.assertEqual(wrong["error_class"], "type_mismatch")

    def test_axiom_scan_requires_each_report_and_rejects_nonstandard_axioms(self):
        result = lean_diag.check_package(
            dict(claims=[claim(1)]),
            "def claim_1 : Prop := False\ntheorem prove_claim_1 : claim_1 := sorryAx _ false\n",
            require_mathlib_import=False,
        )
        self.assertTrue(result["gate_ok"])
        self.assertEqual(result["error_class"], "axiom_violation")
        self.assertEqual(result["axioms"]["AuditPkg.prove_claim_1"], ["sorryAx"])

        report = ("'AuditPkg.claim_1' depends on axioms: [propext,\n Classical.choice, Quot.sound]\n"
                  "'AuditPkg.prove_claim_1' depends on axioms: [extra]\n")
        for output in (report, report.split("'AuditPkg.prove_claim_1'")[0]):
            with self.subTest(output=output):
                with patch.object(lean_diag.subprocess, "run", side_effect=[
                    Mock(returncode=0, stdout="Lean (version 4.36.0, Release)"),
                    Mock(returncode=0, stdout=output, stderr=""),
                ]):
                    result = lean_diag.check_package(dict(claims=[claim(1)]), NAT_CORE,
                                                     require_mathlib_import=False)
                self.assertEqual(result["error_class"], "axiom_violation")
                self.assertEqual(set(result["axioms"]["AuditPkg.claim_1"]), lean_diag.AXIOMS)

    def test_extra_instance_hypothesis_is_not_silently_filled(self):
        src = ("def claim_1 : Prop := True\n"
               "theorem prove_claim_1 [Inhabited Bool] : claim_1 := True.intro\n")
        result = lean_diag.check_package(dict(claims=[claim(1)]), src, require_mathlib_import=False)
        self.assertTrue(result["gate_ok"])
        self.assertEqual(result["error_class"], "type_mismatch")

    def test_package_check_cli_result_and_exit_codes(self):
        command = [sys.executable, "-X", "utf8", "-m", "method_loop", "package-check"]
        with tempfile.TemporaryDirectory() as tmp:
            meta, lean = Path(tmp, "formal.json"), Path(tmp, "claims.lean")
            meta.write_text(json.dumps(dict(claims=[claim(1)])), encoding="utf-8")
            base = ["--meta", str(meta), "--lean", str(lean)]
            for code, extra, src, kind in (
                (0, ["--no-compile"], MATHLIB_PREAMBLE + NAT_CORE, "ok"),
                (1, ["--no-compile"], NAT_CORE, "guard_violation"),
                (2, ["--lean-dir", str(Path(tmp, "missing"))], MATHLIB_PREAMBLE + NAT_CORE, "compile_unavailable"),
            ):
                with self.subTest(code=code):
                    lean.write_text(src, encoding="utf-8")
                    proc = subprocess.run(command + base + extra, cwd=lean_diag.REPO_ROOT, capture_output=True)
                    self.assertEqual(proc.returncode, code, proc.stderr.decode("utf-8"))
                    self.assertEqual(json.loads(proc.stdout)["error_class"], kind)
            missing = subprocess.run(command, cwd=lean_diag.REPO_ROOT, capture_output=True)
            self.assertEqual(missing.returncode, 2)
            self.assertEqual(json.loads(missing.stdout)["error"], "parameter_or_environment")


class CardAdmissionTest(unittest.TestCase):
    def test_backfill_rejects_explicit_negative_status_in_both_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            statuses = [{"review_passed": False}, {"review_status": "二审退回"},
                        {"review_status": "二审退回", "review_passed": True}, {}, {"review_passed": True}]
            src = MATHLIB_PREAMBLE + NAT_CORE
            formal = dict(claims=[claim(1)])
            metadata = json.dumps(formal, ensure_ascii=False, indent=2)
            for i, status in enumerate(statuses):
                folder = root / str(i)
                folder.mkdir()
                metadata_row = dict(action="formalise", target=f"9999.000{i}", guard_passed=True,
                                    compile_passed=True, **status)
                for name, contents in {
                    "meta.json": json.dumps(metadata_row), "formal.json": metadata, "formal.lean": src,
                    "solution.lean": src, "submission.md": f"```json\n{metadata}\n```\n\n```lean\n{src}```\n",
                }.items():
                    (folder / name).write_text(contents, encoding="utf-8")
            skipped = root / "all_skipped"
            skipped.mkdir()
            (skipped / "meta.json").write_text(json.dumps(dict(action="formalise", target="9999.0005",
                guard_passed=True, compile_passed=True, review_passed=True)), encoding="utf-8")
            (skipped / "formal.json").write_text(json.dumps(dict(claims=[], skipped=[SKIPPED])), encoding="utf-8")
            for strict, expected in ((False, ["FM-9999.0003", "FM-9999.0004"]), (True, ["FM-9999.0004"])):
                with self.subTest(strict=strict):
                    on_verified = Mock()
                    with patch.object(cards, "upsert_formalisation_card", side_effect=lambda card: card["id"]):
                        changed = cards.backfill_from_submissions(root, on_verified=on_verified,
                                                                 require_review_passed=strict)
                    self.assertEqual(changed, expected)
                    self.assertCountEqual([c.args[1] for c in on_verified.call_args_list], expected)
        self.assertIsNone(cards.extract_formalisation_card("9999.0005", "", {"claims": []}))
        self.assertIsNone(cards.upsert_formalisation_card(None))

    def test_committed_formalisation_card_count_matches_debug_stats(self):
        root = lean_diag.REPO_ROOT
        # Read the snapshot first so concurrent appends can only increase the bank count.
        stats = json.loads((root / "audits/debug_layer_stats.json").read_bytes())
        bank = json.loads((root / "methods/formalisation_patterns.json").read_bytes())
        schema = json.loads((root / "methods/formalisation_patterns_schema.json").read_bytes())
        validate(bank, schema)
        self.assertTrue(bank)
        for card in bank:
            self.assertTrue(card["modeling_patterns"], card["id"])
        rejected = {
            "FM-1006.0590", "FM-1008.1946", "FM-1010.3231",
            "FM-1012.0433", "FM-1107.0495", "FM-1108.1445",
            "FM-1211.5531", "FM-1410.2164", "FM-1512.02475",
        }
        self.assertEqual({card["id"] for card in bank} & rejected, set())
        self.assertGreaterEqual(stats["formalisation_cards"], 1)
        self.assertGreaterEqual(len(bank), stats["formalisation_cards"])
