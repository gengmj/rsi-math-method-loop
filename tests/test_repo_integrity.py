"""Public-snapshot acceptance tests; the private workspace is not required."""
import codecs
import csv
import json
import subprocess
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator
from method_loop.curate_audits import (ROOT, ISSUE, METRICS, PATTERNS, PRIVATE, TOPICS,
                                       project, read, render, strings)
from method_loop import registry


def load(rel):
    return read(ROOT / rel)


class PublicSnapshot(unittest.TestCase):
    def test_schemas(self):
        for schema, data in (("schema", "library"), ("audit_patterns_schema", "audit_patterns")):
            spec = load("methods/" + schema + ".json")
            Draft202012Validator.check_schema(spec)
            Draft202012Validator(spec).validate(load("methods/" + data + ".json"))
        cards = load("methods/audit_patterns.json")
        self.assertCountEqual([r["topic"] for r in cards], TOPICS)
        for r in cards:
            name, _, procedure, boundary = PATTERNS[r["topic"]]
            self.assertEqual((r["name"], r["procedure"], r["boundary"]), (name, procedure, boundary))
            self.assertLessEqual(r["matching_kit_papers"], r["kit_papers"])

    def test_public_field_boundary_and_counts(self):
        papers = load("audits/manifest.json")
        counts = Counter()
        manifest = {r["record"]: r for r in papers}
        self.assertEqual(len(manifest), len(papers))
        self.assertEqual(len(papers), 106)
        for r in papers:
            base = {"record", "topic", "claim_counts", "evidence_level", "submit_url"}
            c = r["claim_counts"]
            self.assertEqual(set(c), {"pass", "fail", "untestable"})
            self.assertTrue(all(type(v) is int and v >= 0 for v in c.values()))
            counts.update(c)
            if c["fail"]:
                self.assertEqual(r["evidence_level"], "clue_pending_lean_l0_l1")
            else:
                base.update(("paper", "title", "citations", "status", "tokens", "cost_usd"))
                self.assertRegex(r["paper"], r"^\d{4}\.\d{4,5}$")
            self.assertEqual(set(r), base)
            self.assertTrue(r["submit_url"] is None or ISSUE.fullmatch(r["submit_url"]))
        self.assertEqual(counts, {"pass": 122, "fail": 79, "untestable": 22})
        claims = load("audits/verified_pass_claims.json")
        self.assertEqual(len({(r["record"], r["ordinal"]) for r in claims}), len(claims))
        self.assertEqual(len(claims), 120)
        self.assertEqual(sum("script" in r for r in claims), 80)
        for r in claims:
            p = manifest[r["record"]]
            c = p["claim_counts"]
            self.assertIn(r["ordinal"], range(1, sum(c.values()) + 1))
            self.assertEqual(r["status"], "pass")
            self.assertIs(r["local_validation"], True)
            fields = {"record", "ordinal", "status", "local_validation"}
            if not c["fail"]:
                fields.update(("paper", "label"))
                self.assertEqual(r["paper"], p["paper"])
                if not c["untestable"]:
                    fields.update(("instances_tested", "script"))
            self.assertEqual(set(r), fields)

    def test_ledger_reconciles(self):
        data = load("audits/token_cost_summary.json")
        path = ROOT / "audits/token_cost_summary.csv"
        self.assertTrue(path.read_bytes().startswith(codecs.BOM_UTF8))
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows, [{k: str(v) for k, v in r.items()} for r in data["papers"]])
        self.assertEqual(len(set(r["record"] for r in rows)), 105)
        manifest = {r["record"]: r for r in load("audits/manifest.json")}
        for r in data["papers"]:
            self.assertEqual(set(r), {"record", "sessions", "cost_usd", *METRICS})
            p = manifest[r["record"]]
            if "tokens" in p:
                self.assertEqual((p["tokens"], p["cost_usd"]), (r["total_tokens"], r["cost_usd"]))
        for k in ("cost_usd", "sessions", *METRICS):
            self.assertEqual(sum(Decimal(r[k]) for r in rows), Decimal(str(data["opencode"][k])))
        for k in METRICS:
            self.assertEqual(data["combined"][k], data["agy"].get(k, 0) + data["opencode"][k])
        self.assertIsNone(data["agy"]["cost_usd"])

    def test_public_tree_privacy(self):
        # Tracked plus new publishable files, not .git history, local caches or ignored builds.
        paths = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT)
        for raw in paths.split(b"\0"):
            if raw:
                path = ROOT / raw.decode()
                texts = strings(read(path)) if path.suffix == ".json" else [path.read_text(encoding="utf-8-sig")]
                self.assertFalse(any(PRIVATE.search(s) for s in texts), path.relative_to(ROOT))

    def test_tainted_private_input_is_not_republished(self):
        # One synthetic mixed-status paper per topic. Inject prose under *allowed*
        # input keys too: filtering only fields named "counterexample" is insufficient.
        marker = "PRIVATE_TEST_SENTINEL"
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            def save(rel, obj):
                p = src / rel
                p.parent.mkdir(exist_ok=True, parents=True)
                p.write_text(json.dumps(obj), encoding="utf-8")
            state, kit, billing = {}, [], {}
            for i, topic in enumerate(TOPICS):
                pid = f"0000.{i:04d}"
                state[pid] = {"topic": topic, "title": marker}
                kit.append(dict(paper=pid, topic=topic, examples=[dict(technique=PATTERNS[topic][1] + marker)]))
                billing[pid] = dict.fromkeys(("sessions", *METRICS, "cost_usd"), 0)
                save(f"runs/{pid}/result.json", dict(paper=pid, title=marker, claims=[
                    dict(status="fail", counterexample=marker, quote=marker),
                    dict(status="pass", label=marker, instances_tested=marker, script=marker)]))
                save(f"runs/{pid}/meta.json", dict(paper=pid, validation_passed=True))
            save("state.json", dict(papers=state))
            save("paper-audit-method-kit/methods/library.json", dict(methods=kit))
            summary = dict(next(iter(billing.values())), paper_count=len(billing))
            save("token_usage.json", dict(opencode=dict(papers=billing, summary=summary),
                 agy=dict(summary=dict(conversations=1, **dict.fromkeys(METRICS, 0))),
                 combined=dict(opencode_cost_usd=0, **dict.fromkeys(METRICS, 0))))
            output = project(src, {})
            self.assertFalse(any(marker.encode() in b for b in render(output).values()))
            output["audits/manifest.json"][0]["title"] = "Q:" + "/private/testfile"
            with self.assertRaises(ValueError):
                render(output)

    def test_lean_build(self):
        subprocess.run(["lake", "build"], cwd=ROOT / "lean", timeout=240, check=True)

    def test_registry_two_directions(self):
        index = {t["full_name"] for t in registry.index_lean_theorems()}
        for m in registry.load_methods():
            self.assertTrue(set(m["lean_theorems"] + m["lean_counterexamples"]) <= index)
        forward = registry.retrieve_dual_entry("hereditary_minimal_obstruction hereditary_drop_suffix MethodLoop Track1Graph")
        self.assertEqual(forward["methods"][0]["id"], "M-GRAPH-01")
        q = "augmented graph minimal obstruction 删边 见证"
        anchor = "MethodLoop.Track1Graph.hereditary_minimal_obstruction"
        self.assertNotIn(anchor, {t["full_name"] for t in registry.retrieve_theorems(q)})
        reverse = registry.retrieve_dual_entry(q)
        self.assertIn(anchor, {t["full_name"] for t in reverse["theorems"]})
        self.assertFalse(registry.retrieve_dual_entry("unrelatedxyz")["method_hit"])

    @unittest.skipUnless((ROOT.parent / "runs").is_dir() and (ROOT.parent / "state.json").is_file(),
                         "Private source reconciliation requires the original workspace")
    def test_source_to_public_projection(self):
        rows = load("audits/manifest.json")
        claims = load("audits/verified_pass_claims.json")
        files = sorted((ROOT.parent / "runs").glob("*/result.json"))
        self.assertEqual(len(rows), len(files))
        expected = set()
        public = "\n".join(strings([rows, claims, load("methods/audit_patterns.json")]))
        for f, row in zip(files, rows):
            result = read(f)
            counts = Counter(c["status"] for c in result["claims"])
            self.assertEqual(+Counter(row["claim_counts"]), counts)
            meta = read(f.with_name("meta.json")) if f.with_name("meta.json").exists() else {}
            if "fail" not in counts:
                self.assertEqual((row["paper"], row["title"]), (result["paper"], result["title"]))
            for i, c in enumerate(result["claims"], 1):
                if c["status"] == "pass" and meta.get("validation_passed") is True:
                    expected.add((row["record"], i))
                if c["status"] == "fail":
                    for k in ("quote", "script", "counterexample"):
                        v = c.get(k)
                        if isinstance(v, str) and len(v.strip()) >= 24:
                            self.assertFalse(v.strip() in public, "Private claim content detected")
        self.assertEqual(expected, {(c["record"], c["ordinal"]) for c in claims})

    def test_archived_experiment(self):
        exp = load("experiments/round1_mvp/results.json")
        keys = {(r["group"], r["task_id"]) for r in exp["records"]}
        self.assertEqual(len(keys), 18)
        self.assertEqual(Counter(group for group, _ in keys), dict(G0=6, G1=6, G2=6))
        for r in exp["records"]:
            self.assertIs(r["verified"]["passed"], True)
            self.assertTrue((ROOT / r["solution_rel"]).is_file())
        variants = {(m["id"], v["task_id"]) for m in registry.load_methods() for v in m["proven_variants"]}
        self.assertEqual(variants, {(v["method_id"], v["task_id"]) for v in exp["writebacks"]})
        self.assertEqual(len(variants), 6)


if __name__ == "__main__":
    unittest.main()

