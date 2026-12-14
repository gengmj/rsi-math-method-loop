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
        self.assertEqual(len(methods), 25)
        method_ids = {card["id"] for card in methods}
        for card_id in ("M-NT-06", "M-GRAPH-03", "M-GRAPH-04",
                        "M-GRAPH-05", "M-GRAPH-06", "M-NT-07",
                        "M-CONV-01", "M-PROB-01", "M-PROB-02", "M-COMB-01"):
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
        for query in ("graph bound measure finite", "martingale concentration inequality"):
            for domain in (None, "graph", "nt"):
                bundle = cc.build_context_bundle(query, domain=domain)
                self.assertEqual(bundle["mode"], "v4_gated")
                self.assertTrue(bundle["abstained"])
                self.assertTrue(all(not ids for ids in bundle["selected_ids"].values()))
                self.assertEqual(bundle["text"], "\n".join(cc.OFFICIAL_RULES))
                self.assertEqual(cc.build_context(query, include_protocol=False), "")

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
            ("matrix rank subadditivity decomposition", "alg", "M-ALG-02"),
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
            ("ai", "track3_mathlib2_bridge"), ("prob", "track3_mathlib2_bridge"),
            ("analysis", "track3_mathlib2_bridge"), ("comb", "track1_graph"),
        ):
            with self.subTest(domain=domain):
                self.assertEqual(cc.DOMAIN_TRACKS[domain], {expected})
                self.assertLessEqual(cc.DOMAIN_TRACKS[domain], tracks)
                self.assertTrue(cc.build_context_bundle("quokka narwhal", domain=domain)["abstained"])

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
