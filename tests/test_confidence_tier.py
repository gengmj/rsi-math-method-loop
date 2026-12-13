import json
import math
import subprocess
import sys
import unittest

from method_loop import cards
from method_loop.confidence_tier import (
    REPO_ROOT, assess_structural_layer, evaluate_corpus_tiers, expected_calibration_error,
    normalize_semantic_signal, score_confidence_tier, softmax_temperature,
)

CLEAN = "theorem commute (u v : Nat) : u + v = v + u := Nat.add_comm u v"


def signal(eq, drift, unsure, **more):
    return dict(probs=dict(equivalent=eq, drifted=drift, inconclusive=unsure), **more)


class ConfidenceTierTest(unittest.TestCase):
    def test_vetoes(self):
        strong = signal(.999, .001, 0)
        for key in ("compiled", "guard_ok", "axioms_ok", "signature_ok"):
            self.assertEqual(score_confidence_tier(CLEAN, semantic=strong, **{key: False})["tier"], "T0")
        for code in (" /- an empty file -/", "theorem pending : True := by sorry",
                     "axiom ambient : Nat", "unsafe def unchecked := 43",
                     "theorem pending : True := by admit"):
            self.assertEqual(score_confidence_tier(code, semantic=strong)["tier"], "T0")
        skip = {"why": "Requires analytic continuation", "label": "Appendix"}
        for claims, n, mass in [(0, 9, False), (0, 10, True), (5, 15, False), (4, 15, True)]:
            flags = assess_structural_layer(CLEAN if claims else "", formal_json={
                "claims": [{}]*claims, "skipped": [skip]*n})["fatal_flags"]
            self.assertEqual("mass_skipped_formalisation" in flags, mass)
            if n == 9:
                self.assertFalse(flags)
        for bad in ({}, {"claims": [], "skipped": []}, {"claims": [], "skipped": [{}]}):
            self.assertIn("empty_lean_source", assess_structural_layer("", formal_json=bad)["fatal_flags"])

    def test_structural_probes(self):
        probes = {
            "explicit_div_by_zero": "theorem collapsed (q : Nat) : Nat.div q 0 = 0 := by simp",
            "degenerate_nat_sub_literal": "theorem depleted : (13 : Nat) - 19 = 0 := by decide",
            "constant_only_theorem": "theorem indexed : [81, 23][1]? = some 23 := by decide",
            "tautological_hypothesis_discharge":
                "theorem copy (a b : Int) (given : a ≤ b) : a ≤ b := by exact given",
            "unconstrained_prop_parameter": "theorem transfer (S V : Int → Prop) (q : Int)"
                " (rule : S q → V q) (base : S q) : V q := rule base",
            "split_existential_conjunction":
                "theorem separate : (∃ u : Int, u = -3) ∧ (∃ v : Int, v = 9) := by simp",
        }
        for flag, code in probes.items():
            with self.subTest(flag=flag):
                res = score_confidence_tier(code)
                self.assertIn(flag, res["l2_structural"]["red_flags"])
                self.assertEqual(res["tier"], "T1")
                self.assertEqual(score_confidence_tier(code, semantic=signal(.99, .01, 0))["tier"], "T2")
        self.assertEqual(assess_structural_layer(CLEAN + "\n/- /- axiom -/ sorry / 0 -/")["score"], 1.)
        self.assertNotIn("constant_only_theorem", assess_structural_layer(
            CLEAN + "\ntheorem numeric : 8 = 8 := rfl")["red_flags"])
        for code in ("theorem integral : (2 - 8 : Int) = -6 := by decide",
                     "theorem shift (n : Nat) : n + 2 - 3 ≤ n := by omega"):
            self.assertNotIn("degenerate_nat_sub_literal", assess_structural_layer(code)["red_flags"])

    def test_yellow(self):
        rich = "The construction both preserves each fiber and determines the total number of sections."
        for flag, code, nl in [
            ("trivial_body_vs_rich_nl", "theorem neutral (k : Nat) : k + 0 = k := by rfl", rich),
            ("unbounded_nat_div_or_sub", "theorem shrink (s t : Nat) : s - t ≤ s := Nat.sub_le s t", "")
        ]:
            res = score_confidence_tier(code, nl_statement=nl, semantic=signal(.95, .05, 0))
            self.assertIn(flag, res["l2_structural"]["yellow_flags"])
            self.assertEqual(res["tier"], "T2")
        self.assertNotIn("unbounded_nat_div_or_sub", assess_structural_layer(
            "theorem bounded : ∀ u v : Nat, v ≠ 0 → u / v ≤ u := by simp")["yellow_flags"])

    def test_polymorphic_predicate_chain_is_clean(self):
        header = """theorem compose_steps.{u} {Carrier : Type u} (Start Via Ended : Carrier → Prop)
            (hLeft : ∀ z, Start z → Via z) (hRight : ∀ z, Via z → Ended z) """
        for statement in (
            "(item : Carrier) (hStart : Start item) : Ended item := hRight item (hLeft item hStart)",
            ": ∀ z, Start z → Ended z := fun v hv => hRight v (hLeft v hv)",
        ):
            with self.subTest(statement=statement):
                result = score_confidence_tier(header + statement)
                self.assertEqual(result["l2_structural"]["red_flags"], [])
                self.assertEqual(result["tier"], "T2")

    def test_concrete_predicate_bridge_remains_suspicious(self):
        code = """theorem transfer_pair {Tag : Type} (_tag : Tag)
            (Marked Admissible : Nat → Nat → Prop) (left right : Nat)
            (step : ∀ i j, Marked i j → Admissible i j) (entry : Marked left right) :
            Admissible left right := step left right entry"""
        result = score_confidence_tier(code)
        self.assertIn("unconstrained_prop_parameter", result["l2_structural"]["red_flags"])
        self.assertEqual(result["tier"], "T1")

    def test_polymorphic_domain_does_not_excuse_a_direct_bridge(self):
        header = """theorem forward.{u} {Carrier : Sort u} (Start Ended : Carrier → Prop)
            (move : ∀ z, Start z → Ended z) """
        for statement in (
            "(item : Carrier) (initial : Start item) : Ended item := move item initial",
            ": ∀ z, Start z → Ended z := fun v hv => move v hv",
            ": ∀ z, Start z → Ended z := by\n  intro v hv\n  exact move v hv",
        ):
            with self.subTest(statement=statement):
                result = score_confidence_tier(header + statement)
                self.assertIn("unconstrained_prop_parameter", result["l2_structural"]["red_flags"])
                self.assertEqual(result["tier"], "T1")

    def test_calibration(self):
        logits = dict(equivalent=1e300, drifted=1e300, inconclusive=-1e300)
        self.assertEqual(softmax_temperature(logits, 1e-200), signal(.5, .5, 0)["probs"])
        logits = dict(equivalent=math.log(9), drifted=0, inconclusive=0)
        self.assertAlmostEqual(normalize_semantic_signal(dict(logits=logits, temperature=2))["probs"]["equivalent"], .6)
        for t in (0, -2, math.inf, math.nan):
            with self.assertRaises(ValueError):
                softmax_temperature(logits, t)
        self.assertAlmostEqual(expected_calibration_error([0, .4, .8, 1], [False, True, True, True], 2), .2)
        for s in (signal(.6, .5, 0), signal(-.1, 1, .1), signal(math.nan, 0, 1),
                  {"probs": {}}, signal(1, 0, 0, readback_consistent=1)):
            with self.assertRaises(ValueError):
                normalize_semantic_signal(s)
        self.assertEqual(normalize_semantic_signal(None), {"available": False})

    def test_routing_and_boundaries(self):
        for tier, sem, kwargs in [
            ("T1", signal(.15, .85, 0), {}),
            ("T2", None, {"label_authority": "dual_human_adjudicated"}),
            ("T2", signal(.89, .11, 0), {}),
            ("T2", signal(.8, 0, .2), {"t3_equiv_threshold": .8}),
            ("T2", signal(.98, .02, 0, readback_consistent=False), {}),
            ("T3", signal(.90, .10, 0), {}),
            ("T4", signal(.90, .10, 0), {"label_authority": "dual_human_adjudicated"}),
        ]:
            res = score_confidence_tier(CLEAN, semantic=sem, **kwargs)
            self.assertEqual(res["tier"], tier)
            self.assertTrue(0 <= res["confidence_score"] <= 1)

    def test_corpus_and_cli(self):
        r = evaluate_corpus_tiers()
        self.assertEqual(sum(sum(row.values()) for row in r["matrix"].values()), 60)
        self.assertIs(r["stop_loss_passed"], True)
        for k in ("drifted_in_T3", "inconclusive_in_T3", "equivalent_in_T0"):
            self.assertEqual(r[k], 0)
        self.assertEqual(r["equivalent_clean_T2"], 37)
        self.assertGreaterEqual(r["drifted_caught_T0_T1"], 11)
        for fmt in ("json", "md"):
            out = subprocess.check_output([sys.executable, "-S", "-X", "utf8", "-m", "method_loop",
                                           "confidence-eval", "--format", fmt], cwd=REPO_ROOT, encoding="utf8")
            if fmt == "json":
                self.assertEqual(json.loads(out), r)
            else:
                self.assertIn("stop_loss_passed: True", out)
                self.assertIn("| drifted |", out)
            cards._public({"report": out})
