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
    "M-SUBSP-02": ("wy_perturbation", {
        "compact_wy_gauge_phase_invariance",
        "compact_wy_core_perturbation_frobenius_bound",
        "woodbury_sherman_morrison_matrix_identity",
        "subspace_block_deflation_residual_orthogonality",
    }),
    "M-COMM-02": ("array_doa_mimo", {
        "music_noise_subspace_null_spectrum",
        "mmse_tikhonov_quadratic_optimality",
        "ula_steering_vector_beam_pattern_identities",
        "rls_forgetting_factor_window_bound",
    }),
    "M-HW-02": ("fpga_hw_arith", {
        "mac_accumulator_bitwidth_guard_bits_bound",
        "saturating_clip_projection_nonexpansive",
        "horner_polynomial_pipeline_error_bound",
        "systolic_tiled_gemm_exact_equivalence",
    }),
    "M-COMM-03": ("comm_coding_info", {
        "hamming_sphere_packing_upper_bound",
        "pam_constellation_average_energy_identity",
        "bsc_cascade_flip_probability_identity",
        "hellinger_tv_sandwiched_bounds",
    }),
    "M-DSP-02": ("dsp_spectral_filter", {
        "circular_convolution_dft_multiplication_theorem",
        "dft_time_shift_phase_modulation",
        "iir_first_order_ar_bibo_stability_bound",
        "rayleigh_quotient_hermitian_bounds",
    }),
    "M-DATA-02": ("data_streaming_ml", {
        "softmax_shift_invariance_and_simplex_bounds",
        "bloom_filter_zero_false_negative_invariant",
        "weighted_mean_minimizes_weighted_l2_loss",
        "online_ewma_convex_envelope_and_step_decay",
    }),
    "M-HW-03": ("hw_sched_queue", {
        "token_bucket_leaky_fifo_backlog_bound",
        "binary_reduction_tree_depth_and_associative_eq",
        "little_law_finite_horizon_exact_identity",
        "multi_stage_pipeline_latency_and_throughput_law",
    }),
    "M-AUDIT-02": ("quant_audit_stats", {
        "popoviciu_bounded_variance_upper_bound",
        "chebyshev_finite_sample_tail_bound",
        "matrix_op_frobenius_norm_sandwich",
        "psd_quadratic_form_congruence_and_trace_nonneg",
    }),
    "M-ISAC-01": ("isac_nearfield_radar", {
        "fresnel_parabolic_range_error_bound",
        "matched_filter_cross_correlation_peak_bound",
        "discrete_cramer_rao_variance_lower_bound",
        "isac_bandwidth_range_resolution_monotonicity",
    }),
    "M-SUBSP-03": ("matrix_spectral_stability", {
        "gershgorin_circle_eigenvalue_inclusion",
        "strictly_diagonally_dominant_injective",
        "richardson_optimal_contraction_rate_bound",
        "schur_complement_block_ldu_identity",
    }),
    "M-DSP-03": ("bci_eeg_neuro_signal", {
        "csp_generalized_rayleigh_unit_interval",
        "common_average_reference_orthogonal_projector",
        "whitening_transform_covariance_identity",
        "multichannel_bandpower_relative_simplex",
    }),
    "M-HW-04": ("hw_memory_noc_verify", {
        "cyclic_bank_interleaving_conflict_free_stride",
        "credit_based_flow_control_buffer_safety",
        "fixed_priority_arbiter_onehot_grant_safety",
        "fft_bit_reversal_involution_bijective",
    }),
    "M-COMM-04": ("mimo_precoding_capacity", {
        "zf_precoder_zero_interuser_interference",
        "sinr_fractional_monotonicity_and_bounds",
        "mimo_rank_one_channel_beamforming_gain",
        "ofdm_power_sum_rate_cauchy_upper_bound",
    }),
    "M-ISAC-02": ("nearfield_beamfocusing_6g", {
        "rayleigh_distance_aperture_scaling_law",
        "spherical_wave_distance_triangle_bounds",
        "doppler_shift_velocity_carrier_bounds",
        "subband_phase_spread_partition_bound",
    }),
    "M-HW-05": ("fixed_point_cordic_dsp", {
        "complex_mul_gauss_three_mult_identity",
        "cordic_rotation_norm_scaling_identity",
        "twos_complement_sign_extension_invariance",
        "fixed_point_right_shift_floor_error_bound",
    }),
    "M-SUBSP-04": ("matrix_factorization_qr", {
        "householder_reflector_hermitian_unitary",
        "givens_rotation_orthogonal_zeroing",
        "cholesky_triangular_quadratic_positivity",
        "gram_matrix_hermitian_psd_identity",
    }),
    "M-SUBSP-05": ("iterative_solver_krylov", {
        "neumann_series_finite_truncation_residual",
        "contraction_linear_iteration_error_bound",
        "steepest_descent_exact_line_search_orth",
        "chebyshev_three_term_recurrence_eval",
    }),
    "M-COMM-05": ("rf_impairment_iq_phase", {
        "iq_imbalance_mirror_image_leakage_norm",
        "papr_peak_to_average_power_bounds",
        "unit_circle_phase_noise_chord_bound",
        "adc_uniform_quantizer_sqnr_scaling",
    }),
    "M-COMM-06": ("ecc_linear_crc_ldpc", {
        "linear_code_min_dist_eq_min_weight",
        "parity_check_odd_weight_detection",
        "repetition_code_majority_decoding_correct",
        "binary_hamming_xor_weight_invariance",
    }),
    "M-DSP-04": ("dsp_window_multirate", {
        "hann_window_bounds_and_symmetry",
        "polyphase_decimation_sum_decomposition",
        "signal_coherence_unit_interval_bound",
        "moving_average_fir_convex_hull_and_dc_gain",
    }),
    "M-DATA-03": ("streaming_sketch_privacy", {
        "l1_query_sensitivity_scaling_composition",
        "convex_combination_aggregator_range_bound",
        "normalized_importance_weights_expectation_mono",
        "jaccard_similarity_unit_interval_and_sym",
    }),
    "M-SUBSP-06": ("tensor_tucker_lowrank", {
        "bilateral_projection_tucker_error_split",
        "low_rank_outer_product_frobenius_norm",
        "unitary_invariance_frobenius_norm",
        "matrix_trace_cyclic_and_frob_inner",
    }),
    "M-HWCTRL-02": ("hw_pipeline_control_fsm", {
        "valid_ready_handshake_transfer_conservation",
        "watchdog_timeout_bounded_recovery_fsm",
        "hysteresis_schmitt_trigger_chatter_guard",
        "wcet_serial_pipeline_deadline_margin",
    }),
    "M-AUDIT-03": ("audit_stats_concentration", {
        "markov_finite_sample_nonneg_tail_bound",
        "variance_second_moment_minus_sq_mean",
        "empirical_mean_single_sample_sensitivity",
        "bernoulli_kl_pinsker_quadratic_lower_bound",
    }),
    "M-HW-06": ("bitwidth_cdc_fifo", {
        "gray_code_adjacent_single_bit_diff",
        "gray_binary_bit_recurrence_inverse",
        "ring_buffer_occupancy_wrap_invariant",
        "cdc_two_flop_mtbf_monotonicity",
    }),
    "M-HW-07": ("systolic_tensor_accel", {
        "int8_symmetric_dequant_dot_error_bound",
        "im2col_conv1d_toeplitz_equivalence",
        "sparse_csr_spmv_dense_equivalence",
        "winograd_f2x3_minimal_filter_identity",
    }),
    "M-MIXPREC-02": ("floating_point_ulp_error", {
        "higham_prod_one_plus_delta_bound",
        "inner_product_backward_error_bound",
        "condition_number_linear_system_sensitivity",
        "mixed_precision_iterative_refinement_step",
    }),
    "M-HW-08": ("hw_cache_dvfs_power", {
        "cmos_dvfs_cubic_power_and_energy_law",
        "memory_hierarchy_amat_monotonicity",
        "leakage_dynamic_energy_amgm_optimum",
        "dma_burst_amortized_efficiency_bound",
    }),
    "M-COMM-07": ("ofdm_cp_channel_eq", {
        "circulant_matrix_dft_eigenvalue_diag",
        "ofdm_cp_spectral_efficiency_factor",
        "mmse_scalar_equalizer_mse_optimality",
        "zf_vs_mmse_noise_enhancement_dominance",
    }),
    "M-ISAC-03": ("ris_intelligent_surface", {
        "ris_coherent_phase_alignment_snr_max",
        "ris_quantized_phase_coherence_loss",
        "ris_cascaded_pathloss_midpoint_extremum",
        "ris_direct_plus_reflected_constructive_gain",
    }),
    "M-COMM-08": ("mimo_spatial_diversity", {
        "alamouti_2x2_orthogonality_and_decoupling",
        "mrc_vs_egc_snr_cauchy_dominance",
        "waterfilling_kkt_rate_optimality",
        "mimo_diagonalized_channel_frobenius_power",
    }),
    "M-COMM-09": ("channel_coding_bounds", {
        "plotkin_binary_code_distance_bound",
        "kraft_inequality_prefix_free_binary_code",
        "gibbs_kl_divergence_nonnegativity",
        "kl_divergence_product_chain_additivity",
    }),
    "M-SUBSP-07": ("subspace_angles_grassmann", {
        "projection_distance_frobenius_trace_identity",
        "subspace_overlap_eta_chordal_duality",
        "projector_difference_norm_le_one_quad",
        "subspace_projector_right_unitary_invariance",
    }),
    "M-ISAC-04": ("radar_ambiguity_cfar", {
        "periodic_ambiguity_function_peak_at_origin",
        "ca_cfar_threshold_scale_invariance",
        "coherent_pulse_integration_snr_gain",
        "lfm_chirp_instantaneous_frequency_deriv",
    }),
    "M-DSP-05": ("wavelet_filterbank_pr", {
        "haar_2point_orthogonal_energy_conservation",
        "qmf_polyphase_perfect_reconstruction",
        "first_order_iir_step_response_exact_bounds",
        "parseval_tight_frame_energy_identity",
    }),
    "M-DSP-06": ("kalman_adaptive_lms", {
        "kalman_joseph_form_covariance_psd",
        "kalman_scalar_gain_variance_optimality",
        "nlms_posterior_error_and_weight_contraction",
        "kalman_scalar_riccati_monotone_bound",
    }),
    "M-OPT-04": ("convex_opt_descent", {
        "l_smooth_gradient_descent_decrease_lemma",
        "strongly_convex_pl_gradient_domination",
        "soft_thresholding_proximal_l1_optimality",
        "convex_projection_pythagorean_nonexpansive",
    }),
    "M-GSP-01": ("graph_spectral_laplacian", {
        "graph_laplacian_dirichlet_quadratic_form",
        "graph_laplacian_constant_nullspace_zero_dc",
        "graph_laplacian_trace_total_weight",
        "graph_laplacian_spectral_upper_bound_two",
    }),
    "M-DATA-04": ("streaming_welford_sets", {
        "welford_online_mean_m2_exact_recurrence",
        "ema_finite_horizon_weight_unity",
        "subset_mean_bounded_by_global_extrema",
        "jaccard_distance_symm_diff_identity",
    }),
    "M-AUDIT-04": ("eval_calibration_metrics", {
        "brier_score_proper_scoring_optimality",
        "f1_score_harmonic_bounds_and_am_ineq",
        "ece_binned_calibration_global_bias_bound",
        "binary_cross_entropy_proper_scoring_optimality",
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
        self.assertEqual((schema["minItems"], schema["maxItems"]), (229, 229))
        self.assertEqual(len(entries), 229)
        self.assertEqual({entry["name"] for entry in entries}, NAMES)
        self.assertEqual(len({entry["id"] for entry in entries}), 229)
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
        self.assertEqual(len(methods), 81)
        self.assertEqual(len({card["id"] for card in methods}), 81)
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
        coding = {"comm_hw", "comm_coding_info", "ecc_linear_crc_ldpc", "channel_coding_bounds"}
        for card_id, (domain, expected) in DOMAIN_CARDS.items():
            with self.subTest(card=card_id):
                card = cards[card_id]
                track = "track2_coding" if domain in coding else "track3_mathlib2_bridge"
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
                    if domain == "graph_spectral_laplacian":
                        for field in ("statement_nl", "method_hint", "keywords_en"):
                            self.assertNotRegex(str(entries[name][field]), r"(?i)bound|measure|finite")
                    axioms = entries[name]["standalone_axioms"]
                    self.assertEqual(axioms, sorted(axioms))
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
