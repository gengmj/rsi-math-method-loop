"""轻量按需上下文与卡片库合法性的回归测试。"""

import json
import unittest
import tempfile
import io
import itertools
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path

from jsonschema import Draft202012Validator

from method_loop import compact_context as cc

ROOT = Path(__file__).resolve().parents[1]


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8-sig"))


def validate(schema_rel, data):
    Draft202012Validator(load(schema_rel)).validate(data)


class CompactContextTest(unittest.TestCase):
    def test_bank_counts_and_new_card_ids(self):
        library = load("methods/library.json")
        validate("methods/schema.json", library)
        methods = library["methods"]
        self.assertEqual(len(methods), 615)
        method_ids = {card["id"] for card in methods}
        for card_id in ("M-NT-06", "M-GRAPH-03", "M-GRAPH-04",
                        "M-GRAPH-05", "M-GRAPH-06", "M-NT-07",
                        "M-CONV-01", "M-PROB-01", "M-PROB-02", "M-COMB-01",
                        "M-OPT-01", "M-OPT-02", "M-OPT-03", "M-RL-01", "M-ECON-01", "M-ECON-02",
                        "M-ALG-01", "M-ALG-02", "M-REL-01", "M-LINALG-01"):
            self.assertIn(card_id, method_ids)

        errors = load("methods/error_fix_cards.json")
        validate("methods/error_fix_cards_schema.json", errors)
        self.assertEqual(len(errors), 9)
        error_ids = {card["id"] for card in errors}
        for card_id in ("EF-TPROD-JUNK-DEFAULT", "EF-UTF8-PACKAGE-PROTOCOL",
                        "EF-LEAN436-LINTER-DEPRECATIONS", "EF-MAX-REC-DEPTH",
                        "EF-UNSOLVED-GOALS-PLACEHOLDER"):
            self.assertIn(card_id, error_ids)

        reviews = load("methods/review_fidelity_cards.json")
        validate("methods/review_fidelity_cards_schema.json", reviews)
        self.assertEqual(len(reviews), 15)
        self.assertEqual(
            [(card["id"], card["category"]) for card in reviews[-5:]],
            [
                ("RF-INVALID-SKIP", "skipped_core_theorems"),
                ("RF-EXTRA-HYPOTHESIS", "quantifier_mismatch"),
                ("RF-NAT-EXP-TRUNC", "junk_values"),
                ("RF-HIDDEN-LOG-ZERO", "junk_values"),
                ("RF-COMPETITOR-CONSTRAINT", "quantifier_mismatch"),
            ],
        )
        review_ids = {card["id"] for card in reviews}
        for card_id in ("RF-TPROD-CONVERGENCE", "RF-ASYMPTOTIC-QUANTIFIERS",
                        "RF-OMITTED-NONTRIVIAL-HYPOTHESIS"):
            self.assertIn(card_id, review_ids)

    def test_nt_query_hits_tprod(self):
        out = cc.build_context("Duffin-Schaeffer tprod Euler product GCD graph")
        self.assertIn("M-NT-06", out)
        self.assertIn("EF-TPROD-JUNK-DEFAULT", out)
        self.assertLessEqual(len(out.encode("utf-8")), 5000)

    def test_new_graph_debug_and_review_cards_hit(self):
        graph = cc.build_context(
            "unbalanced geometric weight rational rpow tailMass transpose "
            "smallSetEdges peeling AM-GM induced edge count container independent set clique Ramsey"
        )
        self.assertIn("M-GRAPH-05", graph)
        self.assertIn("M-GRAPH-06", graph)
        self.assertLessEqual(len(graph.encode("utf-8")), 5000)

        debug = cc.build_context(
            "maximum recursion depth Real.rpow unsolved goals placeholder type mismatch"
        )
        self.assertIn("EF-MAX-REC-DEPTH", debug)
        self.assertLessEqual(len(debug.encode("utf-8")), 5000)

        review = cc.build_context(
            "missing positive denominator zero division junk_values Hoeffding Azuma "
            "constant exponent refute_claim_k"
        )
        self.assertIn("RF-OMITTED-NONTRIVIAL-HYPOTHESIS", review)
        self.assertLessEqual(len(review.encode("utf-8")), 5000)

    def test_no_match_and_protocol(self):
        for query in ("graph bound measure finite", "martingale concentration inequality",
                      "finite graph measure bound", "the and of for with"):
            for domain in (None, "graph", "nt"):
                bundle = cc.build_context_bundle(query, domain=domain)
                self.assertEqual(bundle["mode"], "v4_gated")
                self.assertTrue(bundle["abstained"])
                self.assertEqual(bundle["selected_ids"],
                                 dict(methods=[], lemmas=[], review=[], errors=[]), (query, domain))
                self.assertEqual(bundle["text"], "\n".join(cc.OFFICIAL_RULES))
                self.assertEqual(cc.build_context(query, include_protocol=False), "")

    def test_paper_queries_return_both_card_and_certified_lemma(self):
        for query, card, lemma in (
            ("Orrery centered CRT reconstruction", "M-MIXPREC-03", "orrery_centered_crt_reconstruct"),
            ("network coding shared cut transcript", "M-COMM-20", "net_coding_vs_routing_shared_cut_transcript"),
            ("pinwheel agent window capacity", "M-HW-19", "pinwheel_realtime_agent_window_capacity"),
            ("unbiased quantization grid support stochastic rounding", "M-MIXPREC-06", "w11p01_unbiased_grid_mse"),
            ("online softmax shifted exponential summary merge", "M-HW-22", "w12p03_forward_summary_merge"),
            ("trajectory inheritance discrete prefix shared noise", "M-AUDIT-06", "w13p01_exact_inheritance"),
            ("Augustin mean exponential tilt", "M-COMM-28", "w14p08_augustin_cost_tilt"),
            ("BCH defining set interval normalization", "M-ISAC-19", "w15p13_canonical_bch_interval"),
            ("affine pruning prefix agreement list size", "M-CODE-16", "w16p14_affine_match_count"),
            ("MIMO sampling alias recovery left inverse", "M-DSP-23", "w17p11_alias_recovery"),
            ("host period overrun mean inverse period", "M-HWCTRL-15", "w18p10_host_period_overrun"),
            ("dyadic scales first crossing pairwise duel", "M-RL-17", "w19p16_duel_first_crossing"),
            ("StepZip signed index recovery BF16", "M-DATA-17", "w20p06_stepzip_index_recovery"),
            ("dynamic dictionaries fill survival conditional risk", "M-HW-36", "w21p01_fill_survival"),
            ("locator polynomial moment recurrence", "M-CODE-19", "w29p01_locator_moment_recurrence"),
            ("Product Jaccard Steinhaus transform triangle inequality", "M-DATA-28", "w40p01_steinhaus_triangle"),
            ("Schur complement sparse reconstruction inverse scaling", "M-DATA-43", "w40p16_sparse_reconstruction_bound"),
        ):
            with self.subTest(query=query):
                selected = cc.build_context_bundle(query)["selected_ids"]
                self.assertIn(card, selected["methods"])
                self.assertIn(lemma, selected["lemmas"])

    def test_strong_matches(self):
        for query, expected in (
            ("tprod Euler product Multipliable Real.log", "M-NT-06"),
            ("partition_indicator_sum Finset.exists_le_of_sum_le pigeonhole", "M-GRAPH-04"),
        ):
            bundle = cc.build_context_bundle(query)
            self.assertIn(expected, bundle["selected_ids"]["methods"])

    def test_v4_gated_bridge_precision_and_abstention(self):
        prob = cc.build_context_bundle("gaussianReal mgf_id_gaussianReal tail bound")
        self.assertEqual(prob["mode"], "v4_gated")
        self.assertIn("M-PROB-01", prob["selected_ids"]["methods"])

        conv = cc.build_context_bundle("ConvexOn simplex Real.log product")
        self.assertEqual(conv["mode"], "v4_gated")
        self.assertIn("M-CONV-01", conv["selected_ids"]["methods"])

        noise = cc.build_context_bundle("zebra xylophone quokka narwhal")
        self.assertEqual(noise["mode"], "v4_gated")
        self.assertTrue(noise["abstained"])
        self.assertTrue(all(not ids for ids in noise["selected_ids"].values()))

    def test_english_stop_words_do_not_admit_unrelated_harvests(self):
        algebra = "associated_quotient_iff_radical_colon"
        gaussian = "gaussian_mgf"
        entries = [
            dict(
                name=algebra,
                standalone_certified=True,
                statement_nl=(
                    "For any entry in the index, record the tags of the entry if it exists: "
                    "commutative ring, ideal, associated prime, colon, radical."
                ),
            ),
            dict(name=gaussian, standalone_certified=True,
                 statement_nl="A tail bound for gaussianReal using mgf_id_gaussianReal."),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lemmas.json"
            path.write_text(json.dumps(entries), encoding="utf-8")
            for query, expected in (
                ("the graph has no triangle of this size", []),
                ("for any matrix in the basis, show that the inverse exists", []),
                ("commutative ring ideal associated prime colon radical", [algebra]),
                ("gaussianReal mgf_id_gaussianReal tail bound", [gaussian]),
            ):
                with self.subTest(query=query):
                    bundle = cc.build_context_bundle(query, harvested_json=str(path))
                    self.assertEqual(bundle["selected_ids"]["lemmas"], expected)

    def test_english_mathematical_method_queries(self):
        for query, domain, expected in (
            ("bipartite matching incidence degree", "graph", "M-GRAPH-02"),
            ("prime modular reduction linear recurrence", "nt", "M-NT-01"),
            ("totient divisor convolution coprime", "nt", "M-NT-02"),
            ("matrix rank subadditivity decomposition", "alg", "M-LINALG-01"),
            ("polynomial recurrence Nat.stirlingSecond", "comb", "M-COMB-01"),
            ("convex simplex endpoint maximum", "analysis", "M-CONV-01"),
            ("normal distribution gaussianReal mgf", "prob", "M-PROB-01"),
            ("relative entropy probability kernel", "ai", "M-PROB-02"),
            ("Frobenius norm Neumann series Hermitian Gram matrix rank", "alg", "M-SPEC-01"),
            ("Bernoulli sampling multiplicative Chernoff cardinality upper tail", "prob", "M-PROB-03"),
            ("sparse recovery nullspace support restricted injectivity", "alg", "M-SPARSE-01"),
        ):
            with self.subTest(query=query):
                bundle = cc.build_context_bundle(query, domain=domain)
                self.assertIn(expected, bundle["selected_ids"]["methods"])
                self.assertEqual(bundle["thresholds"]["methods"], 2)
                self.assertEqual(bundle["thresholds"]["lemmas"], 2)

    def test_bilingual_lemma_keywords_cover_english_topics(self):
        # Chinese descriptions cannot supply the English admission evidence.
        cases = (
            ("spectral_bound", ["spectral graph", "eigenvalue", "quadratic form"],
             "spectral graph eigenvalue quadratic form"),
            ("fraction_count", ["totient", "Nat.totient", "reduced fraction"],
             "totient reduced fraction"),
            ("prime_pair", ["prime", "Nat.Prime", "additive decomposition"],
             "prime additive decomposition"),
            ("matrix_rank", ["matrix rank", "subadditivity", "Matrix.rank"],
             "matrix rank subadditivity"),
            ("polynomial_coprime", ["polynomial", "IsCoprime", "Polynomial.eval"],
             "polynomial coprime IsCoprime"),
            ("convex_endpoint", ["convex", "simplex", "ConvexOn"],
             "convex simplex endpoint"),
            ("gaussian_tail", ["normal distribution", "mgf", "gaussianReal"],
             "normal distribution mgf"),
        )
        entries = [
            dict(name=name, standalone_certified=True, statement_nl="数学结论",
                 keywords_en=keywords)
            for name, keywords, _ in cases
        ]
        noise = ("quokka narwhal", "travel luggage hotel booking",
                 "the and for with", "graph bound measure finite")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lemmas.json"
            path.write_text(json.dumps(entries), encoding="utf-8")
            for name, _, query in cases:
                with self.subTest(query=query):
                    bundle = cc.build_context_bundle(query, harvested_json=str(path))
                    self.assertIn(name, bundle["selected_ids"]["lemmas"])
            for query in noise:
                with self.subTest(query=query):
                    bundle = cc.build_context_bundle(query, harvested_json=str(path))
                    self.assertTrue(bundle["abstained"])

    def test_harvest_indexes_mathematical_strings_and_string_lists(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lemmas.json"
            values = ("distinctive mathematical", ["distinctive", "mathematical"])
            tokens = {"distinctive", "mathematical"}
            options = dict(certified_only=True, min_score=2)
            for field, value in itertools.product(cc.LEMMA_FIELDS, values):
                with self.subTest(field=field, value=value):
                    entry = {"standalone_certified": True, field: value}
                    path.write_text(json.dumps([entry]), encoding="utf-8")
                    matches = cc._harvest_lemmas(path, tokens, **options)
                    self.assertEqual(matches, [entry])

    def test_harvest_metadata_never_supplies_admission_evidence(self):
        excluded = (
            "id", "paper", "source_target", "runner", "model", "verified_at",
            "certified_at", "certified_lean_version", "standalone_error_summary",
            "standalone_axioms", "standalone_guard_errors", "cross_entry_refs",
            "unknown_metadata",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lemmas.json"
            values = ("quokka narwhal", ["quokka", "narwhal"])
            for field, value in itertools.product(excluded, values):
                with self.subTest(field=field, value=value):
                    entry = dict(name="mathematical_fact", standalone_certified=True)
                    entry.update(keywords_en=["quadratic form"], **{field: value})
                    path.write_text(json.dumps([entry]), encoding="utf-8")
                    bundle = cc.build_context_bundle("quokka narwhal", harvested_json=str(path))
                    self.assertTrue(bundle["abstained"])
            entry = {
                "name": "mathematical_fact", "standalone_certified": True,
                "keywords_en": [{"provenance": "quokka narwhal"}, 123, None],
            }
            path.write_text(json.dumps([entry]), encoding="utf-8")
            self.assertTrue(cc.build_context_bundle("quokka narwhal", harvested_json=str(path))["abstained"])

    def test_new_domains_order_only_relevant_tracks(self):
        tracks = {card["track"] for card in load("methods/library.json")["methods"]}
        for domain, expected in (
            ("ai", "track3_mathlib2_bridge"), ("econ", "track3_mathlib2_bridge"),
            ("prob", "track3_mathlib2_bridge"),
            ("analysis", "track3_mathlib2_bridge"), ("comb", "track1_graph"),
        ):
            with self.subTest(domain=domain):
                self.assertEqual(cc.DOMAIN_TRACKS[domain], {expected})
                self.assertLessEqual(cc.DOMAIN_TRACKS[domain], tracks)
                self.assertTrue(cc.build_context_bundle("quokka narwhal", domain=domain)["abstained"])

    def test_default_public_certified_pool_and_explicit_override(self):
        pool = load("methods/certified_mathlib_lemmas.json")
        validate("methods/certified_mathlib_lemmas_schema.json", pool)
        entries = cc._read_lemmas(cc.METHODS_DIR / "certified_mathlib_lemmas.json",
                                  certified_only=True)
        self.assertEqual(len(entries), 2365)
        bundle = cc.build_context_bundle("frobenius neumann power remainder")
        self.assertIn("frobenius_neumann_power_remainder_le", bundle["selected_ids"]["lemmas"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "external.json"
            path.write_text("[]", encoding="utf-8")
            external = cc.build_context_bundle("frobenius neumann power remainder", harvested_json=str(path))
            self.assertEqual(external["selected_ids"]["lemmas"], [])
        self.assertEqual(cc.build_context_bundle("frobenius neumann", legacy_v3=True)["selected_ids"]["lemmas"], [])

    def test_latex_and_lightweight_stem_normalization(self):
        for query, expected in (
            (r"\det A + \tr A + \operatorname{tr}(B)", {"determinant", "trace"}),
            (r"\mathbb{E} X + \E Y + \Pr(A) + \mathbb{P}(B)", {"expectation", "probability"}),
            (r"\binom{n}{k} + D_{KL}(p,q) + KL(p,q)", {"binomial", "choose", "kl", "divergence"}),
            (r"\|A\|_F + \ell_1 + \nabla f + \varphi(n) + \phi(n) + K_n + \chi_A",
             {"frobenius", "norm", "l1", "sparse", "gradient", "smooth", "totient", "clique", "polynomial"}),
            ("matrices eigenvalues graphs primes polynomials rectangles distributions bounds minimizers",
             {"matrix", "eigenvalue", "graph", "prime", "polynomial", "rectangle", "distribution", "bound", "minimizer"}),
        ):
            with self.subTest(query=query):
                self.assertLessEqual(expected, cc._normalized_tokens(query))
        bundle = cc.build_context_bundle(r"\|A\|_F Neumann matrices powers remainder")
        self.assertIn("frobenius_neumann_power_remainder_le", bundle["selected_ids"]["lemmas"])
        self.assertNotIn("matrix", cc._tokens("matrices"))

    def test_concept_reranking_suppresses_cross_cluster_weak_matches(self):
        banks = dict(methods=[
            dict(id="algebra", keywords=["commutative ring ideal local dimension"], track="track3_mathlib2_nt"),
            dict(id="graph", keywords=["triangle clique local dimension"], track="track1_graph"),
        ], review=[], errors=[], lemmas=[])
        thresholds = dict(methods=2, review=2, errors=2, lemmas=2)
        query = "triangle clique graph local dimension"
        selected = cc._semantic_select(query, banks, thresholds, None, abstain=True)
        self.assertEqual([card["id"] for card in selected["methods"]], ["graph"])
        ungated = cc._semantic_select(query, banks, thresholds, None, abstain=False)
        self.assertIn("algebra", [card["id"] for card in ungated["methods"]])

    def test_idf_rewards_rare_mathematical_anchors(self):
        banks = dict(methods=[dict(id="rare", keywords=["frobenius"])] + [
            dict(id=f"common-{i}", keywords=["sharedtopic"]) for i in range(8)
        ], review=[], errors=[], lemmas=[])
        observed = []
        def capture(query, candidates):
            observed.extend(candidates)
            return []
        cc._semantic_select("frobenius sharedtopic", banks,
                            dict(methods=1, review=1, errors=1, lemmas=1),
                            None, abstain=False, reranker=capture)
        scores = {item["id"]: item["stage1_score"] for item in observed}
        self.assertGreater(scores["rare"], scores["common-0"])

    def test_frontier_english_method_recall(self):
        for query, domain, expected in (
            ("L smooth gradient descent Polyak Lojasiewicz geometric convergence", "ai", "M-OPT-01"),
            ("Bellman gamma contraction fixed point iteration error propagation", "ai", "M-RL-01"),
            ("finite zero sum game minimax weak duality Vickrey truthful auction", "econ", "M-ECON-01"),
            ("multiplicative weights Hedge log sum exp potential regret", "econ", "M-ECON-02"),
            ("Tarjan amortized potential telescoping Yao randomized algorithm minimax", "alg", "M-ALG-01"),
            ("communication complexity monochromatic rectangle fooling set lower bound", "alg", "M-ALG-02"),
        ):
            with self.subTest(query=query):
                self.assertIn(expected, cc.build_context_bundle(query, domain=domain)["selected_ids"]["methods"])

    def test_domain_card_recall_and_generic_abstention(self):
        cases = (
            ("M-HW-01", "fixed-point MAC quantization error", "定点乘加 量化误差",
             "fixed_point_mac_quantization_error_bound"),
            ("M-COMM-01", "Hamming distance unique decoding", "汉明距离 纠错译码",
             "hamming_unique_decoding_of_min_dist"),
            ("M-DSP-01", "DFT Parseval energy conservation", "离散傅里叶变换 能量守恒",
             "dft_parseval_energy_conservation"),
            ("M-DATA-01", "Markov kernel KL data processing", "差分隐私 隐私预算",
             "markov_kernel_kl_data_processing_inequality"),
            ("M-SUBSP-01", "Compact WY orthogonality defect", "波束赋形 条件数收缩",
             "compact_wy_orthogonality_defect_exact_formula"),
            ("M-MIXPREC-01", "mixed precision energy ratio", "混合精度 双缓冲流水线",
             "mixed_precision_energy_pareto_ratio_bound"),
            ("M-HWCTRL-01", "epoch tag stale echo isolation", "在线门控 回声隔离",
             "epoch_tagged_echo_isolation_safety_invariant"),
            ("M-AUDIT-01", "Chan variance merge parallel reduction", "跨层误差 误差预算",
             "parallel_chan_variance_merge_identity"),
            ("M-SUBSP-02", "Woodbury Sherman Morrison right inverse", "低秩更新 块消去",
             "woodbury_sherman_morrison_matrix_identity"),
            ("M-COMM-02", "MUSIC noise subspace", "阵列测向 噪声子空间",
             "music_noise_subspace_null_spectrum"),
            ("M-HW-02", "Horner polynomial pipeline error", "霍纳法 饱和限幅",
             "horner_polynomial_pipeline_error_bound"),
            ("M-COMM-03", "Hamming sphere packing", "汉明球 球形填充",
             "hamming_sphere_packing_upper_bound"),
            ("M-DSP-02", "circular convolution DFT multiplication", "循环卷积 相位调制",
             "circular_convolution_dft_multiplication_theorem"),
            ("M-DATA-02", "Bloom filter zero false negatives", "布隆过滤器 零假阴性",
             "bloom_filter_zero_false_negative_invariant"),
            ("M-HW-03", "token bucket FIFO backlog", "令牌桶 队列积压",
             "token_bucket_leaky_fifo_backlog_bound"),
            ("M-AUDIT-02", "Popoviciu population variance", "总体方差 极差",
             "popoviciu_bounded_variance_upper_bound"),
            ("M-ISAC-01", "Fresnel near-field radar approximation", "近场雷达 菲涅耳近似",
             "fresnel_parabolic_range_error_bound"),
            ("M-SUBSP-03", "Gershgorin circle eigenvalue inclusion", "盖尔圆盘 严格对角占优",
             "gershgorin_circle_eigenvalue_inclusion"),
            ("M-DSP-03", "EEG common average reference", "脑电信号 公共平均参考",
             "common_average_reference_orthogonal_projector"),
            ("M-HW-04", "credit flow control buffer safety", "片上网络 信用流控",
             "credit_based_flow_control_buffer_safety"),
            ("M-COMM-04", "multiuser MIMO zero forcing precoder", "零迫预编码 用户间干扰",
             "zf_precoder_zero_interuser_interference"),
            ("M-ISAC-02", "Rayleigh distance aperture scaling", "瑞利距离 孔径缩放",
             "rayleigh_distance_aperture_scaling_law"),
            ("M-HW-05", "CORDIC rotation norm scaling", "旋转增益 补码符号扩展",
             "cordic_rotation_norm_scaling_identity"),
            ("M-SUBSP-04", "Householder reflector complex QR", "豪斯霍尔德反射 正交消元",
             "householder_reflector_hermitian_unitary"),
            ("M-SUBSP-05", "steepest descent exact line search", "最速下降 精确线搜索",
             "steepest_descent_exact_line_search_orth"),
            ("M-COMM-05", "IQ imbalance mirror image leakage", "镜像泄漏 峰均功率比",
             "iq_imbalance_mirror_image_leakage_norm"),
            ("M-COMM-06", "repetition code majority decoding", "重复码 多数译码",
             "repetition_code_majority_decoding_correct"),
            ("M-DSP-04", "polyphase decimation decomposition", "多相分解 抽取",
             "polyphase_decimation_sum_decomposition"),
            ("M-DATA-03", "normalized importance weights", "重要性权重 凸聚合",
             "normalized_importance_weights_expectation_mono"),
            ("M-SUBSP-06", "Tucker bilateral projection error", "双侧投影 外积能量",
             "bilateral_projection_tucker_error_split"),
            ("M-HWCTRL-02", "watchdog timeout heartbeat", "看门狗超时 安全锁存",
             "watchdog_timeout_bounded_recovery_fsm"),
            ("M-AUDIT-03", "Bernoulli Pinsker divergence", "单点替换 均值敏感度",
             "bernoulli_kl_pinsker_quadratic_lower_bound"),
            ("M-HW-06", "Gray code single-bit transition", "格雷码 指针回绕",
             "gray_code_adjacent_single_bit_diff"),
            ("M-HW-07", "Winograd minimal filtering four products", "反量化点积 滑窗展开",
             "winograd_f2x3_minimal_filter_identity"),
            ("M-MIXPREC-02", "Higham rounding error unit roundoff", "迭代改进 残差校正",
             "higham_prod_one_plus_delta_bound"),
            ("M-HW-08", "CMOS DVFS dynamic power", "动态调压调频 缓存层次",
             "cmos_dvfs_cubic_power_and_energy_law"),
            ("M-COMM-07", "OFDM cyclic prefix overhead", "循环前缀 单抽头均衡",
             "ofdm_cp_spectral_efficiency_factor"),
            ("M-ISAC-03", "RIS phase quantization coherent combining", "智能反射面 相位量化",
             "ris_quantized_phase_coherence_loss"),
            ("M-COMM-08", "Alamouti space-time block coding", "空间分集 注水分配",
             "alamouti_2x2_orthogonality_and_decoupling"),
            ("M-COMM-09", "Kraft prefix-free binary code", "前缀码 最小码距",
             "kraft_inequality_prefix_free_binary_code"),
            ("M-SUBSP-07", "Grassmannian chordal distance subspace overlap", "弦距离 酉换基",
             "subspace_overlap_eta_chordal_duality"),
            ("M-ISAC-04", "CA-CFAR cell averaging threshold", "恒虚警检测 相干积累",
             "ca_cfar_threshold_scale_invariance"),
            ("M-DSP-05", "Haar wavelet two-point transform", "多相重构 紧框架",
             "haar_2point_orthogonal_energy_conservation"),
            ("M-DSP-06", "Kalman Joseph form covariance update", "卡尔曼滤波 权重收缩",
             "kalman_joseph_form_covariance_psd"),
            ("M-OPT-04", "soft thresholding proximal operator", "软阈值 近端算子",
             "soft_thresholding_proximal_l1_optimality"),
            ("M-GSP-01", "Laplacian Dirichlet energy quadratic form", "图拉普拉斯 狄利克雷能量",
             "graph_laplacian_dirichlet_quadratic_form"),
            ("M-DATA-04", "Welford online mean streaming variance", "在线均值 流式方差",
             "welford_online_mean_m2_exact_recurrence"),
            ("M-AUDIT-04", "Brier score proper scoring rule", "分箱校准 概率评分",
             "brier_score_proper_scoring_optimality"),
            ("M-HW-09", "Booth recoding signed digits", "进位保存 补码",
             "booth_radix2_recoding_exact_sum"),
            ("M-COMM-12", "polar code Arikan kernel", "极化码 综合征",
             "polar_arikan_2x2_involution_gf2"),
            ("M-HW-15", "XY routing Manhattan distance", "网格路由 对分带宽",
             "xy_dimension_order_routing_minimal_hops"),
            ("M-AUDIT-05", "sample median absolute loss", "中位数 绝对损失",
             "sample_median_l1_loss_optimality"),
        )
        for card_id, english, chinese, lemma in cases:
            for query in (english, chinese):
                with self.subTest(query=query):
                    bundle = cc.build_context_bundle(query)
                    self.assertEqual(bundle["selected_ids"]["methods"][:1], [card_id])
                    self.assertIn(card_id, bundle["text"])
                    if query == english:
                        self.assertIn(lemma, bundle["selected_ids"]["lemmas"])

        for query in ("finite graph measure bound", "martingale concentration inequality", "the and of for with"):
            with self.subTest(query=query):
                bundle = cc.build_context_bundle(query, include_protocol=False)
                self.assertTrue(bundle["abstained"])
                self.assertFalse(any(bundle["selected_ids"].values()))
                self.assertEqual(bundle["text"], "")

    def test_phase1_optimization_card_and_lemma_recall(self):
        for query, card_id, lemma in (
            ("Hilbert inner product L2 integrability", "M-OPT-02", "p1_integrable_inner"),
            ("weighted variance Jensen barycenter", "M-OPT-02", "p1_weighted_mean_sq_le"),
            ("ordered ring power difference nonnegative base", "M-OPT-03", "p1_power_difference"),
            ("affine contraction closed endpoint beta threshold", "M-OPT-03", "p1_contraction_closed_beta"),
        ):
            with self.subTest(query=query):
                bundle = cc.build_context_bundle(query, domain="analysis", max_bytes=20000)
                self.assertIn(card_id, bundle["selected_ids"]["methods"])
                self.assertIn(lemma, bundle["selected_ids"]["lemmas"])

    def test_reranker_callback_reorders_only_admitted_candidates(self):
        methods = [dict(id=name, keywords=["specific distinctive"], core_transformation=name)
                   for name in ("first", "second")]
        methods.append(dict(id="unrelated", keywords=["quokka narwhal"]))
        calls = []
        def bank(path):
            return {"methods": methods} if path.endswith("library.json") else []
        def reorder(query, candidates):
            calls.append((query, candidates))
            self.assertNotIn("methods:unrelated", [item["key"] for item in candidates])
            return ["methods:second"]
        with patch.object(cc, "_load", side_effect=bank):
            options = dict(reranker=reorder, harvested_json="", include_protocol=False)
            bundle = cc.build_context_bundle("specific distinctive", **options)
            self.assertEqual(bundle["selected_ids"]["methods"], ["second", "first"])
            self.assertEqual(len(calls), 1)
            tiny = cc.build_context_bundle("specific distinctive", max_bytes=1, **options)
            self.assertEqual(tiny["bytes_utf8"], 0)
            with self.assertRaises(ValueError):
                cc.build_context_bundle("specific distinctive", reranker=lambda q, c: ["methods:unrelated"])
            with self.assertRaises(ValueError):
                cc.build_context_bundle("specific distinctive", reranker=lambda q, c: [c[0]["key"]] * 2)
            before = len(calls)
            cc.build_context_bundle("specific", reranker=reorder, harvested_json="")
            self.assertEqual(len(calls), before)
            cc.build_context_bundle("specific distinctive", legacy_v3=True, reranker=reorder)
            self.assertEqual(len(calls), before)

    def test_rerank_command_protocol_and_offline_default(self):
        with patch.object(cc.subprocess, "run") as run:
            cc.build_context_bundle("Bellman contraction fixed point")
            run.assert_not_called()
            run.return_value.stdout = json.dumps({"order": []})
            output = io.StringIO()
            with redirect_stdout(output):
                cc.main(["--query", "Bellman contraction fixed point", "--rerank-cmd", "ranker --offline", "--json"])
            args, kwargs = run.call_args
            self.assertEqual(args[0], ["ranker", "--offline"])
            request = json.loads(kwargs["input"])
            self.assertEqual(request["query"], "Bellman contraction fixed point")
            self.assertTrue(request["candidates"])
            self.assertTrue(all("key" in item for item in request["candidates"]))
            self.assertEqual(kwargs["timeout"], 30)
            self.assertTrue(kwargs["check"])
            self.assertNotIn("shell", kwargs)
            self.assertFalse(json.loads(output.getvalue())["abstained"])
            run.return_value.stdout = "{}"
            with self.assertRaises(ValueError):
                cc._command_reranker("ranker")("query", [])

    def test_legacy_and_cli(self):
        bundle = cc.build_context_bundle("unmatchedxyz", legacy_v3=True)
        self.assertEqual(bundle["mode"], "legacy_v3")
        self.assertEqual(len(bundle["selected_ids"]["methods"]), 3)
        self.assertEqual(len(bundle["selected_ids"]["review"]), 4)
        self.assertEqual(len(bundle["selected_ids"]["errors"]), 3)
        out = io.StringIO()
        with redirect_stdout(out):
            cc.main(["--query", "unmatchedxyz", "--legacy-v3", "--json"])
        self.assertEqual(json.loads(out.getvalue()), bundle)
        self.assertFalse(cc.build_context_bundle("unmatchedxyz", abstain_low_confidence=False)["abstained"])

    def test_gate_precedes_bonuses_and_deprecation(self):
        method = {"id": "test", "keywords": ["specific"], "track": "track1_graph"}
        error = {"id": "error", "keywords": ["specific"], "hit_count": 999}
        def bank(path):
            return {"methods": [method]} if path.endswith("library.json") else ([error] if "error_fix" in path else [])
        with patch.object(cc, "_load", side_effect=bank):
            self.assertTrue(cc.build_context_bundle("specific", domain="graph")["abstained"])
            method["keywords"].append("distinctive")
            method["telemetry"] = {"status": "deprecated"}
            self.assertTrue(cc.build_context_bundle("specific distinctive", domain="graph")["abstained"])

    def test_harvest_contract_and_atomic_budget(self):
        signature = "theorem distinctive_certified (n : Nat) (h : n = n) :\n    n = n"
        code = "import Mathlib\n\n" + signature + " := by\n  exact h"
        entries = [dict(name="distinctive_certified", domain="testing", statement_nl="distinctive certified fact",
                        method_hint="use equality", code=code, standalone_certified=True),
                   dict(name="uncertified", statement_nl="distinctive certified fact", code=code, standalone_certified=False),
                   dict(name="missing", statement_nl="distinctive certified fact", code=code)]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lemmas.json"
            path.write_text(json.dumps({"lemmas": entries}), encoding="utf-8")
            options = dict(harvested_json=str(path), include_protocol=False)
            bundle = cc.build_context_bundle("distinctive certified", **options)
            self.assertEqual(bundle["selected_ids"]["lemmas"], ["distinctive_certified"])
            self.assertIn(signature + "\n```", bundle["text"])
            self.assertNotIn("exact h", bundle["text"])
            self.assertIn("use equality", bundle["text"])
            full = cc.build_context_bundle("distinctive certified", lemma_mode="full_code", **options)
            self.assertIn("```lean\n" + code + "\n```", full["text"])
            for cap in (0, 1, 40, full["bytes_utf8"] - 1, full["bytes_utf8"]):
                small = cc.build_context_bundle("distinctive certified", lemma_mode="full_code", max_bytes=cap, **options)
                self.assertLessEqual(small["bytes_utf8"], cap)
                self.assertEqual(small["bytes_utf8"], len(small["text"].encode("utf-8")))
                self.assertIn(small["text"], ("", full["text"]))
                if not small["text"]:
                    self.assertEqual(small["dropped_for_budget"]["lemmas"], ["distinctive_certified"])
            names = cc.build_context_bundle("distinctive certified", lemma_mode="name_only", **options)
            self.assertNotIn("```", names["text"])
            self.assertIn("distinctive certified fact", names["text"])
            all_entries = cc.build_context_bundle("distinctive certified", certified_only=False, **options)
            self.assertEqual(len(all_entries["selected_ids"]["lemmas"]), 3)
            path.write_text(json.dumps(entries[2:]), encoding="utf-8")
            self.assertTrue(cc.build_context_bundle("distinctive certified", **options)["abstained"])
            self.assertFalse(cc.build_context_bundle("distinctive certified", certified_only=False, **options)["abstained"])

    def test_protocol_no_evaluation_name(self):
        self.assertNotIn("Hoeffding", "\n".join(cc.OFFICIAL_RULES))

    def test_hard_byte_cap(self):
        out = cc.build_context("graph container partition pigeonhole", max_bytes=1200)
        self.assertLessEqual(len(out.encode("utf-8")), 1200)
        self.assertTrue(out)


if __name__ == "__main__":
    unittest.main()
