"""Public-snapshot acceptance tests; the private workspace is not required."""
import codecs
import csv
import json
import os
import re
from unittest.mock import patch
import subprocess
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator
from method_loop.curate_audits import (ROOT, ISSUE, METRICS, PATTERNS, PRIVATE, TOPICS,
                                       project, read, render, strings)
from method_loop import cards as learned, registry, optimization, sync_and_push

SOURCE = Path(os.environ.get("AUDIT_SYNC_SOURCE", ROOT.parent))


def load(rel):
    return read(ROOT / rel)


class PublicSnapshot(unittest.TestCase):
    def test_schemas(self):
        for schema, data in (("schema", "library"), ("audit_patterns_schema", "audit_patterns"),
                             ("formalisation_patterns_schema", "formalisation_patterns"),
                             ("review_fidelity_cards_schema", "review_fidelity_cards"),
                             ("error_fix_cards_schema", "error_fix_cards")):
            spec = load("methods/" + schema + ".json")
            Draft202012Validator.check_schema(spec)
            Draft202012Validator(spec).validate(load("methods/" + data + ".json"))
        stats_schema = load("methods/debug_layer_stats_schema.json")
        Draft202012Validator.check_schema(stats_schema)
        stats = load("audits/debug_layer_stats.json")
        Draft202012Validator(stats_schema).validate(stats)
        rules = load("methods/review_fidelity_cards.json")
        self.assertCountEqual(stats["review_categories"], {r["category"] for r in rules})
        # These metrics describe the archived training run, not today's banks.
        # The catalog publishes current bank sizes separately from that snapshot.
        catalog = load("knowledge/catalog.json")
        self.assertEqual(catalog["debug_metrics"], stats)
        for name, rows in (("proof_methods", registry.load_methods()),
                           ("review_fidelity_cards", rules)):
            self.assertEqual(catalog["card_banks"][name]["count"], len(rows))
        self.assertAlmostEqual(stats["compile_pass_rate"], stats["compiled"] / stats["samples"])
        # Only the original category cards carry this run's category totals.
        category_ids = {"RF-ISOLATED-ARITH", "RF-MISSING-DEFS", "RF-QUANTIFIERS",
                        "RF-WITNESS", "RF-SKIPPED-CORE", "RF-CONVENTIONS", "RF-JUNK"}
        self.assertEqual(stats["review_categories"], {
            r["category"]: r["evidence_count"] for r in rules if r["id"] in category_ids
        })
        learned._public(load("audits/debug_layer_stats.json"), SOURCE)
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
        self.assertTrue(papers)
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
        self.assertTrue(all(sum(r["claim_counts"].values()) > 0 for r in papers))
        claims = load("audits/verified_pass_claims.json")
        self.assertEqual(len({(r["record"], r["ordinal"]) for r in claims}), len(claims))
        self.assertLessEqual(len(claims), counts["pass"])
        self.assertEqual(sum("script" in r for r in claims), sum(
            r["claim_counts"]["pass"] for r in papers if r["evidence_level"] == "pass_verified"
            and not r["claim_counts"]["untestable"]))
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
        self.assertFalse(path.read_bytes().startswith(codecs.BOM_UTF8))
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows, [{k: str(v) for k, v in r.items()} for r in data["papers"]])
        self.assertEqual(len(set(r["record"] for r in rows)), data["opencode"]["paper_count"])
        manifest = {r["record"]: r for r in load("audits/manifest.json")}
        for r in data["papers"]:
            self.assertEqual(set(r), {"record", "sessions", "cost_usd", *METRICS})
            if r["record"].startswith("P"):
                self.assertRegex(r["record"], r"^P[0-9]{3,}$")
                self.assertNotIn(r["record"], manifest)
                continue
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
        local = re.compile(
            r"(?i)users[\\/]|admin(?:istrator)\b|backups[\\/]|论文\s*审计|研究\s*方向|"
            r"auto[-_]research[-_]mimo|\b(?:user|personal|account|org)[_-]?id\b|"
            r"[\w.-]+@[\w.-]+\.[a-z]{2,}"
        )
        withheld = set()
        for result in (SOURCE/"runs").glob("*/result.json"):
            for claim in read(result)["claims"]:
                if claim["status"] == "fail":
                    for field in ("counterexample", "quote", "script"):
                        value = claim.get(field)
                        if isinstance(value, str) and len(value.strip()) >= 24:
                            withheld.add(value.strip())
        for raw in paths.split(b"\0"):
            if raw:
                path = ROOT / raw.decode()
                data = path.read_bytes()
                if path.suffix.lower() in {".py", ".json", ".md"}:
                    self.assertFalse(data.startswith(codecs.BOM_UTF8), path.relative_to(ROOT))
                    self.assertFalse(b"\r" in data, path.relative_to(ROOT))
                text = data.decode("utf-8")
                texts = strings(json.loads(text)) if path.suffix == ".json" else [text]
                content = "\n".join(texts)
                self.assertFalse(local.search(raw.decode()) or local.search(content), path.relative_to(ROOT))
                self.assertFalse(PRIVATE.search(content), path.relative_to(ROOT))
                self.assertFalse(any(v in content for v in withheld), path.relative_to(ROOT))

    def test_paper_cards_publish_only_public_evidence(self):
        cards = [c for c in registry.load_methods() if "source_arxiv" in c]
        lemmas = [r for r in load("methods/certified_mathlib_lemmas.json")
                  if r["domain"].startswith("paper_")]
        self.assertEqual((len(cards), len(lemmas)), (512, 2048))
        refs = Counter(v["lean_theorem"] for c in cards for v in c["proven_variants"])
        self.assertEqual(refs, Counter(r["name"] for r in lemmas))
        for card in cards:
            self.assertEqual(set(card), {
                "id", "track", "name", "source_arxiv", "bottleneck_pattern", "core_transformation",
                "required_hypotheses", "failure_conditions", "variant_directions", "lean_theorems",
                "lean_counterexamples", "keywords", "proven_variants",
            })
            self.assertEqual(card["lean_counterexamples"], [])
            self.assertEqual(card["lean_theorems"], [])
            for variant in card["proven_variants"]:
                self.assertEqual(set(variant), {"task_id", "lean_theorem", "summary", "verified_at"})
        forbidden = re.compile(
            r"(?i)https?://|source_(?:file|target)|audit_boundaries|clue_pending|\bL[01]\s+fail|"
            r"\b(?:bug|fail|failed|counterexample|unconfirmed)\b|反例|证伪|待核|漏洞|错误|失败"
        )
        for obj in [*cards, *lemmas, load("audits/semantic_drift_audit_summary.json")]:
            self.assertFalse(any(forbidden.search(s) for s in strings(obj)), obj.get("id", "audit"))
        public_only = re.compile(
            r"(?i)\b(?:users|admin(?:istrator))\b|/[cef]/|paper_audit\.json|runs[\\/][^\s]+[\\/]result\.json"
        )
        for path in ("methods/library.json", "methods/certified_mathlib_lemmas.json",
                     "audits/semantic_drift_audit_summary.json", "knowledge/catalog.json",
                     "skills/lean-audit-memory/SKILL.md", "README.md", *ROOT.glob("docs/**/*.md")):
            self.assertNotRegex((ROOT / path).read_text(encoding="utf8"), public_only)

    def test_learned_card_privacy(self):
        for key in (learned.FM, learned.EF, "review_fidelity_cards"):
            rows = load("methods/"+key+".json")
            self.assertEqual(len(rows), len({r["id"] for r in rows}))
            learned._public(rows, SOURCE)
        for card in registry.load_methods():
            if card["id"].startswith("M-AUTO-"):
                learned._public(card,SOURCE)
            for variant in card.get("proven_variants",[]):
                if variant["task_id"].startswith("official:"):
                    learned._public(variant,SOURCE)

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

    def test_project_reconciles_private_opencode_lean_ledger(self):
        with TemporaryDirectory() as tmp:
            src = Path(tmp)

            def save(rel, obj):
                path = src / rel
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_text(json.dumps(obj), encoding="utf-8")

            state, kit = {}, []
            for i, topic in enumerate(TOPICS):
                pid = f"0000.{i:04d}"
                state[pid] = {"topic": topic}
                kit.append(dict(paper=pid, topic=topic, examples=[dict(technique=PATTERNS[topic][1])]))
                save(f"runs/{pid}/result.json", dict(paper=pid, title="Synthetic paper",
                                                     claims=[dict(status="untestable")]))
            save("state.json", dict(papers=state))
            save("paper-audit-method-kit/methods/library.json", dict(methods=kit))

            bill = dict(sessions=1, cost_usd=0.1, **dict.fromkeys(METRICS, 2))
            agy = dict(conversations=1, **dict.fromkeys(
                ("steps", "total_tokens", "input_tokens", "cache_read_tokens", "output_tokens"), 3))
            lean = dict(cost_usd=0.2, **dict.fromkeys(METRICS, 4))
            usage = dict(opencode=dict(papers={"0000.0000": bill}, summary=dict(bill, paper_count=1)),
                         agy=dict(summary=agy), opencode_lean=dict(summary=lean),
                         workbuddy=dict(summary=dict.fromkeys(METRICS, 5)),
                         codex=dict(summary=dict.fromkeys(METRICS, 6)))
            public = {k: bill[k] + agy.get(k, 0) for k in METRICS}
            usage["combined"] = {k: sum(engine["summary"].get(k, 0) for engine in usage.values())
                                 for k in METRICS}
            # The private total is rounded; 0.1 + 0.2 is not exactly 0.3 in binary.
            usage["combined"]["opencode_cost_usd"] = 0.3
            save("token_usage.json", usage)
            output = project(src, {})
            self.assertEqual(output["audits/token_cost_summary.json"]["combined"],
                             dict(public, opencode_cost_usd=0.1))

            for field in ("cost_usd", *METRICS):
                with self.subTest(field=field):
                    usage["opencode_lean"]["summary"] = dict(lean, **{field: lean[field] + 1})
                    save("token_usage.json", usage)
                    with self.assertRaisesRegex(ValueError, "^Ledger totals do not reconcile$"):
                        project(src, {})

    def test_lean_build(self):
        subprocess.run(["lake", "build"], cwd=ROOT / "lean", timeout=240, check=True)
        names = [t["full_name"] for t in registry.index_lean_theorems()
                  ]
        self.assertTrue(names)
        source = "import MethodLoop\n" + "\n".join("#print axioms " + n for n in names)
        report = subprocess.check_output(["lake", "env", "lean", "--stdin"], input=source,
                                         cwd=ROOT/"lean", encoding="utf8", timeout=60)
        for name in names:
            self.assertIn("'" + name + "'", report)
        for deps in re.findall(r"depends on axioms: \[(.*?)\]", report, re.S):
            self.assertLessEqual(set(re.split(r",\s*", deps)), {"propext", "Classical.choice", "Quot.sound"})


    def test_registry_two_directions(self):
        index = {t["full_name"] for t in registry.index_lean_theorems()}
        certified = {row["name"] for row in load("methods/certified_mathlib_lemmas.json")
                     if row["standalone_certified"] is True}
        # Preserve two pre-existing historical external references exactly. They
        # are neither local kernel declarations nor members of the certified pool.
        historical_external = {"M-PROB-02": {"audit_KL_nonneg", "audit_protocol_composition"}}
        for m in registry.load_methods():
            if m["track"] == "official":
                self.assertTrue(m["id"].startswith("M-AUTO-"))
                self.assertEqual(m["lean_theorems"], ["Sub.S0.solution"])
                self.assertTrue(m["proven_variants"])
            else:
                refs = set(m["lean_theorems"] + m["lean_counterexamples"])
                local = {name for name in refs if name.startswith("MethodLoop.")}
                self.assertLessEqual(local, index)
                external = refs - local
                legacy = historical_external.get(m["id"], set())
                self.assertLessEqual(external - legacy, certified)
                if legacy:
                    self.assertEqual(external, legacy)
        forward = registry.retrieve_dual_entry("hereditary_minimal_obstruction hereditary_drop_suffix MethodLoop Track1Graph")
        self.assertEqual(forward["methods"][0]["id"], "M-GRAPH-01")
        q = "augmented graph minimal obstruction 删边 见证"
        anchor = "MethodLoop.Track1Graph.hereditary_minimal_obstruction"
        self.assertNotIn(anchor, {t["full_name"] for t in registry.retrieve_theorems(q)})
        reverse = registry.retrieve_dual_entry(q)
        self.assertIn(anchor, {t["full_name"] for t in reverse["theorems"]})
        self.assertFalse(registry.retrieve_dual_entry("unrelatedxyz")["method_hit"])

    @unittest.skipUnless((SOURCE / "runs").is_dir() and (SOURCE / "state.json").is_file(),
                         "Private source reconciliation requires the original workspace")
    def test_source_to_public_projection(self):
        rows = load("audits/manifest.json")
        claims = load("audits/verified_pass_claims.json")
        files = sorted((SOURCE / "runs").glob("*/result.json"))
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

    def test_optimization_tables(self):
        data = load(sync_and_push.COMPARISON)
        self.assertEqual(set(data), {"round1_mvp", "real_audit"})
        self.assertFalse(any(PRIVATE.search(v) for v in strings(data)))
        rows = data["round1_mvp"]
        records = load("experiments/round1_mvp/results.json")["records"]
        for row in rows:
            rs = [r for r in records if r["group"] == row["group"]]
            self.assertEqual(row["values"]["tokens"], sum(r["tokens"]["total_tokens"] for r in rs))
            self.assertAlmostEqual(row["values"]["steps"], sum(r["tokens"]["steps"] for r in rs)/len(rs))
            self.assertAlmostEqual(row["values"]["seconds"], sum(r["elapsed_sec"] for r in rs)/len(rs))
            self.assertAlmostEqual(row["values"]["usd"], sum(r["tokens"]["cost_usd"] for r in rs))
        readme = (ROOT/"README.md").read_text(encoding="utf8")
        self.assertIn(optimization.markdown(data), readme)
        for row, expected in zip(rows[1:], [(-7.7,-8.3,-19.7,-10.3),(-14.5,-17.0,-26.5,-21.3)]):
            for k, pct in zip(optimization.KEYS, expected):
                self.assertEqual(round(row["savings"][k], 1), pct)
                self.assertIn(f'{row["cells"][k]} ({pct:.1f}%)', readme)
        self.assertEqual(sum(r["n"] for r in data["real_audit"]), len(load("audits/manifest.json")))
        if (SOURCE/"runs").is_dir():
            self.assertEqual(data, optimization.comparison(SOURCE))

    def test_missing_measurements_and_nonempty_cohorts(self):
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            for pid, meta in [("a", {}), ("b", {"method_loop_used": True, "elapsed_sec": 4}),
                              ("c", {"runner": "codex", "method_loop_used": True})]:
                folder = src/"runs"/pid
                folder.mkdir(parents=True)
                (folder/"result.json").touch()
                (folder/"meta.json").write_text(json.dumps(meta))
            bills = {k: dict(steps=n, total_tokens=n, cost_usd=0, first_ts=1000, last_ts=9000)
                     for k, n in [("a", 10), ("b", 5), ("c", 100)]}
            (src/"token_usage.json").write_text(json.dumps(dict(opencode=dict(papers=bills))))
            base, opt = optimization.comparison(src)["real_audit"]
            self.assertEqual([base["n"], opt["n"], opt["coverage"]["steps"]], [1, 2, 1])
            self.assertEqual(opt["savings"], dict(steps=-50, tokens=-50, seconds=-50, usd=None))

    def test_duration_filter_boundaries(self):
        self.assertEqual(optimization.duration_fence([400]*8+[1200,13640]), 1200)
        self.assertEqual(optimization.duration_fence([500]*8+[1400,13640]), 2000)
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            (src/"token_usage.json").write_text(json.dumps({"opencode":{"papers":{}}}))
            for i, seconds in enumerate([400]*8+[1200,13640,0]):
                path = src/"runs"/str(i)
                path.mkdir(parents=True)
                (path/"result.json").touch()
                (path/"meta.json").write_text(json.dumps({"elapsed_sec": seconds}))
            row = optimization.comparison(src)["real_audit"][0]
            self.assertEqual(row["n"], 11)
            self.assertEqual(row["coverage"]["seconds"], 9)
            self.assertEqual(row["duration_outliers_excluded"], 1)
            self.assertEqual(row["median_seconds"], 400)
            self.assertAlmostEqual(row["values"]["seconds"], 4400/9)

    def test_promoted_theorem_lookup(self):
        entries = [t for t in registry.index_lean_theorems()
                   if t["file"] == "AuditedTheorems.lean" and t["kind"] == "theorem"]
        self.assertGreaterEqual(len(entries), 10)
        for t in entries:
            found = registry.retrieve_dual_entry(t["full_name"])
            self.assertEqual(found["theorems"][0]["full_name"], t["full_name"])
            self.assertTrue(any(t["full_name"] in m["lean_theorems"] for m in found["methods"]))

    def test_publication_requires_passing_gate(self):
        with self.assertRaises(ValueError):
            sync_and_push.sync(SOURCE, True, True, {})
        with TemporaryDirectory() as tmp, patch.object(sync_and_push, "ROOT", Path(tmp)), patch.object(sync_and_push, "memory_files", return_value={}), patch.object(
                sync_and_push, "curated_files", return_value={}), patch.object(sync_and_push, "comparison",
                return_value={"real_audit":[{"n":1},{"n":0,"savings":{}}],"round1_mvp":[]}), patch.object(
                sync_and_push, "atomic"), patch.object(sync_and_push, "update_readme", return_value=""), patch.object(
                sync_and_push.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "tests")), patch.object(
                sync_and_push, "git") as git:
            (Path(tmp)/"README.md").touch()
            with self.assertRaises(subprocess.CalledProcessError):
                sync_and_push.sync(SOURCE, False, True, {})
            git.assert_not_called()

    def test_release_and_retry_without_network(self):
        # Exercise real staging, but simulate revisions and transport without creating commits.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = lambda *args: subprocess.check_output(["git", *args], cwd=root, encoding="utf8").rstrip("\n")
            run("init", "-q", "-b", "main")
            run("config", "core.autocrlf", "false")
            (root/"README.md").write_text(optimization.START+"\n"+optimization.END)
            (root/".gitignore").write_text(".sync.lock\n")
            (root/"audits").mkdir()
            run("add", ".")
            head = upstream = run("write-tree")
            run("remote", "add", "origin", sync_and_push.REMOTE)
            calls = []

            def local_git(*args):
                nonlocal head, upstream
                if args == ("rev-parse", "HEAD"):
                    return head
                if args == ("rev-parse", "origin/main"):
                    return upstream
                if args[0] == "ls-tree":
                    return run(*[head if part == "HEAD" else part for part in args])
                if args[0] == "status":
                    # The temporary branch is unborn. Compare staged and working
                    # files to the last snapshot and include untracked files.
                    changed = run("diff", "--name-only", "-z", head)
                    new = run("ls-files", "--others", "--exclude-standard", "-z")
                    return "".join(" M " + p + "\0" for p in (changed + new).split("\0") if p)
                if args[0] == "commit":
                    self.assertEqual(args[1], "-m")
                    tree = run("write-tree")
                    self.assertNotEqual(tree, head)
                    self.assertEqual(run("diff", "--name-only", tree), "")
                    head = tree
                    return ""
                if "push" not in args:
                    return run(*args)
                self.assertEqual(args, ("-c", "http.sslBackend=openssl", "push", "origin", "main"))
                calls.append(args)
                if len(calls) == 1:
                    raise RuntimeError("simulated transport failure")
                upstream = head
            fixture = load(sync_and_push.COMPARISON)
            # The nested unittest gate is covered by the failure test; avoid recursion.
            with patch.object(sync_and_push, "memory_files", return_value={"knowledge/catalog.json": b"{}"}), patch.object(sync_and_push, "ROOT", root), patch.object(sync_and_push, "git", local_git), patch.object(
                    sync_and_push, "curated_files", return_value={}), patch.object(
                    sync_and_push, "comparison", return_value=fixture), patch.object(
                    sync_and_push, "run_gate"):
                with self.assertRaisesRegex(RuntimeError, "transport failure"):
                    sync_and_push.sync(SOURCE, False, True, {})
                self.assertNotEqual(head, upstream)
                commit = head
                out = {}
                sync_and_push.sync(SOURCE, False, True, out)
                self.assertTrue(out["pushed"])
                self.assertEqual(out["commit"], commit)
                sync_and_push.sync(SOURCE, False, True, {})
                (root/"unreviewed.txt").touch()
                with self.assertRaisesRegex(ValueError, "Unreviewed"):
                    sync_and_push.sync(SOURCE, False, True, {})
                self.assertEqual(len(calls), 2)

    def test_archived_experiment(self):
        exp = load("experiments/round1_mvp/results.json")
        keys = {(r["group"], r["task_id"]) for r in exp["records"]}
        self.assertEqual(len(keys), 18)
        self.assertEqual(Counter(group for group, _ in keys), dict(G0=6, G1=6, G2=6))
        for r in exp["records"]:
            self.assertIs(r["verified"]["passed"], True)
            self.assertTrue((ROOT / r["solution_rel"]).is_file())
        variants = {(m["id"], v["task_id"]) for m in registry.load_methods() for v in m.get("proven_variants", [])}
        self.assertEqual({v for v in variants if v[1] in {task for _, task in keys}},
                         {(v["method_id"], v["task_id"]) for v in exp["writebacks"]})
        self.assertEqual(len(exp["writebacks"]), 6)


if __name__ == "__main__":
    unittest.main()

