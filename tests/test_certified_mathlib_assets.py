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
    21: ("HW", 36, """
2612.49104v1 optimal_time_space_49104 fill_survival backward_attempt_bound quadratic_survival_cost fair_terminal_split
2612.49043v1 agam_alignment_gated_49043 adam_mass_mixture lion_signed_agreement sgd_sharp_radius stationarity_absorption
2612.48992v1 simple_message_passing_48992 threshold_trajectory matching_invariants ordered_zero_propagation async_box_convergence
2612.48966v1 testing_estimating_maximum_48966 damped_influence_error group_flip_bounds low_degree_retention stability_shift
2612.48814v1 sampling_directed_eulerian_48814 dyadic_bias fiber_event_bias pair_mass_floor switch_count_spread
2612.48690v1 simple_polynomial_time_48690 circuit_incoming_exchange oracle_call_bound reachable_bin_overflow rejection_budget
2612.48637v1 arterial_practical_complete_48637 delivery_move_bound crossing_time_bound reachability_budget first_arrival_preserved
2612.47449v1 finite_time_analysis_47449 bounded_potential consensus_contraction sqrt_steps tangent_variance
2612.47091v1 sublinear_worst_case_47091 bidirectional_stretch portal_pruning_bound radial_cut_witness radial_pivot_bound
2612.47054v1 log_log_time_47054 column_coherence restricted_rt_bound walk_balance weighted_neighborhood
2612.47002v1 one_tree_all_47002 child_log_remainder diamond_disagreement diamond_scale_sum local_charge
2612.46398v1 prescribed_time_constrained_46398 balanced_dissipation feasible_correction lyapunov_disagreement prescribed_gain
2612.45897v1 minimum_degree_orderings_45897 degree_drop first_crossing greedy_intervals step_cost
2612.45609v1 convergence_divergence_single_45609 policy_mode_threshold region_value_growth scalar_riccati_fixed_point weighted_error_decay
2612.45336v2 mean_field_feedback_45336 combined_coercivity local_block_contraction stopped_rms_decay robust_exit_tail
2612.44551v1 resolving_disjoint_path_44551 subcube_merge tree_load_bound middle_gap_bound crossing_savings
"""),
    22: ("MIXPREC", 22, """
2612.30104v1 online_graph_classification_30104 exact_precision_transport stale_ucb_regret margin_stability clipped_information
2612.33980v1 when_does_round_33980 conditional_recovery_floor interpolant_critical_root pareto_from_spectral_bounds weighted_scale_minimum
2612.29612v1 action_coordinate_world_29612 action_fiber radial_anchor greedy_step tolerance_time
2612.29311v1 readam_reformulating_adam_29311 drift_decomposition normalized_second_drift scale_update_equivalence stochastic_rounding
2612.27957v2 how_deep_should_27957 bernoulli_kl_bound opposing_gain_bound plugin_loss_bound split_score_error
2612.26595v1 alignment_modulo_prompt_26595 anchor_risk_split binomial_inverse_count copeland_error_count logistic_tie_floor
2612.26563v1 sixteen_point_quantizers_26563 integrated_dual_bound equal_norm_error_gap quadratic_box_bound cross_pair_mode
2612.29907v1 bounding_illusion_formal_29907 path_local_homophily reciprocal_degree_mean closed_ball_inflation weighted_inflation_bound
2612.43161v1 bitallot_output_aware_43161 calibration_output_loss compensation_loss_gap marginal_gain_nonneg transfer_rounding_minimum
2612.24073v2 how_feedback_granularity_24073 balanced_ap_excess count_swap report_moment_gap validation_pair_loss
2612.23967v2 online_inverse_linear_23967 deletion_allowance io_read_error proxy_shrink record_variance
2612.23758v1 beyond_local_reconstruction_23758 hybrid_interactions mixed_site_nonseparability finite_horizon_drift weighted_transition_bound
2612.22215v1 round_complexity_exact_22215 group_touch_probability corner_cost_bound distorted_race_sum quantized_softmax_box
2612.21837v1 twenty_questions_small_21837 block_log_bound block_one_bit kraft_tail sorted_level_cost
2612.21447v1 precision_complexity_algebraic_2144 box_nested_bound decoder_dual_bound mask_variance two_product_cost
2612.21363v1 how_many_bits_21363 grid_moment_bound rank_one_moment_step scalar_cone_invariance strict_packing_injective
"""),
    23: ("SUBSP", 14, """
2612.32976v1 tensor_train_rank_32976 cosine_network_rank fourier_grid_budget heat_multiplier_bound pathwise_norm_bound
2612.31788v1 tenparse_learning_guided_31788 capacity_rank certificate_chain discretization_ranks storage_growth
2612.31702v1 block_schwarz_methods_31702 bas_overlap_mode bras_interface_rank hermitian_preconditioning multiplicative_sweep_rank
2612.31652v1 certk_distributed_certified_31652 relu_key_scale quorum_rank_bound short_list_certificate quorum_byte_crossover
2612.30958v1 computing_action_matrix_30958 arnoldi_polynomial_transfer krylov_quasioptimality lanczos_gauss_moments rational_arnoldi_exactness
2612.29616v1 parallel_factored_adi_29616 cross_ratio energy_sweep nonnormal_sweep shift_rank_cap
2612.29053v1 nepo_matrix_free_29053 bpx_strict_descent corner_strict_positivity normalized_block_root seam_diagonal_entry
2612.27203v1 constant_factor_approximation_27203 balanced_child_partition capped_star_cover local_pruning_loss sparse_degree_guarantee
2612.27091v1 rectangular_wise_matrix_27091 bucket_correction isolation_halving sparse_listing_exponent window_weight_filter
2612.26707v1 induced_packing_treewidth_26707 loom_bag_packing separated_pair_bound path_log_progress pair_potential_drop
2612.26609v1 pd_next_reconciling_26609 capacity_inversion concurrency_loss eviction_overload roofline_amortization
2612.26606v1 matrix_based_information_26606 binary_error_transition drift_tail_bound overcrowding_forces_error potential_sqrt_bounds
2612.27297v1 mixed_pressure_displacement_27297 checkerboard_ordering raw_power_ordering rhie_chow_variance spectral_crossover
2612.26564v1 functional_tensor_solver_26564 grid_interpolation_rms leverage_product sketch_quasi_optimality solution_error_transfer
2612.26245v1 dynamical_low_rank_26245 interpolatory_defect quasioptimal_truncation two_correction_divergence perk_error_accumulation
2612.25912v1 retroinferv2_faster_more_25912 centroid_mass_lower_bound diagonal_log_shift quadratic_mass_residual split_softmax_merge
"""),
    24: ("HW", 52, """
2612.48021v1 closed_loop_routing_48021 overlap_crossover cp_route_price_tradeoff revisit_survivor_ratio value_victim_order
2612.45381v1 theory_collective_communications_45 disjoint_receiving_bound eulerian_cut_balance gpu_bandwidth_shards reshard_price_bound
2612.44469v1 obscura_reshaping_moe_44469 budget_mono margin_iff planner_half_gap rail_trace_iff
2612.43476v1 convexity_law_prefix_43476 batch_clock_drift closure_cost_bound phase_ratio_lower_bound uniform_eviction_reversal
2612.43473v1 shallow_recompute_deep_43473 capped_telescope deep_suffix_savings overlap_candidates ski_rental_bound
2612.41375v2 compressed_planning_place_41375 adjacent_phase_log_bound mandatory_destination_writes reuse_slice_accounting scaled_batch_count
2612.40826v2 panpipe_generalized_sequence_40826 backward_slot_bound box_budget_lower_bound exact_pass_split reachable_interval_step
2612.40597v1 how_much_initial_40597 rt_partition_entropy scaled_row_bound scaled_transfer_sum uniform_harmonic_iff_lcm
2612.40270v1 casco_communication_aware_40270 capped_fill_cost cz_control_flip rewrite_phase_chain score_step_bound
2612.38356v1 atrium_oracle_level_38356 partition_overflow session_hit_scaling capacity_cliff prefill_throughput
2612.35948v1 dynamic_programming_approach_35948 capped_leaf_minimum parallel_split_minimum scenario_two_minimum serial_split_minimum
2612.35933v1 duet_harmonizing_compute_35933 bandwidth_floor_interval kv_search_budget pipeline_speedup uniform_row_utilization
2612.34147v1 simple_frac_2m_34147 johnson_pair grm_load_balance critical_shop_bounds makespan_guarantee
2612.33606v1 improved_work_span_33606 split_palette_budget recursive_path_sum edge_work_charging batch_reciprocal_schedule
2612.31001v1 performance_memory_aware_31001 gemm_scratch_budget halo_tile_partition intensity_channel_growth oslo_gemm_equivalence
2612.29390v2 prefix_cache_thrashing_29390 backlog_growth entrant_room mass_miss work_savings
"""),
    25: ("AUDIT", 22, """
2612.45877v1 multimodal_machine_learning_45877 affine_range local_spline_error polarization_error tensor_atom_error
2612.45743v1 keronet_rethinking_cross_45743 smoothed_log_softmax open_simplex_error uniform_sensor_bound readout_error
2612.45481v1 parsimonious_bounded_spectrum_45481 bond_quantization directional_score_bound spectral_energy_snr support_and_degree
2612.45238v1 reinforcement_learning_diffusion_45 gibbs_variational_identity score_function_derivative theta_centered_gradient weight_first_order
2612.45123v1 sampling_antiferromagnetic_potts_45 bp_probability_floor cavity_vertex_bound potential_half_contraction window_kl_gap
2612.44938v1 mery_generative_adversarial_44938 conditional_discriminator_pasting emery_loss_comparison normalized_moment_bound singular_residual_variation
2612.44881v1 paces_probabilistic_amortized_44881 discrete_stability mean_policy_bridge mse_collapse regularized_energy_bound
2612.44819v1 magpiebridge_multi_topology_44819 bank_weight_bounds consensus_jump ptm_loss_threshold supply_ceiling
2612.44796v1 does_noise_hide_44796 noise_coordinates parity_collision_null position_attention_witness residual_singleton
2612.44736v1 testing_rates_rotary_44736 attention_key_jump frequency_sqrt_floor shared_representative_deficit two_head_residual
2612.44225v1 spectral_shortcut_trap_44225 channel_mse_minimum rank_one_crossover strict_spectral_transfer uniform_floor_allocation
2612.44162v1 oracle_efficient_first_44162 play_normalizer importance_moments terminal_stall_regret phase_budget_balance
2612.43994v1 reducing_count_error_43994 bernoulli_replacement binary_block_variance calibration_tv_floor shared_clock_gain
2612.43877v1 ispo_correcting_policy_43877 policy_source_centering local_source_square_bound local_shift_unrolled discrete_second_order
2612.43498v1 learning_sample_generative_43498 exact_backward_mode minimax_learning_rate one_layer_score_flow two_layer_logistic_flow
2612.43481v1 off_support_geometry_43481 cavity_rate_bound midpoint_odds_window posterior_support_moment self_stein_multiplier
"""),
    26: ("COMM", 37, """
2612.41883v1 fluid_spatiotemporal_stochastic_418 activation_rate budget_transfer_gain interaction_oscillation regional_coverage_balance
2612.41650v1 formation_optimization_mimo_41650 array_phase_cancellation channel_orthogonality mrt_gain_attainment relaxed_sum_capacity
2612.41382v1 optimizing_multiple_bd_41382 ldt_rate_bound qt_optimum reciprocity_expansion sparsity_support
2612.41337v1 joint_detection_localization_41337 glrt_nested_gain maprt_quadratic_maximum maprt_schur_reduction schur_score_derivative
2612.40930v1 joint_detection_3d_40930 cau_gram_rank cau_hover_absorption cau_residual_dimension doppler_sensitivity
2612.40553v1 maximum_interference_degree_40553 batch_duration_bound pair_neighbor_count radial_projection shared_pair_admission
2612.40086v1 information_theoretic_perspective_4 aging_error diversity_scalar efficiency_threshold nuisance_order
2612.39978v1 degree_scaling_near_39978 bec_stability_gap bsc_defect_gain check_power_bounds parity_mean_bound
2612.39347v1 afdm_aircomp_accurate_39347 blu_spectral_bound diagonal_whitening lmmse_strict_gain peak_search_stop
2612.39148v1 wait_or_sync_39148 exponent_zero_threshold fixed_alphabet_ceiling integer_intersection small_set_divergence
2612.39018v1 dual_cluster_architecture_39018 cluster_log_gain moment_accuracy_law rank_one_peb sync_weight_ceiling
2612.38972v1 two_way_transport_38972 dual_weights potential_average transport_cancellation trial_saving
2612.38847v1 transformer_based_rl_38847 normalized_pmmse_energy oru_fractional_power_cap se_threshold_iff sinr_qos_balance
2612.38444v1 time_solution_analysis_38444 noise_fidelity_threshold dense_cost_error_bound decoding_time_floor greedy_speedup_threshold
2612.37558v1 function_correcting_codes_37558 error_sets_disjoint systematic_parity_or refined_pairwise_bound three_weight_redundancy
2612.36958v1 read_grouping_capacity_36958 average_equality fixed_read_gain two_point_allocation weighted_gain_bound
"""),
    27: ("COMM", 53, """
2612.43946v1 distributed_joint_channel_43946 bit_reflection fisher_kernel projection_energy zero_forcing_fixed_point
2612.43318v1 joint_integer_ambiguity_43318 affine_scalar_profile cycle_gauge_iff diagonal_dual_bound permutation_phase_alias
2612.42472v1 pinching_antenna_system_42472 outage_event power_threshold quartic_scaling squared_separation_minimax
2612.42226v1 parameter_decoupled_sbl_42226 auxiliary_quadratic_bound coordinate_minimum log_tangent mm_descent_limit
2612.42051v1 maximum_ratio_transmission_42051 circle_mrt_feasibility joint_mrt_tangents phase_efficiency_bounds two_mrt_loss
2612.41050v1 generalized_pinching_antenna_41050 ss_adjacent_snr ss_extreme_index sm_separable_ascent sm_relative_gap
2612.40300v1 rank_one_structured_40300 diagonal_lift_recovery empirical_factor_diagonal frame_jacobian_centering geometry_gram_positive
2612.38779v1 computationally_efficient_optimal_3 binary_cutoff_comparison grid_stopping_rule strr_fisher_information strr_reward_bound
2612.39300v1 harnessing_polarization_aware_39300 dynamic_scaling_caps mm_power_minorant sca_value_convergence spacing_inner_bound
2612.34672v1 cloud_aware_ris_34672 backhaul_surplus_realization qos_power_threshold rf_gain_dominance rf_rate_concavity
2612.34097v1 pinching_antenna_integrated_34097 pa_gain_majorant pa_weighted_minimum rate_tangent_lower sinr_tangent_lower
2612.33994v1 lumen_learned_uncertainty_33994 efim_cross_cancellation efim_projected_energy tangent_gls_covariance constrained_peb_trace
2612.33440v1 excess_estimation_error_33440 eer_risk_concavity fine_cell_cover log_success_remainder moment_order_witness
2612.32941v1 antenna_position_optimization_32941 grid_count_strict learning_stage_exists movement_budget optimal_arm_survives
2612.31637v1 tensor_based_parametric_31637 kruskal_frame_threshold planar_mirror_phase received_pilot_cp_entry twist_nonplanar
2612.31110v1 semi_blind_channel_31110 diagonal_gram_pair fast_axis_ambiguity pilot_anchored_uniqueness sounding_rank_bound
"""),
    28: ("ISAC", 23, """
2612.34605v1 algebraic_expander_codes_34605 column_intersection_dimension binomial_rate_bound special_direction_support permuted_weight_bound
2612.33996v1 efficient_rank_recovery_33996 admm_entry_minimum atomic_masked_trace conditional_recovery_bound masked_error_equality
2612.33948v1 near_oracle_crb_33948 hermitian_inverse_pair magnitude_trace_bound minimax_symmetrization two_target_phase_max
2612.33212v1 multimodal_information_based_33212 block_denoiser_square doppler_pilot_equivalence fcg_measurement_mean pmi_diagonal_optimum
2612.30676v2 diversity_multiplexing_sensing_3067 adjacent_slope_order greedy_segment_optimality matching_decrease scalar_outage_minimum
2612.30039v1 flexible_continuous_aperture_30039 balanced_maximin matched_receive_current pareto_sensing_strict transmit_gram_identities
2612.29926v1 optimal_locally_repairable_29926 si_block_zero_iff si_distance_sandwich sii_block_zero_iff sii_single_fiber
2612.29674v1 living_off_grid_29674 gain_mass_bound patch_gauge_l1 patch_witness_bound spherical_dual_transfer
2612.29396v1 local_statistical_adaptation_29396 empirical_score hellinger_floor poisson_curvature poisson_kernel_tail
2612.28202v2 diversity_multiplexing_mimo_28202 outage_slope_order haar_vertex_minimum expurgated_node_dominance sdmt_cost_split
2612.28090v1 structure_complexity_optimal_28090 chi_square_shrink column_ratio_bound halfspace_rule staircase_centering
2612.27306v1 performance_analysis_multi_27306 annular_interference_integral direct_pair_lower_bound fim_pair_determinant mean_fim_lower_bound
2612.26277v1 scaleuwb_ultra_wideband_26277 huber_variance_band median_bias_band network_rms_gauge seed_triangle
2612.25947v1 parity_check_constructions_25947 group_rank_exponent local_product_dimension single_check_rounding subspace_count_converse
2612.25939v1 optimal_codes_rank_25939 forced_subcode dual_deficit residue_packing semilinear_generator
2612.24006v1 delay_doppler_aware_24006 comb_delay_phase delay_film_annealing frozen_vp_moments nn_radicand_bounds
"""),
    29: ("CODE", 19, """
2612.41699v1 bounded_distance_decoding_41699 locator_moment_recurrence even_list_bound tail_boundary support_incidence_bound
2612.41486v1 polychromatic_blow_ups_41486 simplex_quotient two_sided_blowup polychromatic_shell crt_axial_wedge
2612.41270v1 exact_storage_repair_41270 averaged_deletion cancellation_weight rank_induction_step segment_bound
2612.41165v1 exact_bit_level_41165 chord_savings rotation_avoidance rs32_anchor_floor target_bijection
2612.41117v1 optimal_rank_metric_41117 message_cut_dimension rank_distance_attainment short_orbit_sum exceptional_class_fraction
2612.41005v1 lower_bound_length_41005 dual_kernel_bound logical_cleaning pivot_correction redundancy_length
2612.40561v1 exact_distance_gaps_40561 coset_restriction griesmer_digit_sum hull_parity_bound swap_kernel
2612.40443v1 binary_self_dual_40443 trace_length_gap shortened_threshold even_product_threshold odd_product_threshold
2612.40386v1 belief_matching_pauli_40386 class_weight edge_merge extrinsic_message factor_support
2612.40077v1 modular_design_sparse_40077 pairing_crt pattern_avoidance repetition_distance twofold_dimensions
2612.40001v1 pareto_80_20_40001 anchor_excess_bound earliest_block_transition p4_cutoff_identity weighted_seam_bound
2612.39460v1 when_image_optimal_39460 photon_loss precision_ratio projection_gap threshold_code
2612.39411v1 binary_self_dual_39411 plotkin_dual_membership seed_no_opposite second_cubic_bound third_path_bound
2612.39280v1 unbounded_characteristic_gap_39280 digit_lift forest_degree_drop four_cycle_bound secant_moment_bound
2612.38424v1 pareto_optimal_frozen_38424 ml_score_recursion pareto_score_coverage frozen_dominance_zero information_dominance_peak
2612.37222v1 minimum_length_permutation_37222 disk_profile_comparison hamming_ratio_bound lloyd_origin_optimality sector_trace_identity
"""),
    30: ("CODE", 35, """
2612.47942v1 retempo_deadline_aware_47942 scan_cost_mono prefill_completion deadline_demand admission_pruning
2612.47389v1 interconnect_studio_unified_47389 bisection_rayleigh fault_orbit_values hamiltonian_cycle_packing single_fault_trail_count
2612.45690v1 machine_checked_lower_45690 byzantine_half_threshold fano_arithmetic_bound private_chain_capacity quantized_packing_bound
2612.44504v2 storage_cost_delayed_44504 binary_entropy_dual chernoff_shift component_exp_sandwich column_collision_bound
2612.44344v1 network_coding_capacity_44344 butterfly_cut_saturation odd_matching_budget structural_reduction two_path_rate_bound
2612.44257v1 performance_analysis_fas_44257 near_sic_max_threshold far_outage_all_ports iid_rayleigh_tail_bounds far_rate_ceiling_gap
2612.44030v1 addressable_transversal_gates_44030 even_fiber_bound face_cancellation simplex_weight xor_polarization
2612.43976v1 differentially_private_fully_43976 centroid_decomposition clipped_weight_error noisy_summary_transfer scalar_self_certificate
2612.43920v1 sqrt_log_log_43920 width_shared_budget grid_radius_sum grid_cut_sum grid_gap_bounds
2612.43592v1 reflexive_partition_approach_43592 block_character_balance dual_gap_and_intersections homogeneous_weight_arithmetic weight_ratio_thresholds
2612.43527v1 exact_alphabet_threshold_43527 concatenation_margin coordinate_maximum lower_score_polynomial upper_score_polynomial
2612.43266v2 joint_coding_masked_43266 queue_interval_bound mixture_kl_split interval_dual_slack gap_threshold_optimum
2612.42922v1 ching_table_as_42922 dyadic_dependencies char_two_support_bound net_weight_identity small_spectrum_weight
2612.42895v1 coding_interpretation_em_42895 bits_back_kl generalized_em_monotone gibbs_eq_iff kraft_entropy_bound
2612.42440v1 duality_can_increase_42440 common_view greedy_rows mmrv_gap rank_stability
2612.42328v1 distributed_stochastic_gradient_423 average_tracking lyapunov_weights gradient_sum accumulated_error
"""),
    31: ("DSP", 29, """
2612.39226v1 asymptotic_recovery_enriched_39226 ar_tail_split fourier_tail_energy galerkin_rate_bounds projected_residual
2612.37095v1 shamir_secret_sharing_37095 max_sd_triangle tensor_support_decay conditional_tensor_bound many_error_sum
2612.36626v1 random_multi_layer_36626 bernstein_budget multilayer_injective three_layer_success weighted_gram_moments
2612.35920v1 algebraic_flux_correction_35920 caas_mass_bounds_optimality hyb_upper_bound r1_affine_reproduction r1_nested_bounds
2612.34641v1 non_reconstruction_every_34641 implication_nine_margins nand_cyclic_contraction nand_rank_one_threshold nand_rank_two_obstruction
2612.28326v2 recovery_iterated_antiderivatives_2 beam_sensor_bounds mixed_row_error modal_decay sixfold_projection
2612.34168v1 unified_wavelet_based_34168 bvd_error_reversal detail_polynomial_moments peano_five_nonpositive smooth_mr_nonactivation
2612.34136v1 simultaneous_measurement_non_34136 anchored_gram_recovery error_entry_trace pmp_weighted_expansion psd_error_completion
2612.33777v1 compressed_kv_cache_33777 delay_strict eviction_strict feasible_split_optimal tolerance_split_order
2612.33677v1 sharp_partial_recovery_33677 diagonal_repair_zero good_pair_floor harmonic_cutoff weighted_mass_error
2612.31349v4 how_measurement_timing_31349 m_two_point_moments n_curvature_floor n_optimal_chord_scale o_pulse_jump_maximizers
2612.30795v1 recovery_guarantees_koopman_30795 decoupled_width_selection interaction_degree_count sampling_projection_optimality two_space_edmd_bound
2612.30440v1 parallel_composition_quantum_30440 binary_event_bound depolarizing_profile global_composition witness_probabilities
2612.30306v1 optimal_sampling_recovery_30306 refinement_window freud_node_comparison partition_square_error unsampled_rectangles
2612.29978v1 exact_stabilizer_lengths_29978 css_phase_cancellation cyclic_weight_bound distance_penalty encoder_cost_bound
2612.28969v1 globally_convergent_eit_28969 bracket_distance cut_separation gap_convergence spectral_residual
"""),
    32: ("DSP", 45, """
2612.48621v1 enhancing_eigenvalue_approximation_ linear_symbol_strict_mono penalty_cancellation tensor_eigenpair two_dimensional_remainder
2612.47163v1 exact_optimal_inference_47163 bartlett_lower_bound congruence_statistic dual_density_threshold hdr_volume
2612.49006v1 minimax_wasserstein_rates_49006 common_plan_cost gaussian_collision_gap quadratic_testing_bound two_node_moment_rank
2612.45183v1 when_does_covariance_45183 equal_spike_cost signed_cancellation tail_gap_bound upper_rank_count
2612.46962v1 first_order_propagation_46962 galerkin_basis_change graph_chart_recovery projected_shift symmetric_lift
2612.43356v1 convergence_hp_version_43356 dg_best_approximation conforming_duality_gain eigenfunction_transfer cluster_quadratic_bound
2612.42897v1 deflated_krylov_subspace_42897 coarse_projector deflated_recovery energy_kernel fcg_equivalence
2612.42841v1 long_run_covariance_42841 bartlett_window_bound correction_cancellation crossover_order quadratic_boundary
2612.42617v1 high_dimensional_prediction_42617 critical_noise_head effective_dimension_bounds prediction_risk_split tikhonov_noise_floor
2612.41558v1 covariance_estimation_spatial_41558 count_factorial_square pair_collision_load residual_score_change spatial_square_envelope
2612.41330v1 dominant_eigenvectors_toeplitz_4133 notch_peak_bound baseband_difference_energy sine_taper_loss toeplitz_reversal_modes
2612.40205v1 nonlinear_eigenvalue_methods_40205 cue_stationary_kernel gel_profile_max positive_level_kernel quadratic_pencil_lift
2612.39230v1 sharper_lower_bounds_39230 cr_cover_closure gram_box_domination height_lower_bound projection_improvement
2612.39089v1 fast_provable_spectral_39089 local_loss_bounds gradient_alignment projected_contraction geometric_recovery
2612.38936v1 subcell_limiting_strategies_38936 cg_last_flux euler_bar_identity minmax_interface positive_density_step
2612.37746v1 sample_rates_covariance_37746 band_bias gaussian_kl_window plunge_cutoff sdw_risk_reduction
"""),
    33: ("GSP", 3, """
2612.47656v1 one_slot_delayed_47656 clique_no_blocker notice_replay_bound one_bit_envelope two_bit_calibration
2612.46091v1 structural_neglect_matters_46091 centered_alignment_bound ema_drift_budget finite_log_loss_minimum softmax_variance_floor
2612.45764v1 rethinking_progress_attribute_45764 first_reach_row layer_expansion path_mass_pos recovery_error
2612.45068v1 fast_joint_graph_45068 edge_operator_bound ipdca_descent l1_limit_spectrum mcp_extra_edge_zero
2612.44607v1 approximate_graph_networks_44607 probe_bounds feature_threshold two_level_margin finite_validation
2612.42836v2 when_every_bank_42836 common_shift_iff entropy_covariance ordered_mass softmax_tv
2612.42739v1 multi_source_transfer_42739 buffer_clipping dropout_profile effective_sample_half huber_coordinate
2612.41712v1 generalist_policy_server_41712 one_server_comparison one_server_expectation pairwise_dispatch_bound local_argmax_loss
2612.41004v1 efficient_filtering_selection_41004 bad_kept_control conformity_gap crc_rank topk_coverage
2612.39367v1 cluster_structure_predicts_39367 bayes_prior_reweighting fewshot_margin_bound prior_dominance prior_estimation_bound
2612.38786v1 structure_preserving_graph_38786 chebyshev_gain_floor coi_trapezoid defensive_second_moment union_survival_factor
2612.38512v1 fedsalto_two_sided_38512 ce_frobenius clipped_aggregate_shift disjoint_batch_orthogonality group_mass_shift
2612.38401v1 exact_recovery_geometric_38401 clique_extrema cross_profile profile_inverse vacancy_minimum
2612.37971v1 source_alignment_or_37971 angle_fraction_peak no_info_profile_peak regret_frontier report_optimum
2612.37281v1 organic_bo_learning_37281 bootstrap_zero_margin cycle_contrast edge_gate_iff graph_prior_range
2612.36889v1 separating_online_private_36889 conditional_pair_bounds disjoint_vote_bound one_example_prediction private_test_error
"""),
    34: ("HWCTRL", 22, """
2612.48558v1 can_optimizer_correct_48558 decision_change_bound exact_replay_iff forecast_sign_and_action minimum_schedule_distance
2612.46989v1 safe_policy_improvement_46989 path_separation switch_minimizers barycentric_transfer finite_sweep_bound
2612.44045v1 uncertainty_aware_learning_44045 covariance_psd filtered_speed_bounds cbf_corridor_invariance clf_slack_elimination
2612.44017v1 whole_body_safety_44017 containment_sign mismatch_margin reciprocal_hocbf split_feasibility
2612.42246v1 safe_power_duration_42246 thermal_weights two_zone_handover_gap segment_budget quadratic_single_schedule
2612.41818v1 contractive_transformers_three_4181 conformal_rank_fraction discounted_residual_bound metric_envelope_coverage position_joint_coverage
2612.41560v1 zonotope_trees_robust_41560 deflation_inclusion feedback_soundness radius_comparison robust_successor
2612.40849v1 closed_loop_decision_40849 auxiliary_energy_sandwich dispatch_value_bounds no_export_guard overlap_exclusion
2612.40079v1 pip_revisited_online_40079 sos_knot_drift sos_funnel_nesting projected_handoff funnel_path_safety
2612.39879v1 numerical_integration_geodesic_3987 circle_euler_acceleration circle_log_interpolation curve_two_edge_error surface_lumped_mass
2612.39465v1 rethinking_terminal_conditions_3946 bellman_horizon_propagation feasible_descent_iff_infima terminal_law_of_attainment warm_sequence_cost_budget
2612.38757v1 reachability_based_approximation_38 migration_zero_iff rest_residual return_hull_invariant verification_budget
2612.38341v1 bayesian_mpc_two_38341 posterior_objective_bound global_oracle_regret local_optimizer_deviation scenario_error_split
2612.37891v1 multimodal_context_understanding_37 advantage_reweighting batch_clip_comparison clip_by_advantage_sign headway_penalty_budget
2612.36739v1 barrier_strategies_discounted_36739 discounted_secant ergodic_splice kappa_derivative q_derivative
2612.36621v1 learning_symbolic_control_36621 sampled_barrier_signs hocbf_level_chain inflated_cover_eq sparse_input_margin
"""),
    35: ("HWCTRL", 38, """
2612.42927v1 differentiable_bounded_feedback_429 damping_remainder feedback_decrease pendulum_gain_threshold saturated_minimum
2612.42793v1 analysis_numerical_approximation_42 affine_regret_dichotomy discrete_quadratic_gap low_regret_maximum projector_strong_stability
2612.42738v1 rest_rest_control_42738 hessian_det_lower jump_energy_range length_chord passage_saturation
2612.42713v1 hybrid_physics_informed_42713 first_variation_costates hje_target_shift lq_control_minimum remaining_cost
2612.42710v1 multilevel_time_neural_42710 inexact_richardson_bound euler_modal_smoothing levelwise_error_budget euler_step_threshold
2612.42447v1 learning_controllers_certified_4244 box_cover_certificate core_ellipsoid_bound hjb_greedy_decrease taylor_product_radius
2612.42042v1 dynamic_programming_hamilton_42042 control_sup_split dpp_finite_branches jump_contact_bound jump_penalty_bound
2612.41600v1 lyapevolve_recursive_llm_41600 dt_sublevel_convergence hybrid_jump_chain periodic_pair_flow periodic_pair_switch
2612.41512v1 trajectory_control_optimization_415 lifted_cost_expansion augmented_hessian_pos affine_qp_strict_convexity soft_qp_feasible_iff
2612.41403v2 multivariable_post_training_41403 balanced_disk_factorization diagonal_hard_iqc finite_horizon_dissipation inherited_margin_bounds
2612.41255v1 finite_identification_pdhg_41255 degenerate_tail derivative_majorant eliminate_step slack_identification
2612.40657v1 mean_field_feedback_40657 frozen_energy_decay normalized_zero_flux projected_cost_bound strict_lyapunov_decay
2612.40419v1 null_controllability_one_40419 parameter_interpolation bulk_absorption forward_duality_recovery backward_weighted_difference
2612.40236v1 policy_iteration_convergence_40236 async_gain_limit entropy_bounds first_hit_barrier gibbs_gap
2612.40023v1 two_channel_extremum_40023 corrected_filter_cancellation semicircle_target_residual frequency_margin practical_error_budget
2612.39913v1 mcmc_guided_remasking_39913 entropy_rate_balance first_order_score fresh_sweep_invariance two_site_staleness
"""),
    36: ("HW", 68, """
2612.48269v1 approximation_threshold_moldable_48 chain_charge many_machine_ratio proposal_window strict_schedule_gap
2612.47190v1 achieving_fairness_hard_47190 column_mean_bound initial_floor_loss matching_capacity degree_potential
2612.46326v1 optimal_cyclic_patrols_46326 later_visit path_horizon revisit_duration window_criterion
2612.46012v1 asymptotically_tight_approximabilit active_level_capacity batch_load_bound mixed_edge_slots readout_order
2612.45242v1 hold_up_freshness_45242 full_target_contract rare_rescue_polling renewal_cycle_bound source_only_aoi
2612.44681v1 nonclairvoyant_polytope_scheduling_ cpa_income framework_ratio outside_option tight_union
2612.44460v1 cayleytopo_deadline_aware_44460 deadline_factor isolation_jensen polar_slot_mean reliability_bound
2612.42845v1 faster_approximation_schemes_42845 dense_grid_cover filtered_load_error omitted_work_recovery rounded_work_bounds
2612.42628v1 adaptive_frequency_trajectory_42628 actual_speed_bound branch_speed_comparison feasibility_preservation cost_termination
2612.41787v1 retained_decaying_demand_41787 darc_equalization profile_witness_bound spine_ratio_bound two_stage_frontier
2612.40188v1 beyond_acyclic_dependencies_40188 closed_walk_residual cycle_weighted_bound fractional_cycle_family forest_delay_bound
2612.39929v1 revisiting_branch_cut_39929 degree_normalization pricing_lower_bound ng_dominance lsec_entry_count
2612.39441v1 constructive_solution_iglehart_3944 erlang_grid_mse erlang_triangular_vanishing gm1_first_moment workload_moment_sandwich
2612.39076v1 deterministic_nonclairvoyant_flow_3 release_clock_rate new_job_witness suffix_after_omission stream_flow_floor
2612.43210v1 harnessing_randomization_learning_4 completion_growth empirical_excess exponential_tail_sign overprediction_bound
2612.36838v1 tight_competitive_ratios_36838 conflict_wait credit_service ledger_ratio train_ratio
"""),
    37: ("RL", 18, """
2612.44108v1 universal_designs_optimal_44108 capped_convex_sum domain_deficit_bounds posterior_telescoping two_point_overlap
2612.43546v1 quantum_heavy_tailed_43546 elimination_gap ray_oracle_distance support_query_cap uniform_prediction
2612.43504v1 price_last_place_43504 five_gap_pinning four_pair_pinning mass_balance_window outer_deviations
2612.43424v1 efx_allocations_exist_43424 favorite_round token_trim_bound cover_length flexible_surplus
2612.43413v1 relative_weight_allocation_43413 normalized_comparison chamber_pullback_component attention_binomial_bound gaussian_affine_weights
2612.43351v1 multi_objective_dueling_43351 certificate_bracket hard_family_kl resolution_complete single_fact_separation
2612.43348v1 sla_ucb_retargetable_43348 scalar_feedback_pair full_rank_identifiability certification_sandwich retargetable_regret
2612.43065v1 structured_variational_message_4306 action_precision_gain affine_natural_gap centered_quadratic_moment linear_response_schur
2612.43063v1 adaptive_diversity_based_43063 fixed_mean_error gain_ratio neyman_optimum sequential_bounds
2612.42896v1 approximate_aps_allocations_42896 cheap_aps_bundle margin_increase margin_sum two_part_gain
2612.42828v1 dynamics_tsallis_inf_42828 psi_sandwich pull_probability_error scaled_increment single_mark_drift
2612.42412v1 branch_price_colored_42412 color_bin_bound deficit_invariant block_dominance farley_bound
2612.42316v1 planar_distance_routing_42316 adjacent_pivot_min balanced_split_squares marked_minimum paired_path_packing
2612.41794v1 buyer_agents_against_41794 buyer_target_thresholds drift_ordering phase_negative_drift price_gap_fixed_product
2612.41627v1 phylobandits_contextual_bandits_416 support_factorization power_continuity instant_regret masked_regret_sum
2612.41198v1 safely_optimal_pure_41198 active_piece_sandwich allocation_concavity gaussian_cost_minimum sticky_grid_recovery
"""),
    38: ("RL", 34, """
2612.48879v1 he_fastsac_heterogeneous_48879 cmr_target_mean return_support split_gradient_product fixed_group_bound
2612.48217v1 adversarially_robust_failure_48217 armor_strict_rank averse_crossing_mass budget_infimum_coverage linear_box_maximum
2612.48168v1 flow_map_credit_48168 antithetic_moments center_shift_bound rollout_jacobian score_credit_identity
2612.48089v1 page_progress_aware_48089 01_shrinkage_bounds 02_reward_separation_iff 03_group_advantage_order 04_mixed_subtask_gap
2612.47818v1 certifying_optimality_stopping_4781 bellman_range centered_selection certificate_width decision_loss
2612.47536v1 existence_computation_optimal_47536 pap_attempt_success_failure action_rate_distribution delivery_reward_matching layered_lp_recovery
2612.47505v1 robustness_margins_local_47505 accumulated_tube_residual translated_retention tube_induction weighted_rms_shift
2612.46728v1 interpretable_efficient_equivariant c2_orthogonal_average orbit_ridge_strict_minimum residual_second_moment tuned_krr_bound
2612.46184v1 roborel_bayes_optimal_46184 bayes_fixed_belief bamdp_reward_tower cql_penalty_nonneg replay_quota_exactness
2612.45930v1 steering_embeddings_tilting_45930 embedding_nft_feasible exponential_reward_interval linear_reward_interval weighted_mse_excess
2612.45316v1 nearly_minimax_optimal_45316 cce_gap_bound envelope_step forced_gap_jump variance_sandwich
2612.45062v1 reascent_recursive_self_45062 learning_state_balance round_gain_threshold total_gain_telescope grpo_centered_surrogate
2612.44885v1 when_confidence_short_44885 deterministic_kl_upper invocation_ratio phase_threshold probe_erased_mass
2612.44479v1 stepwise_lagrangian_policy_44479 surrogate_ratio_identity occupancy_drift_lower_bound multiplier_flow_bound aligned_cancellation_window
2612.44126v1 increasing_cap_policy_44126 cap_gain deficit_contraction discount_kernel loss_tail
2612.43583v1 infinite_horizon_policy_43583 annealed_gibbs_residual finite_soft_bias lyapunov_generator_bound reciprocal_power_step
"""),
    39: ("OPT", 8, """
2612.39511v1 distributed_natural_policy_39511 finite_resolvent rank_one_covariance ratio_remainder worker_bias_matching
2612.39257v1 binary_identification_fir_39257 chks_pointwise_drift conditional_score_gap rate_balance_cubic uniform_noise_growth
2612.38597v1 regularized_newton_method_38597 tracking_invariant combined_progress potential_dissipation inverse_square_rate
2612.38385v1 hybrid_riemannian_gradient_38385 consensus_interaction summed_objective_descent strong_gradient_domination last_iterate_decay
2612.38241v1 out_distribution_generalization_382 schur_projection uniform_error_bound variance_trace_bound zero_score_iff_span
2612.38183v1 robust_federated_newton_38183 chs_local_rate chs_outer_threshold chs_safe_segment mchs_bias_bound
2612.37978v1 distribution_free_regularity_37978 phase_maximum curved_frontier posterior_denominator taylor_remainder
2612.37718v1 dreg_distributional_registration_37 finite_registration_contrast binary_template_gap grid_profile_certificate clock_objective_resolution
2612.37375v1 how_communication_shapes_37375 common_fitted_iterate cumulative_row_energy mixing_mode_bound periodic_exposure_ratio
2612.37269v1 stackelberg_incentive_mechanism_372 equilibrium_total follower_best_response leader_strict_optimum participation_payoff
2612.38117v1 smt_guided_low_38117 prediction_stability repair_error_bound smt_support_count support_score_gap
2612.36817v1 relaxed_inexact_admm_36817 aggregate_multiplier_balance anchored_signless_energy relaxed_primal_energy step_rate_from_descent
2612.36196v1 udds_universal_distributed_36196 blind_opening crash_quorum five_region_threshold region_availability
2612.35103v1 robust_cross_subject_35103 kl_mixture_log_sum meanvar_dual_minimum quadratic_kl_stationarity stabilized_precision
2612.35021v1 decentralized_free_support_35021 frozen_plan_descent gossip_disagreement_bound best_average_motion network_energy_quality
2612.34823v1 communication_budgeted_semi_34823 pullback_hessian_bounds cache_distance_certificate top_budget_contraction log_stopping_bound
"""),
    40: ("DATA", 28, """
2612.38366v1 pucs_minhash_product_38366 collision_rate_ratio product_le_tanimoto product_le_weighted steinhaus_triangle
2612.38040v1 bias_corrected_maximum_38040 intercept_scale_invariance intercept_weight_moments quartic_correction_bound reciprocal_bias_bound
2612.36049v1 minimax_estimation_entropic_36049 dual_margin_penalty excess_mass hellinger_entropy local_second_moment
2612.36014v1 minimax_estimation_velocity_36014 allocation_thresholds budget_optimal_exponents polynomial_regimes sieve_good_event
2612.35431v1 simultaneous_estimation_uncertainty finite_elbo gaussian_prior_moment observation_sum prior_gn_positive
2612.34609v1 pure_privacy_structured_34609 finite_gibbs_privacy query_rip_transfer reference_depth_bound sketch_score_transfer
2612.34387v1 joint_tail_index_34387 cutoff_score_difference pooling_variance_gap score_variance shape_log_decomposition
2612.34297v1 gradient_penalized_deep_34297 bregman_envelope empirical_comparison log_penalty_absorption logistic_curvature
2612.34285v1 exact_asymptotic_efficiency_34285 affine_tv_iteration interior_calibration profile_chain survival_cutoff
2612.34126v1 nearly_log_concave_34126 mixture_curvature scaled_score_increment score_covariance_bound score_range_bound
2612.34091v1 understanding_differential_privacy_ clipped_replacement_bound group_privacy_chain scalar_linear_sensitivity zcdp_noise_ratio
2612.33609v1 dp_diffuse_differentially_33609 bernoulli_gap_max selection_loss_range near_uniform_selection adaptive_moment_step
2612.31386v1 smooth_indistinguishable_distributi base_shift_equivalence normalized_l1_shift radial_density_bound staircase_optimum
2612.33105v1 many_cardinalities_one_33105 clipped_ht_moments finite_variance_bound matched_decay_minimum rounding_variance_growth
2612.31865v1 finite_time_hessian_31865 filter_exposure response_loss response_moments tail_fold_gap
2612.31809v1 functional_exponential_family_31809 path_triangle_projection projected_score_minimum sparse_reconstruction_bound threshold_graph_recovery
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
        self.assertEqual((schema["minItems"], schema["maxItems"]), (2365, 2365))
        self.assertEqual(len(entries), 2365)
        self.assertEqual({entry["name"] for entry in entries}, NAMES)
        self.assertEqual(len({entry["id"] for entry in entries}), 2365)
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
        self.assertEqual(len(methods), 615)
        self.assertEqual(len({card["id"] for card in methods}), 615)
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
                coding_wave = domain.startswith(("paper_w16_", "paper_w29_", "paper_w30_"))
                track = "track2_coding" if domain in coding or coding_wave else "track3_mathlib2_bridge"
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

    def test_paper_cards_cite_the_matching_version_and_cover_32_waves(self):
        cards = {c["id"]: c for c in load("library.json")["methods"]}
        self.assertEqual(len(set(PAPER_SOURCES.values())), 512)
        self.assertEqual(len({s.split("v")[0] for s in PAPER_SOURCES.values()}), 512)
        self.assertEqual({key for key, (d, _) in DOMAIN_CARDS.items() if d.startswith("paper_")},
                         PAPER_SOURCES.keys())
        entries = load("certified_mathlib_lemmas.json")
        for offset in range(0, 512, 16):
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

        self.assertEqual((audit["audited"], audit["strict_ok"]), (2240, 2223))
        equiv = audit["non_vacuous_equiv"]
        self.assertEqual(equiv["checker"], "checkNonVacuousEquiv")
        self.assertEqual((equiv["submitted"], equiv["kernel_verified"], equiv["meta_passed"]),
                         (2233, 2233, 2233))
        cohorts = audit["cohorts"]
        self.assertEqual([(c["waves"], c["audited"], c["strict_ok"], c["prose_discrepancies"])
                          for c in cohorts], [("Waves 1–6", 192, 185, 7), ("Waves 9–10", 128, 128, 0),
                                              ("Waves 11–15", 320, 314, 6), ("Waves 16–20", 320, 316, 4),
                                              ("Waves 21–25", 320, 320, 0), ("Waves 26–30", 320, 320, 0),
                                              ("Waves 31–35", 320, 320, 0), ("Waves 36–40", 320, 320, 0)])
        self.assertEqual([c["shards"] for c in cohorts], [8, 8] + [20] * 6)
        for key in ("audited", "strict_ok"):
            self.assertEqual(sum(c[key] for c in cohorts), audit[key])
        self.assertEqual(equiv["as_printed_passed"], 10)
        self.assertEqual(equiv["meta_passed"], audit["strict_ok"] + equiv["as_printed_passed"])
        for cohort in cohorts[2:]:
            self.assertEqual(cohort["prose_discrepancies"], cohort["submitted"] - cohort["strict_ok"])
            self.assertIn("checkNonVacuousEquiv", cohort["note"])
            self.assertIn("as_printed", cohort["note"])
        for key in ("submitted", "kernel_verified", "meta_passed"):
            self.assertEqual([c[key] for c in cohorts], [185, 128] + [320] * 6)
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
