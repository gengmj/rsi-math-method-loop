"""Public certified snippets and frontier method cards remain self-contained."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import unittest

from jsonschema import Draft202012Validator, ValidationError

from method_loop.lean_diag import official_guard_detailed


ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    "id", "name", "domain", "statement_nl", "method_hint", "keywords_en",
    "code", "standalone_certified", "standalone_axioms", "certified_lean_version",
}
NAMES = set("""
gd_smooth_descent_step pl_geometric_convergence_bound
bellman_contraction_fixed_point_error minimax_weak_duality_finset
vickrey_second_price_truthful hedge_potential_log_sum_exp_step
amortized_potential_telescoping_bound fooling_set_rectangle_cover_lower_bound
yao_minimax_expected_cost_le frobenius_neumann_power_remainder_le
gram_frobenius_perturbation_card_le hermitian_trace_zero_frobenius_eigenvalue_bound
bernoulli_subset_card_exponential_tail sparse_unique_of_restricted_measurement_injective
finite_kl_divergence_nonneg choose_le_exp_mul_div_pow exp_sq_div_sub_one_le_two_div
convex_simplex_sum_le log_convex_simplex_prod_le stirlingSecond_poly_step
gaussian_tail_le_exp integral_exp_affine_gaussian gaussian_ratio_moment
exp_sub_one_le_two_mul weighted_mixture_power_le eigenvalue_lt_of_quadratic_bound
mulChar_norm_at_nonzero mulChar_sum_affine_zero fraction_card_le_sum_totient
finite_cover_card_bound
p1_integrable_inner p1_gradient_gap p1_weighted_variance p1_weighted_mean_sq_le p1_power_difference p1_bias_sum_bounds p1_contraction_closed_beta
""".split())
DOMAIN_CARDS = {
    "M-HW-01": ("compute_hw", {
        "fixed_point_mac_quantization_error_bound",
        "mul_rel_error_chain_bound",
        "roofline_attainable_performance_bound",
        "amdahl_speedup_bottleneck_bound",
    }),
    "M-COMM-01": ("comm_hw", {
        "hamming_unique_decoding_of_min_dist",
        "matched_filter_beamforming_snr_opt",
        "awgn_parallel_capacity_jensen_bound",
        "singleton_bound_finite_alphabet_code",
    }),
    "M-DSP-01": ("signal_proc", {
        "dft_roots_of_unity_orthogonality",
        "dft_parseval_energy_conservation",
        "fir_filter_bibo_l1_stability_bound",
        "welch_mutual_coherence_lower_bound",
    }),
    "M-DATA-01": ("data_proc", {
        "markov_kernel_tv_data_processing_inequality",
        "markov_kernel_kl_data_processing_inequality",
        "dp_post_processing_and_composition_bound",
        "count_min_sketch_overestimate_and_mass_conservation",
    }),
    "M-SUBSP-01": ("hw_la_subspace", {
        "compact_wy_orthogonality_of_lyapunov_identity",
        "compact_wy_orthogonality_defect_exact_formula",
        "mvdr_beamformer_minimum_variance_optimality",
        "tikhonov_regularized_condition_contraction",
    }),
    "M-MIXPREC-01": ("mixed_prec_hw", {
        "mixed_precision_energy_pareto_ratio_bound",
        "fixed_point_q_format_dynamic_range_and_step_bound",
        "gram_matrix_fixed_point_perturbation_frobenius_bound",
        "double_buffer_streaming_pipeline_throughput_bound",
    }),
    "M-HWCTRL-01": ("verified_hw_ctrl", {
        "subspace_overlap_eta_range_and_orth_leakage",
        "gated_hybrid_path_worst_case_error_bound",
        "epoch_tagged_echo_isolation_safety_invariant",
        "nyquist_doppler_phase_wrap_aliasing_criterion",
    }),
    "M-AUDIT-01": ("cross_layer_audit", {
        "cross_layer_error_triangle_budget",
        "parallel_chan_variance_merge_identity",
        "shannon_entropy_uniform_upper_bound",
        "chebyshev_polynomial_unit_interval_bound",
    }),
}
NAMES.update(name for _, names in DOMAIN_CARDS.values() for name in names)
FRONTIER = {"M-OPT-01", "M-OPT-02", "M-OPT-03", "M-RL-01", "M-ECON-01", "M-ECON-02", "M-ALG-01", "M-ALG-02"}


def load(name):
    return json.loads((ROOT / "methods" / name).read_text(encoding="utf-8"))


class CertifiedMathlibAssets(unittest.TestCase):
    def test_schema_and_exact_public_bank(self):
        entries = load("certified_mathlib_lemmas.json")
        schema = load("certified_mathlib_lemmas_schema.json")
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(entries)
        self.assertEqual((schema["minItems"], schema["maxItems"]), (69, 69))
        self.assertEqual(len(entries), 69)
        self.assertEqual({entry["name"] for entry in entries}, NAMES)
        self.assertEqual(len({entry["id"] for entry in entries}), 69)
        for entry in entries:
            with self.subTest(name=entry["name"]):
                self.assertEqual(set(entry), FIELDS)
                self.assertTrue(entry["standalone_certified"])
                self.assertEqual(entry["certified_lean_version"], "v4.36.0")
                self.assertLessEqual(set(entry["standalone_axioms"]),
                                     {"propext", "Classical.choice", "Quot.sound"})
                self.assertRegex(entry["code"], r"\btheorem\s+" + entry["name"] + r"\b")
                self.assertNotRegex(entry["code"], r"(?m)^\s*import\b")
                self.assertEqual(official_guard_detailed("import Mathlib\n\n" + entry["code"]), [])
                self.assertNotIn("MethodLoop", entry["code"])

    def test_phase1_snippets_are_standalone_and_deterministically_identified(self):
        entries = {entry["name"]: entry for entry in load("certified_mathlib_lemmas.json")}
        phase1 = {name for name in NAMES if name.startswith("p1_")}
        self.assertEqual(len(phase1), 7)
        for name in phase1:
            entry = entries[name]
            self.assertEqual(entry["id"], hashlib.sha256(name.encode()).hexdigest()[:32])
            self.assertNotIn("set_option maxHeartbeats", entry["code"])
            self.assertFalse((phase1 - {name}) & set(re.findall(r"\bp1_\w+", entry["code"])))
        self.assertIn("open MeasureTheory", entries["p1_integrable_inner"]["code"])
        for name in ("p1_weighted_variance", "p1_weighted_mean_sq_le", "p1_bias_sum_bounds"):
            self.assertIn("open scoped BigOperators", entries[name]["code"])
        self.assertIn("have hv :", entries["p1_weighted_mean_sq_le"]["code"])

    def test_schema_rejects_extra_provenance_and_unsafe_certification(self):
        entries = load("certified_mathlib_lemmas.json")
        validator = Draft202012Validator(load("certified_mathlib_lemmas_schema.json"))
        for field, value in (("source_target", "private"), ("standalone_certified", False),
                             ("standalone_axioms", ["unexpected_axiom"]),
                             ("certified_lean_version", "unknown")):
            with self.subTest(field=field):
                changed = deepcopy(entries)
                changed[0][field] = value
                with self.assertRaises(ValidationError):
                    validator.validate(changed)

    def test_frontier_cards_have_unique_ids_bilingual_keywords_and_public_evidence(self):
        library = load("library.json")
        Draft202012Validator(load("schema.json")).validate(library)
        methods = library["methods"]
        self.assertEqual(len(methods), 41)
        self.assertEqual(len({card["id"] for card in methods}), 41)
        cards = {card["id"]: card for card in methods}
        self.assertTrue(FRONTIER | DOMAIN_CARDS.keys() <= cards.keys())
        self.assertEqual(cards["M-REL-01"]["lean_theorems"], [
            "MethodLoop.AuditedTheorems.restrict_test_family",
            "MethodLoop.AuditedTheorems.independence_by_contraction",
        ])
        self.assertEqual(cards["M-LINALG-01"]["lean_theorems"], [
            "MethodLoop.AuditedTheorems.finite_sum_rank_bound",
        ])
        for card_id in FRONTIER | DOMAIN_CARDS.keys():
            with self.subTest(card=card_id):
                card = cards[card_id]
                self.assertTrue(any(re.search(r"[\u4e00-\u9fff]", k) for k in card["keywords"]))
                self.assertTrue(any(re.fullmatch(r"[A-Za-z][A-Za-z -]+", k) for k in card["keywords"]))
                self.assertFalse(any("?" in k for k in card["keywords"]))
                self.assertTrue(any("." in k for k in card["keywords"]))
                self.assertFalse({"the", "and", "of", "for", "with"} & set(card["keywords"]))
                self.assertTrue(card["proven_variants"])
                self.assertTrue(all(v["lean_theorem"] in NAMES for v in card["proven_variants"]))

    def test_domain_cards_link_exact_certified_quartets(self):
        cards = {card["id"]: card for card in load("library.json")["methods"]}
        entries = {entry["name"]: entry for entry in load("certified_mathlib_lemmas.json")}
        generic = {"graph", "bound", "measure", "finite", "martingale", "concentration", "inequality"}
        for card_id, (domain, expected) in DOMAIN_CARDS.items():
            with self.subTest(card=card_id):
                card = cards[card_id]
                track = "track2_coding" if domain == "comm_hw" else "track3_mathlib2_bridge"
                self.assertEqual(card["track"], track)
                keywords = {k.strip().lower() for k in card["keywords"]}
                self.assertFalse((generic | {"the", "and", "of", "for", "with"}) & keywords)
                self.assertTrue(any(re.fullmatch(r"[A-Z]\w*(?:\.\w+)+", k) for k in card["keywords"]))
                variants = card["proven_variants"]
                self.assertEqual(len(variants), 4)
                self.assertCountEqual([v["lean_theorem"] for v in variants], expected)
                for variant in variants:
                    name = variant["lean_theorem"]
                    self.assertEqual(entries[name]["domain"], domain)
                    self.assertEqual(entries[name]["id"], hashlib.sha256(name.encode()).hexdigest()[:32])
                    self.assertEqual(variant["task_id"], "generic:" + name)
                    self.assertIn("Lean v4.36.0 独立", variant["summary"])
                    self.assertEqual(datetime.fromisoformat(variant["verified_at"]).tzinfo, timezone.utc)

    def test_public_assets_are_utf8_without_bom(self):
        for name in ("certified_mathlib_lemmas.json", "certified_mathlib_lemmas_schema.json", "library.json"):
            with self.subTest(path=name):
                raw = (ROOT / "methods" / name).read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
                raw.decode("utf-8")


if __name__ == "__main__":
    unittest.main()
