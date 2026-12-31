import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator
from method_loop.memory_exporter import CATALOG, ROOT, SKILL, memory_files
from method_loop.curate_audits import PRIVATE, read


class MemoryExport(unittest.TestCase):
    def test_published_files_match_sources(self):
        catalog = read(ROOT / CATALOG)
        schema = read(ROOT / "knowledge/catalog_schema.json")
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(catalog)
        files = memory_files(ROOT)
        for name, data in files.items():
            self.assertEqual((ROOT / name).read_text("utf8"), data.decode())
            self.assertIsNone(PRIVATE.search(data.decode()))
        skill = files[SKILL].decode()
        self.assertTrue(skill.startswith("---\nname: lean-audit-memory\ndescription: "))
        for t in catalog["theorems"]:
            self.assertIn(t["full_name"], skill)
            self.assertNotIn(":=", t["signature"])
            self.assertNotRegex(t["signature"], r"\n\s*\|")
        degree_sum = next(t for t in catalog["theorems"] if t["name"] == "degree_sum_twice_edges")
        self.assertIn("fun e => [e.1, e.2]", degree_sum["signature"])
        for key, count in (("benchmark", 80), ("audit", 2240)):
            asset = catalog["semantic_drift"][key]
            self.assertEqual(asset["count"], count)
            self.assertTrue((ROOT / asset["file"]).is_file())
            self.assertIn(asset["file"], skill)
        audit = catalog["semantic_drift"]["audit"]
        self.assertEqual(audit["strict_ok"], 2223)
        self.assertEqual(audit["as_printed_passed"], 10)
        for key in ("submitted", "kernel_verified", "meta_passed"):
            self.assertEqual(audit[key], 2233)
        self.assertIn("2233/2233", skill)
        self.assertIn("640/640", skill)
        self.assertIn("1280/1280", skill)
        summary = read(ROOT / audit["file"])
        self.assertEqual(len(audit["cohorts"]), 8)
        for cohort, row in zip(audit["cohorts"], summary["cohorts"], strict=True):
            self.assertEqual(cohort, {key: row[key] for key in cohort})
        self.assertIn("checkNonVacuousEquiv", skill)
        self.assertEqual(catalog["card_banks"]["proof_methods"]["count"], 615)
        self.assertEqual(catalog["card_banks"]["certified_mathlib_lemmas"]["count"], 2365)
        for card in read(ROOT / "methods/library.json")["methods"]:
            if "source_arxiv" in card:
                self.assertIn("arXiv:" + card["source_arxiv"], skill)
        for bank in catalog["card_banks"].values():
            rows = read(ROOT / bank["file"])
            self.assertEqual(bank["count"], len(rows["methods"] if isinstance(rows, dict) else rows))

    def test_cli_export_and_private_overlap(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("method_loop", "methods", "knowledge", "audits", "benchmarks", "corpus", "lean/MethodLoop"):
                shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
            subprocess.run([sys.executable, "-X", "utf8", "-m", "method_loop", "export-skill"],
                           cwd=root, check=True, capture_output=True)
            self.assertEqual((root/SKILL).read_text("utf8"), (ROOT/SKILL).read_text("utf8"))
            private = root / "fixture"
            path = private / "runs/one/result.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"claims":[{"status":"fail","quote":"MethodLoop.Track1Graph.Hereditary"}]}))
            with self.assertRaisesRegex(ValueError, "overlap"):
                memory_files(root, private)
            lean = root / "lean/MethodLoop/Incomplete.lean"
            for token in ("sorry", "admit"):
                with self.subTest(token=token):
                    lean.write_text(f"theorem incomplete : True := by {token}\n", encoding="utf8")
                    with self.assertRaisesRegex(ValueError, "未完成"):
                        memory_files(root, private)

    def test_query_formats(self):
        args = [sys.executable, "-X", "utf8", "-m", "method_loop", "query", "--action", "prove",
                "--query", "hereditary_minimal_obstruction", "--error", "unknown module"]
        data = json.loads(subprocess.check_output(args+["--format", "json"], cwd=ROOT))
        for key in ("theorems", "method_cards", "error_fix_cards"):
            self.assertTrue(data[key])
        md = subprocess.check_output(args+["--format", "md"], cwd=ROOT, encoding="utf8")
        self.assertEqual(md, subprocess.check_output(args, cwd=ROOT, encoding="utf8"))
        graph = next(r for r in data["method_cards"] if r["id"] == "M-GRAPH-01")
        line = next(line for line in md.splitlines() if line.startswith("- `M-GRAPH-01`："))
        for field, label in (("required_hypotheses", "前提"), ("failure_conditions", "失效边界")):
            self.assertIn(label+"："+"；".join(graph[field]), line)
        self.assertIn("non_hereditary_counterexample", line)
