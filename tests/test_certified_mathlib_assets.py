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
# Each group pins the version, domain suffix and four declaration suffixes in paper order.
# Store the common wave/paper prefix once rather than repeating it for each name.
PAPER_WAVES = {
    11: ("MIXPREC", 6, """
2612.48059v1 precision_trap_continual_48059 unbiased_grid_mse block_leakage_floor block_spectrum_full_rank bank_null_preservation
2612.45490v1 learning_coordinate_systems_45490 affine_projection_iff_period diagonal_magnitudes_xor boundary_exact_fit_count bucket_majority_coarsening
2612.43859v1 venice_universal_spectral_43859 spectral_ratio_bounds waterfilling_optimum tier_isometry norm_restoration
2612.41870v1 where_does_adapter_41870 substep_deletion balanced_dither subspace_energy woodbury_inverse
2612.41547v1 what_does_straight_41547 rounded_residual_alignment offgrid_weighted_excess balanced_shift_moment network_loss_certificate
2612.42959v1 finding_stationary_points_42959 grid_rounding_bias sampled_rank_bound projected_descent gradient_query_ceiling
2612.37941v1 accurate_models_intel_37941 xmx_below_grid fp16_dot_lattice amx_tie_order zero_mismatch_quantile
2612.36247v1 ecvq_generative_entropy_36247 local_quantization_center exact_mse_region finite_edit_error finite_edit_geometry
2612.34793v1 large_scale_low_34793 random_dot_mean input_square_variance rounding_square_variance relu_network_exact
2612.32411v1 topology_is_all_32411 binary_belief_obstruction marked_update_iff forecast_separation grouped_error_sharp
2612.32043v1 privacy_has_memory_32043 future_rms_lower_bound delayed_quantizer_separation shared_trigger_strict_rdp within_batch_shift_bounds
2612.31837v1 lower_bounds_layerwise_31837 group_spectral_tail cube_radius_optimality covering_error_bound additive_exact_boundary
2612.31103v1 joint_runtime_optimization_31103 calibrated_error_split base_score_identity feedback_cost_monotone prefill_budget_reserve
2612.31101v1 measurement_order_minimum_31101 fresh_fault_bound direct_round_minimum interval_cost_bound chain_parity_moments
2612.31441v1 quantization_dimensions_metric_3144 separated_extraction codebook_error_lower negative_ball_window spectrum_count_bound
2612.30663v1 gated_task_arithmetic_30663 ideal_psi_zero_interference adamw_residual_span row_error_polynomial gd_gate_closed_form
"""),
    12: ("HW", 20, """
2612.48590v1 closing_or_library_48590 cession_optimality dictionary_upper_bound integer_cutoff resolvent_validity
2612.48171v1 regularized_inexact_dual_48171 armijo_squared_decrease inner_spectral_floor pcg_residual_threshold primal_feasibility
2612.47712v1 locality_parallelism_sparsity_47712 forward_summary_merge moment_cost_threshold occupied_block_bounds zero_query_moment_gradient
2612.47622v1 fast_fly_error_47622 deterministic_projection one_sided_quantile repeated_checks sketch_distortion
2612.47483v1 parallel_exact_all_47483 doubling_min_plus euler_interval_bound negative_cycle_violation prefix_winner
2612.47275v1 sparse_design_block_47275 reference_gram_scaling frame_colour_bound two_level_schwarz_lower dirichlet_end_rank
2612.46974v1 subquadratic_time_matrix_46974 enlargement_gain five_term_identity frontier_savings lifted_query
2612.47904v1 rl_spai_algebraically_47904 incremental_qr_column residual_norm_update exact_reduction_cache shifted_episode_return
2612.46509v1 hadamard_norm_prefix_46509 covariance_identity hankel_square_entry odd_sine_sum pairwise_local_gain
2612.46330v1 reducing_latency_communication_4633 bivariate_factorization checksum_identity single_loss_decode strassen_weight_two
2612.46010v1 optimal_deterministic_parallel_4601 four_column_elimination sampled_threshold_gap index_weight_sum block_minima_monotone
2612.45170v1 regime_adaptive_tensor_45170 exit_cost far_block_complexity one_step_decrease switching_budget
2612.44582v1 resketch_mergeable_partitionable_44 dynamic_row_success filter_preserves_frequency kll_weighted_frequency partition_load_bound
2612.43956v1 quantum_versus_classical_43956 sign_code_separation readout_copy_gate_bounds dimension_thresholds heat_lookup_threshold
2612.43840v1 dynamical_low_rank_43840 cp_three_pair_expansion tt_real_block_contraction sog_global_residual reflected_angular_bound
2612.43819v1 sparse_hitting_sets_43819 power_window prefix_clear tile_capacity random_guarantee
"""),
    13: ("AUDIT", 6, """
2612.49068v1 cd_spec_lossless_49068 exact_inheritance vault_slot_bound survival_product_bound gate_thresholds
2612.49054v1 learning_empirical_measures_49054 bounded_cell_projection local_surrogate_bound quantile_coordinate_isometry radial_moment_repair
2612.48677v1 unicomark_unbiased_robust_48677 bsc_count_llr uniform_hamming_loss routed_margin balanced_recovery_bound
2612.48568v1 what_clustering_quote_48568 normaliser_spread optimism_envelope sampling_count scalar_excess_cap
2612.48405v1 tensor_compression_mixture_48405 channel_projection scalar_profile pooled_posterior_gain weighted_overlap_floor
2612.48396v1 continual_domain_pre_48396 clmsm_zero_iff fastdoc_triplet_minimum hamming_embedding_sq_error skipclip_misordered_pair_bound
2612.48121v1 reasoning_privileged_answer_48121 gated_kd_mean greedy_psi_equiv softmax_argmax softmax_confidence
2612.47884v1 decoding_trajectory_forgetting_4788 kendall_similarity_range pairwise_order_kl token_kl_nonneg trajectory_kl_bound
2612.47784v1 more_models_or_47784 d2g_missing_calls d2g_score_loss d2g_finite_budget d2g_sharp_coefficient
2612.47778v1 encore_training_free_47778 affine_feature_shift band_power_match fixed_gain_correction ridge_minimum
2612.47709v1 causal_discovery_batched_47709 batch_correction_bound hellinger_moment_bound penalized_score_separation streaming_recenter
2612.47415v1 limit_laws_beta_47415 bernoulli_likelihood_split multiplier_sqrt_contraction one_step_moment perpetuity_prefix_bound
2612.47148v1 which_noise_levels_47148 channel_mean_bound gaussian_band_price sampler_half_young uniform_score_energy
2612.46652v1 clustering_trainability_thresholds_ attention_deficit_bound closed_threshold local_power_dissipation quenched_rate_gap
2612.46356v1 demystifying_maximum_attention_4635 early_tracking_bound global_loss_floor normalized_task_perturbation output_error_score_gradient
2612.45901v1 fast_algebraic_uniform_45901 clipped_log_optimum oa_pair_unique retained_risk_optimum strict_efficiency_ratio
"""),
    14: ("COMM", 21, """
2612.48512v1 new_bounds_equal_48512 binary_entropy_majorant bootstrap_gain cell_corner_bound potential_sum
2612.47863v1 joint_source_channel_47863 exotic_class_rounding logistic_subset_converse noiseless_cutoff_maximum product_gain_bound
2612.47539v1 robust_gain_control_47539 conditional_beam_cancellation mrt_coherent_power quadratic_transform_gap stability_row_bound
2612.47504v1 general_formula_quantum_47504 diagonal_variational spectral_threshold_slack stochastic_positive_part tail_half_l1
2612.47141v1 exact_multiplicativity_conjugate_47 channel_interpolation hermitian_trace_square paired_power_exactness threshold_half_kl
2612.47076v1 information_freshness_multi_47076 age_interval_lower_bound balanced_two_channel_mean cycle_reward_moments strict_two_approximation
2612.46743v1 new_lower_bound_46743 bsc_exchange lengths_rate ternary_entropy tv_permutation
2612.46661v1 error_exponents_classical_46661 augustin_cost_tilt codeword_tilt_bound relaxed_cost_mass testing_moment_bound
2612.46236v1 fairness_oriented_stochastic_46236 simplex_shift_order signed_surrogate_sinr sampled_sinr_envelope worst_user_convergence
2612.46112v1 binary_output_gelfand_46112 extreme_mixture kernel_equations kernel_row score_interval
2612.45920v1 inference_centric_semantic_45920 fano_context_bound gradient_tension outage_dominance flat_budget_ceiling
2612.45809v1 capacity_limits_embodied_45809 halfturn_phase_kernel interval_variance matched_radial_displacement scalar_codebook_reuse
2612.45230v1 noise_ofdm_estimation_45230 low_snr_gain_eq_iff ofdm_identification_and_fisher weighted_energy_llr zero_padded_covariance_sign
2612.45147v1 rate_invariant_precoding_45147 channel_separation_leakage common_scale_threshold peak_power_floor row_power_convexity
2612.44929v1 enhanced_fractional_programming_449 clipped_spectral_max joint_auxiliary_max mm_rate_monotone polar_conjugate_max
2612.44587v1 selective_wireless_energy_44587 finite_retention_bounds sharp_spectral_contrast diode_reversal_threshold matched_rational_bound
"""),
    15: ("ISAC", 7, """
2612.47697v1 adaptive_optimization_framework_476 af_shift_increment fft_coordinate_score mm_masked_energy softmax_peak_mono
2612.47660v1 nora_non_orthogonal_47660 af_moment_contraction q_step_gram_invariance radial_spectrum_projection smooth_maximum_bound
2612.46737v1 sensing_privacy_isac_46737 los_zero_loss_iff no_los_mean_matching projector_covariance strong_echo_sector
2612.46448v2 radarlrp_part_indoor_46448 01_radial_projection 02_merged_gate 03_scaled_gaussian 04_particle_normalization
2612.46394v1 noise_aware_spatial_46394 observable_band alias_correction resolved_phase information_peak
2612.46025v2 exact_minimax_risk_46025 conditional_mse dither_density_bound dual_origin_threshold dual_support_square
2612.45106v1 how_long_can_45106 shortening_dimension singleton_residue syndrome_length_bound two_pair_criterion
2612.44655v1 temporal_rank_restoration_44655 block_commutation_paths excited_normal_kernel graph_energy temporal_minor
2612.44552v1 exploiting_jamming_periodicity_4455 diagonal_residual echo_stability margin_recovery recognition_alignment
2612.44520v1 ris_vs_relay_44520 detection_saturation df_bottleneck_rate geometric_channel_rank ris_phase_projection
2612.44290v1 secrecy_optimal_charging_44290 clipping_preserves_cap diode_third_moment_bounds minimum_peak_inverse secrecy_source_mono
2612.43338v1 beyond_diagonal_ris_43338 bcd_objective_limit branch_sensitivity quadratic_transform scattering_increment
2612.43114v1 galois_narrow_sense_43114 canonical_bch_interval coset_leader_test lift_orbit_minimum two_sided_obstruction
2612.42473v1 learning_nonlinear_waveform_42473 common_phase_invariance frame_power_normalization linear_fusion_increment sequential_score_reduction
2612.42402v1 uncertainty_aware_point_42402 covariance_transfer gram_nonzero_eigenvalue probing_power_bounds spectral_rank_certificate
2612.42367v1 lyapunov_based_world_42367 aoi_queue_bounds drift_bound failure_fraction rate_stable_reliability
"""),
    16: ("CODE", 3, """
2612.49052v1 information_freshness_energy_49052 age_truncation_bound bellman_sampling_threshold last_idle_condition renewal_approximation
2612.48546v1 equivalence_quantum_rank_48546 nonsingular_count_bound paired_graph_span reciprocal_multipliers span_radical_criterion
2612.48149v1 complete_classification_diameter_48 adjacent_block_counts cap_sign deficit_bounds three_local_bounds
2612.48003v1 universal_bandwidth_bounds_48003 common_information_dimension joint_partition_ceiling lrc_retired_read_bound mds_ordered_read_bound
2612.47856v1 optimal_geometric_orthogonal_47856 aperiodic_difference_criterion gdf_count_congruences gdf_order_43 quarter_weight_maximum
2612.47844v1 sharper_block_preserving_47844 block_moment_bound weighted_agreement_tail quarter_ball_bound greedy_separation
2612.47787v1 exponent_vector_polytopes_47787 prime_support reduced_divisor_ratio square_divisor_window unique_entry
2612.47641v1 order_optimal_bounds_47641 box_support entropy_light_columns ks_isolating_point ks_tail_transfer
2612.46678v1 lengths_binary_linear_46678 column_relation_uniqueness shifted_match_bound tail_difference_independence zero_padding_lcs
2612.46527v1 double_circulant_codes_46527 complement_gram fourier_recovery quartic_fifth_root reciprocal_pair_factor
2612.45820v1 distcert_certified_bounds_45820 certificate_descent fractional_packing irreducible_support sector_weight_duality
2612.45363v1 constructions_additive_non_45363 double_twist_kernel parity_moment_cancellation schur_coefficient_rigidity subfield_twist_zeros
2612.44914v1 optimal_list_sizes_44914 crossing_count local_list_bound rate_to_list_size weighted_cutoff
2612.44683v1 list_decoding_hyperderivative_44683 affine_match_count joint_slack_budget linear_radius_exact weighted_list_bound
2612.44576v1 permutation_equivalence_families_44 binary_square_positions product_congruences signed_ternary_digits zha_minus_overlap
2612.44436v1 optimality_criterion_equi_44436 class_collision gain_saturation shared_triple_obstruction six_deletions
"""),
    17: ("DSP", 13, """
2612.48871v1 random_batch_method_48871 diffusion_stability euler_stability noise_split uniform_error
2612.48506v1 dual_space_langevin_48506 dula_step_contraction dula_moment_bound map_bregman_bound scaled_burnin_bound
2612.48249v1 conditional_limit_theorems_48249 grid_event_bounds conditional_rate_gap block_mixture_tail qubit_threshold_sign
2612.47957v1 multi_threshold_sampling_47957 conditional_information_entry count_information_loss quantizer_right_margin scalar_crb_minimum
2612.47139v1 optimal_sampling_matrix_47139 leverage_split poisson_inclusion cur_reconstruction twelve_planes_quartic
2612.45338v1 order_optimal_recovery_45338 cell_noise coordinate_energy laguerre_energy zero_transcript
2612.44888v1 data_driven_incompressible_44888 cofactor_sq_bound exact_penalty nodal_penalty_dual pressure_projection
2612.44813v2 spectral_approximation_constrained_ cutoff_energy_window quartic_pressure_separation reduced_cost_bracket spectral_square_sum
2612.44048v1 discrete_data_assimilation_44048 energy_reset_bound fv_projection_split history_step restart_iteration
2612.43928v1 random_sampling_pir_43928 equalized_sampling_cost mds_recovery_tail simplex_strict_gain two_file_minimum
2612.43445v1 multiband_signal_reconstruction_434 alias_recovery block_error mismatch_energy stability_margin_bound
2612.42865v1 uniform_spectral_gaps_42865 centered_error_step error_history_bound gibbs_face_convexity lyapunov_gap_transfer
2612.42231v1 zero_error_relay_42231 pair_block_inverse single_change_collision sum_erasure_bijection tight_relay_factorization
2612.42147v1 learning_sparse_approximate_42147 energy_worst_case isotropic_commutator optimal_spectral_scale spai_column_gain
2612.42139v1 optimal_sampling_windows_42139 explicit_degree_condition fredholm_energy_gap prolate_coercivity quadratic_band_map
2612.40373v1 weak_error_estimates_40373 diagonal_trace_tail implicit_energy_bounds modal_euler_expansion resolvent_smoothing
"""),
    18: ("HWCTRL", 6, """
2612.49075v1 interface_control_prescribed_49075 arrhenius_linear_bound exterior_energy_rate fuel_rate_bound quadratic_rate_ratio
2612.48905v1 global_controllability_navier_48905 ball_minimum diagonal_moment_rank node_stress_bound oblique_tilt
2612.48647v1 guarantees_receding_horizon_48647 retry_cap_acceptance bellman_residual physical_oracle_bound eventual_action_optimality
2612.48639v1 scale_invariant_solutions_48639 determinant_pair_bound leverage_dispersion metric_row_scaling scalar_perturbation
2612.48500v1 stabilization_wave_equation_48500 affine_sign_selection boundary_velocity_coefficient energy_decay_transfer robust_boundary_dissipation
2612.48345v1 square_root_law_48345 gain_telescope mixture_row_kl span_pairing weighted_gain_information
2612.48236v1 multirate_observer_based_48236 periodic_observer_poles affine_interval_contraction sampled_error_envelope joint_radius_step
2612.48026v1 st_planner_reliable_48026 adaptive_duration_sign disk_section_cover layer_time_derivative safety_penalty_time_derivative
2612.47885v1 learning_restless_matchings_47885 bpm_price_residual policy_transfer prediction_error tv_expectation
2612.47760v1 modular_auditable_policy_47760 host_period_overrun locked_residual_energy normal_lock_iff scale_budget_iff
2612.47177v1 stochastic_control_without_47177 geometric_objective scalar_flat_lqr tracking_cost_lower_bound weighted_comparator
2612.47124v1 dynamic_programming_principle_47124 inverse_clock_modulus overshoot_value_transfer dpp_splicing_infimum hjb_jump_tail_bound
2612.47108v1 time_optimal_control_47108 adjoint_cancellation cure_rate_bound interval_absorption joint_vi_signs
2612.46968v1 exact_mirror_geometry_46968 bellman_decrease dual_lift_invariant gain_mass_recovery projected_gain_bound
2612.46706v1 reducing_expected_cost_46706 batch_gap_cancellation equal_progress_update rank_change_reversal restart_cost_series
2612.46625v1 optimal_output_regulation_46625 compatible_graph joint_correction_iff forcing_invariance mismatch_dynamics
"""),
    19: ("RL", 2, """
2612.49105v1 when_load_balancing_49105 binary_envelope even_slice_excess finite_construction_gap ranked_coefficient
2612.49041v1 recalibrated_routing_llm_49041 fbeta_ratio_stability buffered_oracle_bound refit_cutoff_bound weighted_regret_identity
2612.49037v1 anisotropic_gaussian_follow_49037 compatibility_gap local_norm_balance optimal_noise_scale seesaw_cdf_sum
2612.48989v1 best_both_worlds_48989 attainable_complexity self_bound_closure supported_calibration tsallis_conjugate
2612.48973v1 sublinear_regret_online_48973 branch_bias_gap gain_comparison one_step_backup stationary_policy_gap
2612.48563v1 risk_averse_counterfactual_48563 allocation_optimality calibration_quantile oracle_indicator_merger pairwise_risk_bound
2612.48532v1 diffusion_conditioned_qubo_48532 assignment_range_bound capacity_energy_gap capped_slack_coverage projected_ground_states
2612.48424v1 adaptive_random_forests_48424 challenger_transition finite_mixture_bet mdw_orthant_correction retention_loss_order
2612.48210v1 online_fair_division_48210 net_prediction_loss bet_share_and_potential two_side_threshold_budget frequency_rank_compensation
2612.47167v1 poisson_limits_bernoulli_47167 finite_net_sampling_error logistic_rate_limit poisson_ridge_curvature scaled_pseudo_regret
2612.47128v1 atlas_per_terminal_47128 bellman_skip_threshold load_survival_ratio macrodiversity_gain rule_price_response
2612.46695v1 sharp_bounds_high_46695 single_test_bound weighted_pair_identity first_test_average sharp_test_expectation
2612.46313v1 differentially_private_adaptive_463 gradient_sensitivity neyman_strong_convexity expanding_clip_distance transcript_ratio
2612.46123v1 online_learning_reliable_46123 cov_quadratic_bounds factor_seminorm reliability_gap sum_mean_radii
2612.45859v1 optimal_threshold_policy_45859 group_rate_rigidity group_threshold_exists pair_action_transfer residual_hinge_order
2612.45596v1 fixed_budget_target_45596 duel_first_crossing hard_index one_jump_cutoff rank_certificate
"""),
    20: ("DATA", 12, """
2612.49124v1 optimizing_differentially_private_4 budget_swap_gain inverse_variance_excess laplace_clip_factor scaled_risk_ratio
2612.47984v1 classical_quantum_streaming_47984 additive_hull_bound local_to_global_margin pairwise_four sampled_accuracy
2612.47858v1 adaptive_geometry_aware_47858 allocation_price_bound checkpoint_gap_bound shared_break_even tail_rounding_bound
2612.47137v1 ufedproto_unsupervised_prototype_47 01_prototype_forecast_bound 02_contrastive_loss_variation 03_one_round_deviation 04_objective_convergence
2612.47121v1 democratizing_ai_safety_47121 covariance_scatter_entry deployment_class_moments leave_rebuild sensitivity_sqrt_three
2612.46812v1 one_bf16_step_46812 applied_share_floor neighbor_variance_floor one_step_relative_gap stepzip_index_recovery
2612.46744v1 lower_bounds_memorization_46744 agreement_entropy gaussian_memorization pca_sign_error privacy_tail_bound
2612.46590v2 fastcsa_fast_compressed_46590 block_span_sum mix_log_budget sampled_psi_walk sparse_entropy_mono
2612.46192v1 tropics_tropical_geometry_46192 merge_prune_bound output_scale_residual rescaling_invariance zonotope_support
2612.45970v1 privacy_leakage_before_45970 horizon_threshold late_spectral_lower projection_vs_source weight_crossing_margin
2612.44604v1 one_test_is_44604 client_peak normalized_bound one_test worker_extremes
2612.44592v1 price_joint_differential_44592 binary_separation clipped_count elimination_accuracy hidden_selection
2612.44544v1 approximation_posterior_distributio class_density_ratio forward_f_optimality nested_tv_contraction uniform_ratio_moment
2612.44379v1 cloudsplat_distributional_contrasti covariance_eigenvalue_bounds signed_quantile_gap softplus_rank_swap violation_probability
2612.44335v1 hardness_private_release_44335 anchor_majority_charge graph_density_decoder group_privacy_path witness_recovery_finite
2612.44200v1 proper_sample_compression_44200 candidate_partition short_message_miss single_display_bound sparse_nonmodal_pattern
"""),
}
for wave, (prefix, first, group) in PAPER_WAVES.items():
    for number, line in enumerate(group.strip().splitlines(), 1):
        source, suffix, *names = line.split()
        key = f"M-{prefix}-{first + number - 1:02}"
        PAPER_SOURCES[key] = source
        DOMAIN_CARDS[key] = (f"paper_w{wave}_{number:02}_{suffix}",
                             {f"w{wave}p{number:02}_{name}" for name in names})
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
        self.assertEqual((schema["minItems"], schema["maxItems"]), (1085, 1085))
        self.assertEqual(len(entries), 1085)
        self.assertEqual({entry["name"] for entry in entries}, NAMES)
        self.assertEqual(len({entry["id"] for entry in entries}), 1085)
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
        self.assertEqual(len(methods), 295)
        self.assertEqual(len({card["id"] for card in methods}), 295)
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
                track = "track2_coding" if domain in coding or domain.startswith("paper_w16_") else "track3_mathlib2_bridge"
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

    def test_paper_cards_cite_the_matching_version_and_cover_twelve_waves(self):
        cards = {c["id"]: c for c in load("library.json")["methods"]}
        self.assertEqual(len(set(PAPER_SOURCES.values())), 192)
        self.assertEqual(len({s.split("v")[0] for s in PAPER_SOURCES.values()}), 192)
        self.assertEqual({key for key, (d, _) in DOMAIN_CARDS.items() if d.startswith("paper_")},
                         PAPER_SOURCES.keys())
        entries = load("certified_mathlib_lemmas.json")
        for offset in range(0, 192, 16):
            start = 317 + offset * 4
            wave = list(PAPER_SOURCES)[offset:offset + 16]
            expected = {name for key in wave for name in DOMAIN_CARDS[key][1]}
            self.assertEqual(len(expected), 64)
            self.assertEqual({r["name"] for r in entries[start:start + 64]}, expected)
            for key in wave:
                card = cards[key]
                self.assertEqual(card["source_arxiv"], PAPER_SOURCES[key])
                self.assertRegex(card["source_arxiv"], r"^[0-9]{4}\.[0-9]{4,5}v[1-9][0-9]*$")
                if offset >= 32:
                    for variant in card["proven_variants"]:
                        self.assertIn("arXiv:" + PAPER_SOURCES[key] + "；", variant["summary"])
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

        self.assertEqual((audit["audited"], audit["strict_ok"]), (960, 943))
        equiv = audit["non_vacuous_equiv"]
        self.assertEqual(equiv["checker"], "checkNonVacuousEquiv")
        self.assertEqual((equiv["submitted"], equiv["kernel_verified"], equiv["meta_passed"]),
                         (953, 953, 953))
        cohorts = audit["cohorts"]
        self.assertEqual([(c["waves"], c["audited"], c["strict_ok"], c["prose_discrepancies"])
                          for c in cohorts], [("Waves 1–6", 192, 185, 7), ("Waves 9–10", 128, 128, 0),
                                              ("Waves 11–15", 320, 314, 6), ("Waves 16–20", 320, 316, 4)])
        self.assertEqual([c["shards"] for c in cohorts], [8, 8, 20, 20])
        for key in ("audited", "strict_ok"):
            self.assertEqual(sum(c[key] for c in cohorts), audit[key])
        self.assertEqual(equiv["as_printed_passed"], 10)
        self.assertEqual(equiv["meta_passed"], audit["strict_ok"] + equiv["as_printed_passed"])
        for cohort in cohorts[2:]:
            self.assertEqual(cohort["prose_discrepancies"], cohort["submitted"] - cohort["strict_ok"])
            self.assertIn("checkNonVacuousEquiv", cohort["note"])
            self.assertIn("as_printed", cohort["note"])
        for key in ("submitted", "kernel_verified", "meta_passed"):
            self.assertEqual([c[key] for c in cohorts], [185, 128, 320, 320])
            self.assertEqual(sum(c[key] for c in cohorts), equiv[key])
        items = audit["as_printed"]
        self.assertEqual(len(items), audit["audited"] - audit["strict_ok"])
        self.assertCountEqual([r["name"] for r in items], [
            "pam_constellation_average_energy_identity", "iir_first_order_ar_bibo_stability_bound",
            "rayleigh_quotient_hermitian_bounds", "discrete_cramer_rao_variance_lower_bound",
            "fixed_priority_arbiter_onehot_grant_safety", "watchdog_timeout_bounded_recovery_fsm",
            "soft_thresholding_proximal_l1_optimality",
            "w13p12_bernoulli_likelihood_split",
            "w13p13_sampler_half_young",
            "w14p01_binary_entropy_majorant",
            "w15p09_margin_recovery",
            "w15p10_ris_phase_projection",
            "w15p12_branch_sensitivity",
            "w17p04_conditional_information_entry",
            "w18p06_mixture_row_kl",
            "w18p12_inverse_clock_modulus",
            "w20p04_04_objective_convergence",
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
