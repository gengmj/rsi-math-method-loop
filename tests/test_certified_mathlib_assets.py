"""Public certified snippets and frontier method cards remain self-contained."""

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import unittest

from jsonschema import Draft202012Validator, ValidationError

from method_loop.curate_audits import PRIVATE, strings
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
    "M-HW-09": ("adder_booth_arith", {
        "full_adder_carry_save_conservation",
        "booth_radix2_recoding_exact_sum",
        "unsigned_saturating_add_monoid_bounds",
        "power_of_two_bit_slice_reconstruction",
    }),
    "M-HW-10": ("systolic_dataflow_pe", {
        "blocked_matrix_mul_partition_equivalence",
        "strassen_2x2_block_matrix_identity",
        "systolic_2d_array_latency_and_utilization",
        "accumulated_mac_rounding_error_linear_bound",
    }),
    "M-HW-11": ("cache_coherence_arbiter", {
        "round_robin_pointer_bijective_coverage",
        "fifo_backpressure_occupancy_conservation",
        "set_associative_cache_address_bijection",
        "crc_gf2_polynomial_syndrome_linearity",
    }),
    "M-HW-12": ("hls_scheduling_retiming", {
        "retiming_path_cycle_registers_conservation",
        "hls_loop_pipeline_recurrence_ii_bound",
        "hls_resource_and_recurrence_mii_bound",
        "clock_gating_power_breakeven_criterion",
    }),
    "M-COMM-10": ("massive_mimo_favorable_prop", {
        "massive_mimo_mrt_sir_coherence_bound",
        "orthogonal_pilot_ls_channel_recovery",
        "mimo_mmse_precoder_push_through_duality",
        "shannon_hartley_infinite_bandwidth_ceiling",
    }),
    "M-COMM-11": ("constellation_modulation_evm", {
        "psk_constellation_modulus_and_adjacent_chord",
        "square_qam_product_energy_separability",
        "evm_rms_snr_reciprocal_square_identity",
        "nyquist_isi_free_pulse_exact_recovery",
    }),
    "M-COMM-12": ("polar_bch_coding_algebra", {
        "polar_arikan_2x2_involution_gf2",
        "syndrome_coset_equivalence_linear_code",
        "hamming_ball_translation_invariance_binary",
        "gilbert_varshamov_maximal_code_volume_bound",
    }),
    "M-COMM-13": ("link_budget_friis_thermal", {
        "friis_cascade_noise_factor_dominance",
        "friis_free_space_path_loss_scaling",
        "thermal_noise_eb_n0_bandwidth_identity",
        "ula_half_wavelength_anti_grating_lobe",
    }),
    "M-DSP-07": ("toeplitz_levinson_autocorr", {
        "circular_autocorrelation_toeplitz_hermitian_psd",
        "levinson_schur_prediction_error_monotone",
        "wiener_orthogonality_principle_mse_optimality",
        "zero_padded_signal_energy_invariance",
    }),
    "M-SUBSP-08": ("matrix_kronecker_hadamard", {
        "kronecker_mixed_product_and_adjoint",
        "kronecker_unitary_and_projector_closure",
        "kronecker_trace_and_frobenius_multiplicative",
        "hadamard_product_l1_frobenius_cauchy_bound",
    }),
    "M-HWCTRL-03": ("lyapunov_lqr_stability", {
        "discrete_lyapunov_energy_telescoping_decay",
        "discrete_lqr_scalar_bellman_riccati_opt",
        "controllability_gramian_loewner_monotone_psd",
        "exponential_lti_impulse_bibo_l1_bound",
    }),
    "M-DSP-08": ("compressed_sensing_rip", {
        "rip_polarization_inner_product_preservation",
        "l1_l2_linf_norm_hierarchy_finset",
        "mutual_coherence_gram_rip_sandwich",
        "k_sparse_l1_l2_cauchy_bound",
    }),
    "M-DATA-05": ("differential_privacy_mech", {
        "dp_parallel_composition_max_budget",
        "dp_group_privacy_k_step_scaling",
        "laplace_mechanism_density_ratio_dp",
        "randomized_response_unbiased_and_dp",
    }),
    "M-DATA-06": ("attention_softmax_transformer", {
        "flash_attention_online_softmax_merge",
        "layernorm_affine_invariance_and_moments",
        "attention_weighted_value_norm_envelope",
        "rope_rotary_2d_relative_position_identity",
    }),
    "M-OPT-05": ("sgd_momentum_adam_bounds", {
        "adagrad_sqrt_telescoping_sum_bound",
        "huber_loss_symmetry_and_envelope_bounds",
        "cosine_annealing_schedule_bounds_and_points",
        "polyak_ruppert_convex_average_bound",
    }),
    "M-HW-13": ("formal_queue_network_calc", {
        "network_calculus_leaky_bucket_delay_backlog",
        "edf_hyperperiod_utilization_schedulability",
        "gps_weighted_fair_queueing_rate_guarantee",
        "leaky_bucket_envelope_subadditivity_merge",
    }),
    "M-HW-14": ("fixed_point_overflow_dsp", {
        "signed_q_format_overflow_range_check",
        "fir_filter_bit_growth_guard_bits",
        "fixed_point_shift_composition_scale",
        "signed_clamp_lipschitz_error_bound",
    }),
    "M-ISAC-05": ("isac_cramer_rao_fisher", {
        "fisher_info_additive_crlb_monotone",
        "coupled_2x2_fisher_schur_crlb_penalty",
        "ula_doa_aperture_cubic_fisher_scaling",
        "isac_snr_fusion_harmonic_variance_bound",
    }),
    "M-SUBSP-09": ("subspace_wedin_sin_theta", {
        "equal_rank_projector_sin_theta_symmetry",
        "orthogonal_complement_pythagorean_energy",
        "rayleigh_quotient_unitary_similarity_inv",
        "subspace_leakage_trace_sandwich",
    }),
    "M-HW-15": ("noc_mesh_routing_deadlock", {
        "mesh2d_manhattan_metric_and_diameter",
        "xy_dimension_order_routing_minimal_hops",
        "noc_bisection_bandwidth_throughput_ceiling",
        "wormhole_flit_pipeline_latency_formula",
    }),
    "M-DATA-07": ("quantized_neural_activations", {
        "relu_lipschitz_nonneg_homogeneity",
        "sigmoid_unit_interval_symmetry_deriv",
        "binary_sign_quantization_scale_optimality",
        "affine_ptq_clip_plus_round_error_bound",
    }),
    "M-AUDIT-05": ("robust_stats_huber_median", {
        "sample_median_l1_loss_optimality",
        "pearson_empirical_correlation_unit_bound",
        "weighted_least_squares_normal_eq_opt",
        "mad_le_std_deviation_cauchy_bound",
    }),
    # Wave 9
    "M-MIXPREC-03": ("paper_orrery_sparse_fp64_emul", {
        "orrery_centered_crt_reconstruct",
        "orrery_certified_column_relative_error",
        "orrery_directed_column_guard",
        "orrery_residual_entry_holder",
    }),
    "M-HWCTRL-04": ("paper_witcert_kv_quant_gating", {
        "witcert_blockwise_token_refinement",
        "witcert_softmax_eform_tv",
        "witcert_softmax_two_sided_tv",
        "witcert_tier_a_band_logit",
    }),
    "M-MIXPREC-04": ("paper_ozaki2_crt_block_lu", {
        "ozaki2_crt_centered_dot_recovery",
        "ozaki2_gemm_quantization_certificate",
        "ozaki2_lu_componentwise_history_growth",
        "ozaki2_scalar_entry_bit_gap",
    }),
    "M-HW-16": ("paper_memory_energy_law", {
        "kv_capacity_uncovered_energy",
        "ring_half_orbit_phase_sum",
        "ring_seed_rotation_floor",
        "volatile_sync_rent_bridge",
    }),
    "M-HW-17": ("paper_orbit_distributed_sym", {
        "orbit_causal_receive_projection",
        "orbit_certified_unique_representative",
        "orbit_finish_time_range",
        "orbit_retained_coordinate_count",
    }),
    "M-HW-18": ("paper_round_robin_lpt_sched", {
        "rr_bf_one_block_gap_contraction",
        "rr_bf_run_spread_gap_envelope",
        "rr_bf_top_k_range_cost",
        "rr_lpt_cutoff_smallest_sum",
    }),
    "M-ISAC-06": ("paper_mimo_isac_crb_rate", {
        "mimo_isac_crb_freeze_threshold",
        "mimo_isac_crb_hessian_modes",
        "mimo_isac_crb_schur_wishart_psd",
        "mimo_isac_crb_waterfill_minimum",
    }),
    "M-COMM-14": ("paper_onebit_mimo_capacity", {
        "onebit_mimo_bit_posterior_variance",
        "onebit_mimo_golden_kl_decomposition",
        "onebit_mimo_line_mixture_supermodular",
        "onebit_mimo_scaled_curvature_psd",
    }),
    "M-COMM-15": ("paper_symbol_pair_wei_duality", {
        "symbolPairWei_projective_neighborhood_rank",
        "symbolPairWei_quotient_profile_minimum",
        "symbolPairWei_reflected_multiplicity",
        "symbolPairWei_support_neighborhood_iff",
    }),
    "M-COMM-16": ("paper_minimal_binary_lrc_codes", {
        "binaryLrc_affine_puncture_min_weight",
        "binaryLrc_dense_translate_repair",
        "binaryTrace_ashikhminBarg_minimal",
        "binaryTrace_cartesian_hamming_weight",
    }),
    "M-DSP-09": ("paper_phase_quantized_music_doa", {
        "pqmusic_dirichlet_chord_bound",
        "pqmusic_harmonic_index_iff",
        "pqmusic_offdiag_steering_covariance",
        "pqmusic_unaliased_leakage_limit",
    }),
    "M-SUBSP-10": ("paper_randomized_tucker_tt_svd", {
        "t3_rsvd_gap_weighted_tail",
        "t3_rsvd_power_sketch_diagonal",
        "t3_rsvd_projected_error_split",
        "t3_tucker_kronecker_core_energy",
    }),
    "M-GSP-02": ("paper_lanczos_graph_lowpass", {
        "lanczos_inverse_polynomial_lowpass",
        "lanczos_lowband_spectral_coverage",
        "lanczos_ritz_galerkin_residual",
        "lanczos_signed_jacobi_scaling",
    }),
    "M-DSP-10": ("paper_klt_ar_symmetry_groups", {
        "klt_ar_corner_covariance_rank",
        "klt_ar_distinct_lag_permutations",
        "klt_ar_positive_pole_symbol_strict",
        "klt_ar_secular_cauchy_eigenspace",
    }),
    "M-DATA-08": ("paper_continual_fdp_composition", {
        "cpc_fdp_balanced_attack_excess",
        "cpc_fdp_remaining_cdf_creation",
        "cpc_fdp_rr_excess_rescaling",
        "cpc_fdp_tradeoff_order_not_level_order",
    }),
    "M-OPT-06": ("paper_robust_lasso_opnorm_amp", {
        "opnorm_lasso_adversarial_residual_max",
        "opnorm_lasso_amp_radial_cap",
        "opnorm_lasso_joint_dual_max",
        "opnorm_lasso_threshold_box_distance",
    }),
    # Wave 10
    "M-SUBSP-11": ("paper_nla_involution_alg", {
        "nla_involution_alg_corner_sqrt_transport",
        "nla_involution_alg_householder_any_root",
        "nla_involution_alg_split_qr_double_lr",
        "nla_involution_alg_svd_qr_gram_swap",
    }),
    "M-SUBSP-12": ("paper_star_algebra_tensor_svd", {
        "star_algebra_svd_gram_conjugate_powers",
        "star_algebra_svd_nilpotent_right_ideal_descent",
        "star_algebra_svd_rank_one_perturbation_norm_rigidity",
        "star_algebra_tensor_svd_projector_frobenius_split",
    }),
    "M-SUBSP-13": ("paper_krylov_laplace_conv", {
        "krylov_laplace_box_product_tail",
        "krylov_laplace_paired_gmres_polynomial",
        "krylov_laplace_pullback_rayleigh_error",
        "krylov_laplace_singular_to_ritz_product",
    }),
    "M-DATA-09": ("paper_1lipschitz_vec_networks", {
        "lipvec_isometric_chord_rigidity",
        "lipvec_kkt_cesaro_pointwise_rate",
        "lipvec_maxaffine_kkt_state_norm",
        "lipvec_net_interpolation_uniform_error",
    }),
    "M-HWCTRL-05": ("paper_seamforge_formal_phys", {
        "seamforge_arrhenius_viscosity_pade_envelope",
        "seamforge_neohookean_shear_chord_iff",
        "seamforge_qldpc_disjoint_hook_fault_weight",
        "seamforge_yeoh_modulus_false_pass_wedge",
    }),
    "M-DATA-10": ("paper_byzantine_grad_verify", {
        "byzantine_grad_verify_appended_geometric_medians",
        "byzantine_grad_verify_centered_clip_honest_mean",
        "byzantine_grad_verify_krum_counting_factor_lt_five_iff",
        "byzantine_grad_verify_trimmed_mean_honest_deviation",
    }),
    "M-DATA-11": ("paper_sketched_influence_proj", {
        "sketched_influence_proj_gram_score_mse",
        "sketched_influence_proj_kron_secant_obstruction",
        "sketched_influence_proj_rank_gap_damping_floor",
        "sketched_influence_proj_zero_ridge_affine_error",
    }),
    "M-MIXPREC-05": ("paper_binary_hypercube_quant", {
        "binary_hypercube_quant_ising_gram_expansion",
        "binary_hypercube_quant_radial_alignment_floor",
        "binary_hypercube_quant_strict_primal_minima",
        "binary_hypercube_quant_threshold_cell_distortion",
    }),
    "M-DSP-11": ("paper_binary_seq_psl_bound", {
        "binary_seq_psl_endpoint_hexagon_quadratic",
        "binary_seq_psl_galois_interval_reduction",
        "binary_seq_psl_negaperiodic_resonance",
        "binary_seq_psl_sample_centering_correction",
    }),
    "M-COMM-17": ("paper_list_estimation_bounds", {
        "list_estimation_bounds_cell_entropy_power",
        "list_estimation_bounds_convex_shared_candidate",
        "list_estimation_bounds_czz_topk_miss",
        "list_estimation_bounds_uncovered_risk",
    }),
    "M-COMM-18": ("paper_mimo_covert_awgn", {
        "mimo_covert_awgn_expurgation_retention",
        "mimo_covert_awgn_kld_mode_ceiling",
        "mimo_covert_awgn_second_order_gap",
        "mimo_covert_awgn_shifted_gsvd_power",
    }),
    "M-COMM-19": ("paper_binary_code_constr_x", {
        "binary_code_constr_x_graded_deficit_average",
        "binary_code_constr_x_odd_block_puncture_saving",
        "binary_code_constr_x_rank_two_tail_uniqueness",
        "binary_code_constr_x_simplex_support_minimum",
    }),
    "M-COMM-20": ("paper_net_coding_vs_routing", {
        "net_coding_vs_routing_four_component_recursion",
        "net_coding_vs_routing_packet_defect_rank",
        "net_coding_vs_routing_shared_cut_transcript",
        "net_coding_vs_routing_shared_edge_path_load",
    }),
    "M-DSP-12": ("paper_sinc_spectral_landau", {
        "sinc_spectral_landau_box_convolution_outer_piece",
        "sinc_spectral_landau_cantor_cluster_multiplicity",
        "sinc_spectral_landau_cosine_gram_dirichlet_square",
        "sinc_spectral_landau_eigenfilter_parity_zeros",
    }),
    "M-OPT-07": ("paper_matrix_cgmt_minmax", {
        "matrix_cgmt_minmax_gram_sqrt_trace_defect",
        "matrix_cgmt_minmax_joint_perturbation_envelope",
        "matrix_cgmt_minmax_nested_saddle_attainment",
        "matrix_cgmt_minmax_signed_saddle_stability",
    }),
    "M-HW-19": ("paper_pinwheel_realtime_sched", {
        "pinwheel_realtime_agent_window_capacity",
        "pinwheel_realtime_compression_gap_iff",
        "pinwheel_realtime_doubling_long_agent_collision",
        "pinwheel_realtime_ruler_cover_iff",
    }),
}
PAPER_SOURCES = {
    "M-MIXPREC-03": "2612.44817v1",
    "M-HWCTRL-04": "2607.28699v3",
    "M-MIXPREC-04": "2612.11504v1",
    "M-HW-16": "2609.00744v2",
    "M-HW-17": "2612.36121v1",
    "M-HW-18": "2612.46879v1",
    "M-ISAC-06": "2612.27528v1",
    "M-COMM-14": "2612.27133v2",
    "M-COMM-15": "2612.43512v1",
    "M-COMM-16": "2612.34451v1",
    "M-DSP-09": "2612.09644v1",
    "M-SUBSP-10": "2612.48340v1",
    "M-GSP-02": "2609.29086v3",
    "M-DSP-10": "2611.11624v2",
    "M-DATA-08": "2612.46870v1",
    "M-OPT-06": "2612.33678v1",
    "M-SUBSP-11": "2611.14831v2",
    "M-SUBSP-12": "2610.40450v1",
    "M-SUBSP-13": "2610.14946v2",
    "M-DATA-09": "2612.03560v1",
    "M-HWCTRL-05": "2612.47360v1",
    "M-DATA-10": "2612.46395v1",
    "M-DATA-11": "2612.47336v1",
    "M-MIXPREC-05": "2612.46560v1",
    "M-DSP-11": "2612.28471v1",
    "M-COMM-17": "2612.38721v1",
    "M-COMM-18": "2612.43298v1",
    "M-COMM-19": "2612.30175v1",
    "M-COMM-20": "2612.40124v1",
    "M-DSP-12": "2611.08401v1",
    "M-OPT-07": "2612.44434v1",
    "M-HW-19": "2612.45509v1",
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
        self.assertEqual((schema["minItems"], schema["maxItems"]), (445, 445))
        self.assertEqual(len(entries), 445)
        self.assertEqual({entry["name"] for entry in entries}, NAMES)
        self.assertEqual(len({entry["id"] for entry in entries}), 445)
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
        self.assertEqual(len(methods), 135)
        self.assertEqual(len({card["id"] for card in methods}), 135)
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
        coding = {"comm_hw", "comm_coding_info", "ecc_linear_crc_ldpc", "channel_coding_bounds",
                  "polar_bch_coding_algebra", "paper_symbol_pair_wei_duality",
                  "paper_minimal_binary_lrc_codes", "paper_binary_code_constr_x",
                  "paper_net_coding_vs_routing"}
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

    def test_paper_cards_cite_the_matching_version_and_cover_two_waves(self):
        cards = {c["id"]: c for c in load("library.json")["methods"]}
        self.assertEqual(len(set(PAPER_SOURCES.values())), 32)
        self.assertEqual({key for key, (d, _) in DOMAIN_CARDS.items() if d.startswith("paper_")},
                         PAPER_SOURCES.keys())
        entries = load("certified_mathlib_lemmas.json")
        for offset, start in ((0, 317), (16, 381)):
            wave = list(PAPER_SOURCES)[offset:offset + 16]
            expected = {name for key in wave for name in DOMAIN_CARDS[key][1]}
            self.assertEqual(len(expected), 64)
            self.assertEqual({r["name"] for r in entries[start:start + 64]}, expected)
            for key in wave:
                card = cards[key]
                self.assertEqual(card["source_arxiv"], PAPER_SOURCES[key])
                for field in ("name", "bottleneck_pattern", "core_transformation",
                              "required_hypotheses", "failure_conditions", "variant_directions"):
                    for text in strings(card[field]):
                        self.assertRegex(text, r"[一-鿿].* / .*[A-Za-z]", (key, field))

    def test_engineering_drift_probes_and_audit(self):
        benchmark = load("../benchmarks/engineering_semantic_drift_probes.json")
        audit = load("../audits/semantic_drift_audit_summary.json")
        flaws = dict(quantifiers=6, bounds=5, hypotheses=8, conventions=3,
                     definitions=14, satisfiable=2, junk_values=8, as_printed=2)
        self.assertCountEqual(audit["checklist"], flaws.keys())
        families = benchmark["families"]
        self.assertEqual(len(families), 32)
        self.assertEqual(len({f["id"] for f in families}), 32)
        self.assertEqual(Counter(f["level"] for f in families), {"basic": 16, "hard": 16})
        drifted = [v for f in families for v in f["drifted"]]
        self.assertEqual(len({v["id"] for v in drifted}), 48)
        levels = Counter(f["level"] for f in families for _ in f["drifted"])
        self.assertEqual(levels, {"basic": 24, "hard": 24})
        self.assertEqual(Counter(v["flaw"] for v in drifted), flaws)
        self.assertEqual(benchmark["summary"], dict(
            families=32, probes=80, faithful=32, drifted=48,
            levels={"basic": 40, "hard": 40}, primary_flaws=flaws))
        self.assertEqual(benchmark["compilation"]["compiled"], 80)
        self.assertEqual(benchmark["compilation"]["exit_code"], 0)
        for family in families:
            self.assertEqual(set(family), {"id", "level", "paper", "label", "faithful", "drifted"})
            self.assertTrue(family["paper"].strip() and family["label"].strip())
            self.assertIn(len(family["drifted"]), (1, 2))
            claims = {family["faithful"]}
            for variant in family["drifted"]:
                self.assertLessEqual(set(variant), {"id", "flaw", "also", "lean", "why"})
                self.assertTrue(variant["id"].startswith(family["id"] + "."))
                self.assertTrue(variant["why"].strip())
                self.assertLessEqual(set(variant.get("also", [])), flaws.keys())
                self.assertNotIn(variant["lean"], claims)
                claims.add(variant["lean"])
            for claim in claims:
                self.assertTrue(claim.startswith("def claim_1 : Prop :="))

        self.assertEqual((audit["audited"], audit["strict_ok"]), (320, 313))
        equiv = audit["non_vacuous_equiv"]
        self.assertEqual(equiv["checker"], "checkNonVacuousEquiv")
        self.assertEqual((equiv["submitted"], equiv["kernel_verified"], equiv["meta_passed"]),
                         (313, 313, 313))
        cohorts = audit["cohorts"]
        self.assertEqual([(c["waves"], c["audited"], c["strict_ok"], c["prose_discrepancies"])
                          for c in cohorts], [("Waves 1–6", 192, 185, 7), ("Waves 9–10", 128, 128, 0)])
        self.assertEqual(cohorts[1]["shards"], 8)
        for key in ("submitted", "kernel_verified", "meta_passed"):
            self.assertEqual([c[key] for c in cohorts], [185, 128])
            self.assertEqual(sum(c[key] for c in cohorts), equiv[key])
        items = audit["as_printed"]
        self.assertEqual(len(items), audit["audited"] - audit["strict_ok"])
        self.assertCountEqual([r["name"] for r in items], [
            "pam_constellation_average_energy_identity", "iir_first_order_ar_bibo_stability_bound",
            "rayleigh_quotient_hermitian_bounds", "discrete_cramer_rao_variance_lower_bound",
            "fixed_priority_arbiter_onehot_grant_safety", "watchdog_timeout_bounded_recovery_fsm",
            "soft_thresholding_proximal_l1_optimality",
        ])
        for item in items:
            self.assertEqual(set(item), {"name", "checklist_gaps", "note"})
            self.assertIn(item["name"], NAMES)
            self.assertTrue(item["note"].strip())
            self.assertIn("as_printed", item["checklist_gaps"])
            self.assertLessEqual(set(item["checklist_gaps"]), flaws.keys())
        for asset in (benchmark, audit):
            self.assertEqual(asset["lean_version"], "v4.36.0")
            content = "\n".join(strings(asset))
            self.assertNotRegex(content, PRIVATE)
            self.assertNotRegex(content, r"(?i)users[\\/]|admin(?:istrator)?\b|backups[\\/]|"
                                r"论文\s*审计|研究\s*方向|auto[-_]research[-_]mimo|"
                                r"https?://|@|(?:user|org|account|personal)[_-]?id\b|"
                                r"source_(?:file|target)|counterexample|clue_pending")

    def test_public_assets_are_utf8_without_bom(self):
        for name in ("certified_mathlib_lemmas.json", "certified_mathlib_lemmas_schema.json", "library.json",
                     "../benchmarks/engineering_semantic_drift_probes.json",
                     "../audits/semantic_drift_audit_summary.json"):
            with self.subTest(path=name):
                raw = (ROOT / "methods" / name).read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
                self.assertNotIn(b"\r", raw)
                raw.decode("utf-8")


if __name__ == "__main__":
    unittest.main()
