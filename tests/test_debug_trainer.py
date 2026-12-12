import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from method_loop import cards, debug_trainer as trainer, registry


class DebugLayerTest(unittest.TestCase):
    def test_projection_counts_and_repeatability(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            methods = root/"methods"
            shutil.copytree(cards.METHODS,methods)
            folder = root/"private"/"sample"
            folder.mkdir(parents=True)
            secret = "withheld synthetic review and model output"
            library = methods/"library.json"
            card_id = registry.load_methods(library)[0]["id"]
            (folder/"meta.json").write_text(json.dumps(dict(target="test",action="formalise",compile_passed=False,
                status="失败",review_status="二审退回",review_issues=["硬编码 "+secret, "常数"],
                learned_cards=[card_id])),encoding="utf8")
            (folder/"runner.log").write_text("429 "+secret)
            with patch.object(cards,"METHODS",methods):
                stats = trainer.train_debug_layer(folder.parent)
                self.assertEqual(stats["rate_limit_failures"],1)
                self.assertEqual(stats["review_categories"]["isolated_arithmetic"],1)
                self.assertEqual(stats["compiled"],0)
                telemetry = next(c for c in registry.summarize_card_telemetry(library)["cards"] if c["id"] == card_id)
                self.assertEqual((telemetry["hits"], telemetry["fail_with_card"]), (1, 1))
                self.assertFalse((folder.parent/".training.lock").exists())
                first = (methods/(trainer.RF+".json")).read_bytes()
                self.assertEqual(stats,trainer.train_debug_layer(folder.parent))
                self.assertEqual(first,(methods/(trainer.RF+".json")).read_bytes())
                self.assertNotIn(secret,first.decode())
                self.assertNotIn(secret,(root/"audits/debug_layer_stats.json").read_text("utf8"))
                ctx = trainer.retrieve_debug_context("formalise","",review_issues="硬编码常数")
                self.assertEqual(ctx[trainer.RF][0]["id"],"RF-ISOLATED-ARITH")

    def test_org_identifier_rejected(self):
        with self.assertRaises(ValueError):
            cards._public({"title":"org-"+"x"*18})

