"""Card extraction is a lossy projection, not a transport for local evidence."""
import json
import shutil
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from jsonschema import ValidationError
from method_loop import cards


class CardsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.libs = self.root/"methods"
        self.libs.mkdir()
        for name in (cards.FM, cards.EF):
            (self.libs/(name+".json")).write_text("[]")
        shutil.copy(cards.METHODS/"library.json", self.libs)
        p = patch.object(cards, "METHODS", self.libs)
        p.start()
        self.addCleanup(p.stop)
        self.src = "import Mathlib\ndef claim_1 : Prop := ∀ x : ℚ, x ≠ 0 → x⁻¹ * x = 1"
        self.formal = {"claims":[{"name":"claim_1", "original":"private manuscript excerpt",
                                  "checklist":{"junk_values":str(self.root/"private")}}]}

    def test_backfill_checks_compiled_snapshot_and_is_idempotent(self):
        runs = self.root/"submissions"
        for i, passed in enumerate((True,False,True)):
            folder = runs/str(i)
            folder.mkdir(parents=True)
            (folder/"meta.json").write_text(json.dumps(dict(action="formalise",target=f"9999.000{i}",
                compile_passed=passed,guard_passed=True)))
            for n in ("solution.lean","formal.lean"):
                (folder/n).write_text(self.src,encoding="utf8")
            (folder/"formal.json").write_text(json.dumps(self.formal),encoding="utf8")
            body = "```json\n"+json.dumps(self.formal,ensure_ascii=False,indent=2)+"\n```\n\n```lean\n"+self.src+"\n```\n"
            (folder/"submission.md").write_text(body if i!=2 else "changed",encoding="utf8")
        self.assertEqual(cards.backfill_from_submissions(runs),["FM-9999.0000"])
        path = self.libs/(cards.FM+".json")
        first = path.read_bytes()
        self.assertEqual(cards.backfill_from_submissions(runs),[])
        self.assertEqual(path.read_bytes(), first)
        row, = cards.retrieve_formalisation_cards("Rat")
        self.assertNotIn("private",str(row))
        self.assertEqual(row["mathlib_imports"],["Mathlib"])
        with self.assertRaises(ValidationError):
            cards.upsert_formalisation_card(dict(row,domain="invalid"))
        with self.assertRaises(ValueError):
            cards.upsert_formalisation_card(dict(row,keywords=[str(self.root/"local")]))
        self.assertEqual(path.read_bytes(),first)

    def test_partial_quote_rejected(self):
        folder=self.root/"runs"/"example"
        folder.mkdir(parents=True)
        fragment="withheld synthetic text fragment"
        (folder/"result.json").write_text(json.dumps({"claims":[{"status":"fail","quote":"prefix "+fragment+" suffix"}]}))
        with self.assertRaises(ValueError):
            cards._public({"keywords":[fragment[:24]]},self.root)

    def test_error_fix_transactions(self):
        msg=f"{self.root}/Sample.lean:97:11: error: type mismatch at private term"
        fixes=cards.extract_error_fix_cards([msg],"by simp","by exact_mod_cast h")
        row,=fixes
        self.assertEqual(row["error_signature"],"type mismatch")
        self.assertIn("exact_mod_cast",row["fix_pattern"])
        self.assertNotIn("private",str(row))
        self.assertNotIn("97:11",str(row))
        self.assertFalse(cards.extract_error_fix_cards([msg],"by simp","by simp"))
        with ThreadPoolExecutor(3) as workers:
            list(workers.map(cards.upsert_error_fix_cards,[fixes]*3))
        hit,=cards.retrieve_error_fix_cards("",error_text=msg)
        self.assertEqual(hit["hit_count"],3)
        self.assertEqual(hit["id"],row["id"])

    def test_compiled_method_new_and_matched(self):
        src="theorem solution := by omega -- private excerpt"
        action=lambda a,t,m: cards.record_compiled_proof_method(a,t,"9999.0000",src,m)
        mid,=action("prove","A4.claim_1",[])
        self.assertRegex(mid,r"^M-AUTO-\d+$")
        self.assertEqual(action("prove","A4.claim_1",[]),[])
        self.assertEqual(action("refute","A4.claim_2",[{"id":mid}]),[mid])
        self.assertEqual(action("equiv","A4.claim_1 A8.claim_2",[mid]),[mid])
        row=next(m for m in json.loads((self.libs/"library.json").read_bytes())["methods"] if m["id"]==mid)
        self.assertEqual(len(row["proven_variants"]),3)
        self.assertNotIn("private",str(row))
        self.assertIn("omega",row["keywords"])
