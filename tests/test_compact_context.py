"""轻量按需上下文与卡片库合法性的回归测试。"""

import json
import unittest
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
        self.assertEqual(len(methods), 18)
        method_ids = {card["id"] for card in methods}
        for card_id in ("M-NT-06", "M-GRAPH-03", "M-GRAPH-04",
                        "M-GRAPH-05", "M-GRAPH-06", "M-NT-07"):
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
        self.assertEqual(len(reviews), 10)
        review_ids = {card["id"] for card in reviews}
        for card_id in ("RF-TPROD-CONVERGENCE", "RF-ASYMPTOTIC-QUANTIFIERS",
                        "RF-OMITTED-NONTRIVIAL-HYPOTHESIS"):
            self.assertIn(card_id, review_ids)

    def test_graph_query_hits_graph_and_drift(self):
        out = cc.build_context(
            "Ramsey r(4,t) Hermitian unital graph container Hoeffding-Azuma"
        )
        self.assertTrue("M-GRAPH-03" in out or "M-GRAPH-04" in out)
        self.assertIn("RF-ASYMPTOTIC-QUANTIFIERS", out)
        self.assertLessEqual(len(out.encode("utf-8")), 5000)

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

    def test_hard_byte_cap(self):
        out = cc.build_context("graph container partition pigeonhole", max_bytes=1200)
        self.assertLessEqual(len(out.encode("utf-8")), 1200)
        self.assertTrue(out)


if __name__ == "__main__":
    unittest.main()
