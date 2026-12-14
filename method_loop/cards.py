"""Public projections of locally compiled artifacts. Never serialize source text."""
import json
import re
from uuid import NAMESPACE_URL, uuid5
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from jsonschema import validate
from .curate_audits import ROOT, PRIVATE, strings
from .sync_lock import acquire

METHODS = ROOT / "methods"
FM = "formalisation_patterns"
EF = "error_fix_cards"
PAPER = r"[0-9]{4}\.[0-9]{4,5}"
CLAIM = r"A[0-9]+\.claim_[0-9]+"
SYMBOLS = ("Finset", "Fintype", "Fin", "Nat", "Int", "Field", "Group", "Ring", "Matrix",
           "Matrix.det", "Matrix.mulVec", "Submodule.span", "Set.range", "Set", "SimpleGraph",
           "ZMod", "Polynomial", "Real.exp", "Real", "Nat.Prime", "List", "Multiset")
TACTICS = ("simp", "simp_all", "norm_num", "omega", "ring", "linarith", "nlinarith",
           "exact_mod_cast", "push_cast", "norm_cast", "change", "convert", "exact", "apply", "rfl", "decide", "trivial", "constructor", "intro", "rw", "cases")
ERRORS = (
    ("import_missing", "unknown module", r"unknown module|object file .*does not exist|bad import"),
    ("api_rename", "unknown identifier", r"unknown identifier"),
    ("api_rename", "unknown constant", r"unknown constant"),
    ("api_rename", "invalid field", r"invalid field"),
    ("type_coercion", "type mismatch", r"type mismatch"),
    ("type_coercion", "failed to synthesize", r"failed to synthesize"),
    ("tactic_failure", "tactic failed", r"tactic.*fail"),
    ("tactic_failure", "unsolved goals", r"unsolved goals"),
    ("guard_violation", "guard violation", r"禁止|禁用|guard violation"),
)
ADVICE = {"import_missing":"核对导入模块及其依赖", "api_rename":"核对声明的名称和命名空间",
          "type_coercion":"对齐参数类型、强制转换与实例", "tactic_failure":"根据剩余目标调整策略",
          "guard_violation":"移除守卫不允许的语法", "other":"对照编译诊断检查声明"}


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _code(src):
    # Drop nested Lean comments before deriving features.
    while "/-" in src:
        src, count = re.subn(r"/-(?:(?!/-|-/)[\s\S])*?-/", " ", src)
        if not count:
            break
    return re.sub(r"--[^\n]*", "", src)


def _terms(src, vocab):
    src = _code(src)
    names = set(re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", src)) & set(vocab)
    names.update(v for k,v in {"ℚ":"Rat","ℕ":"Nat","ℤ":"Int","ℝ":"Real"}.items() if k in src)
    return sorted(names)


def _identity(pattern, value):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("Invalid public identifier")
    return value


def extract_formalisation_card(paper, src, formal, domain=""):
    _identity(PAPER, paper)
    if formal["claims"] == []:
        return None
    src = _code(src)
    symbols = _terms(src, SYMBOLS)
    imports = sorted(set(re.findall(r"(?m)^import (Mathlib(?:\.[A-Za-z][A-Za-z0-9_]*)*)[ \t]*$", src)))
    checklists = [c.get("checklist") or {} for c in formal["claims"]]
    checks = {k for checklist in checklists for k, v in checklist.items() if v}
    junk = " ".join(str(checklist.get("junk_values", "")) for checklist in checklists)
    if not domain:
        domain = ("graph" if "SimpleGraph" in symbols else "nt" if {"ZMod","Nat.Prime"} & set(symbols)
                  else "alg" if {"Group","Field","Ring","Matrix"} & set(symbols) else "other")
    patterns = []
    if "conventions" in checks:
        conventions = [str(c.get("conventions", "")) for c in checklists]
        if "Group" in symbols and "⁻¹" in src and any("共轭" in c or "conjug" in c.lower() for c in conventions):
            patterns.append("用群乘法与逆元明确共轭方向，保留因子次序。")
        if "Fin" in symbols:
            patterns.append("用 Fin 类型编码指标范围，区分维数与最大下标。")
    if "junk_values" in checks:
        if "Field" in symbols and "⁻¹" in src and "≠ 0" in src:
            patterns.append("逆元在零点也有值；用非零前提限定域上参数。")
        elif "Group" in symbols and "≠" in src and "∃" in src:
            patterns.append("用显式存在见证表达不等条件，检查前提何时为空。")
        elif re.search(r"denominator|分母|除数", junk, re.I):
            patterns.append("为分母单列非零条件，核对除法在零点的约定。")
        else:
            patterns.append("检查边界输入及空类型，区分合法实例与空真。")
    return dict(id="FM-"+paper, paper=paper, domain=domain, lean_version="v4.36.0",
                mathlib_imports=imports, mathlib_symbols=symbols,
                modeling_patterns=patterns or ["将结论写为带显式量词的 Prop。"],
                keywords=[domain,*symbols], verified_at=_now())


def _public(card, source=None):
    values = list(strings(card))
    # A quotient separator or a LaTeX command is not a filesystem root.
    # PRIVATE keeps the drive-path and credential checks; supplement it with
    # rooted POSIX paths and UNC/rooted backslash paths with path components.
    paths = re.compile(
        r"(?<![\w./\\])/(?!/)[\w.~+-]+(?:/[\w.~+-]+)*"
        r"|(?<![\w/:])//[\w.~+-]+/[\w.~+-]+"
        r"|(?<![\w\\])\\\\[^\\/\s:*?\"<>|]+[\\/][^\\/\s:*?\"<>|]+"
        r"|(?<![\w\\])\\[^\\/\s:*?\"<>|]+\\[^\\/\s:*?\"<>|]+"
    )
    if any(PRIVATE.search(s) or paths.search(s) for s in values):
        raise ValueError("Private path or credential in card")
    # Even a partial quote must not migrate through an otherwise allowed field.
    windows = {s[i:i+24] for s in values for i in range(len(s)-23)}
    if windows:
        for path in ((source or ROOT.parent)/"runs").glob("*/result.json"):
            for c in _read(path).get("claims", []):
                if c.get("status") != "fail":
                    continue
                for key in ("quote","counterexample","script"):
                    s = c.get(key) or ""
                    if any(s[i:i+24] in windows for i in range(len(s)-23)):
                        raise ValueError("Private claim overlap")


def edit_library(path, schema, edit):
    path = Path(path)
    # Share the publication lock: staging cannot race the privacy/schema gate.
    with acquire(path.parent.parent / ".sync.lock", blocking=True):
        data = _read(path) if path.exists() else ({"version":"1", "methods":[]} if schema=="schema" else [])
        before = json.dumps(data, ensure_ascii=False)
        result = edit(data)
        if json.dumps(data, ensure_ascii=False) != before:
            validate(data, _read(ROOT/"methods"/(schema+".json")))
            tmp = None
            try:
                with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as f:
                    tmp = Path(f.name)
                    f.write((json.dumps(data, indent=2, ensure_ascii=False)+"\n").encode())
                tmp.replace(path)
            finally:
                if tmp:
                    tmp.unlink(missing_ok=True)
        return result


def upsert_formalisation_card(card, path=None):
    if card is None:
        return None
    _public(card)
    def edit(rows):
        for i, old in enumerate(rows):
            if old["id"] == card["id"]:
                if dict(old, verified_at=card["verified_at"]) == card:
                    return None
                rows[i] = card
                break
        else:
            rows.append(card)
        return card["id"]
    return edit_library(path or METHODS/(FM+".json"), FM+"_schema", edit)


def _diagnoses(text):
    lines = text.splitlines()
    diagnostics = [s.split(": error:",1)[-1] for s in lines if ": error:" in s]
    return {(cat,sig) for cat,sig,rx in ERRORS if re.search(rx, "\n".join(diagnostics or lines), re.I)}


def extract_error_fix_cards(prev_errors, prev_src, fixed_src):
    if not prev_errors or not prev_src or prev_src == fixed_src:
        return []
    text = prev_errors if isinstance(prev_errors,str) else "\n".join(prev_errors)
    def features(s):
        return set(_terms(s, SYMBOLS+TACTICS)) | set(re.findall(
            r"(?m)^import (Mathlib(?:\.[A-Za-z][A-Za-z0-9_]*)*)[ \t]*$", _code(s)))
    before, after = map(features,(prev_src,fixed_src))
    delta = ("；移除："+", ".join(sorted(before-after)) if before-after else "") + (
             "；引入："+", ".join(sorted(after-before)) if after-before else "")
    return [dict(id="EF-"+cat.upper()+"-"+uuid5(NAMESPACE_URL,sig+delta).hex[:12].upper(), error_signature=sig, category=cat,
                 fix_pattern=ADVICE[cat]+delta, keywords=[cat,sig,*sorted(after-before)],
                 hit_count=1, verified_at=_now())
            for cat,sig in sorted(_diagnoses(text) or {("other","compiler error")})]


def upsert_error_fix_cards(cards, path=None):
    def edit(rows):
        for card in cards:
            _public(card)
            old = next((r for r in rows if r["id"]==card["id"]), {})
            new = dict(card, hit_count=old.get("hit_count",0)+1)
            if old:
                old.update(new)
            else:
                rows.append(new)
        return [c["id"] for c in cards]
    return edit_library(path or METHODS/(EF+".json"), EF+"_schema", edit)


def record_compiled_proof_method(action, target, paper, src, matched_methods, path=None):
    _identity(PAPER,paper)
    _identity("prove|refute|equiv",action)
    _identity(CLAIM+(" "+CLAIM if action=="equiv" else ""),target)
    task = "official:"+action+":"+target
    steps = [t for t in _terms(src, TACTICS) if t in TACTICS]
    summary = action+" · "+(", ".join(steps) or "证明项")
    variant = dict(task_id=task, lean_theorem="Sub.S0.solution", summary=summary, verified_at=_now())
    _public(variant)
    ids = {m["id"] if isinstance(m,dict) else m for m in matched_methods}
    def edit(data):
        rows = data["methods"]
        hits = [r for r in rows if r["id"] in ids]
        if not hits:
            hits = [r for r in rows if any(v["task_id"]==task for v in r.get("proven_variants",[]))]
        if not hits:
            n = 1+max((int(r["id"][7:]) for r in rows if r["id"].startswith("M-AUTO-")), default=0)
            card = dict(id="M-AUTO-"+str(n), track="official", name=summary,
                        bottleneck_pattern="匹配冻结目标的方向与假设", core_transformation=summary,
                        required_hypotheses=["使用冻结模块的定义"], failure_conditions=["目标或模块版本改变"],
                        variant_directions=[], lean_theorems=["Sub.S0.solution"], lean_counterexamples=[],
                        keywords=["Lean",action,*steps])
            rows.append(card)
            hits.append(card)
        changed = []
        for r in hits:
            vs = r.setdefault("proven_variants",[])
            existing = next((v for v in vs if v["task_id"]==task), None)
            if not existing:
                vs.append(variant.copy())
            elif existing.get("summary") != summary:
                existing.update(variant)
            else:
                continue
            changed.append(r["id"])
        return changed
    return edit_library(path or METHODS/"library.json","schema",edit)


def _retrieve(key,text,k,diagnoses=()):
    tokens = lambda s: set(re.findall(r"[\w]+",s.casefold()))
    query = tokens(text)
    def score(c):
        return len(query & tokens(" ".join([c["id"], *c["keywords"], c.get("fix_pattern","")]))) + 100*((c.get("category"),c.get("error_signature")) in diagnoses)
    scored = [(score(c),c) for c in _read(METHODS/(key+".json"))]
    return [c for n,c in sorted(scored,key=lambda p:(-p[0],p[1]["id"])) if n][:max(0,k)]


def retrieve_formalisation_cards(query_text, top_k=3):
    return _retrieve(FM,query_text,top_k)


def retrieve_error_fix_cards(query_text, error_text="", top_k=4):
    return _retrieve(EF,query_text+" "+error_text,top_k,_diagnoses(error_text))


def card_stats():
    return dict(review_fidelity_cards=len(_read(METHODS/"review_fidelity_cards.json")),
                method_cards=len(_read(METHODS/"library.json")["methods"]),
                formalisation_cards=len(_read(METHODS/(FM+".json"))),
                error_fix_cards=len(_read(METHODS/(EF+".json"))))


def backfill_from_submissions(submissions_dir, *, on_verified=None, require_review_passed=False):
    by_paper, verified = {}, []
    for path in sorted(Path(submissions_dir).glob("*/meta.json"),key=lambda p:(p.stat().st_mtime_ns,p.name,str(p))):
        m = _read(path)
        if not (m.get("action")=="formalise" and m.get("guard_passed") is True and m.get("compile_passed") is True):
            continue
        if m.get("review_passed") is False or m.get("review_status") == "二审退回":
            continue
        if require_review_passed and m.get("review_passed") is not True:
            continue
        formal = _read(path.with_name("formal.json"))
        if formal["claims"] == []:
            continue
        src = path.with_name("formal.lean").read_text(encoding="utf-8-sig")
        # The stored compiled snapshot must agree with both current files.
        snapshot = "```json\n"+json.dumps(formal,ensure_ascii=False,indent=2)+"\n```\n\n```lean\n"+src.rstrip()+"\n```\n"
        if (path.with_name("submission.md").read_text(encoding="utf-8-sig") != snapshot or
                path.with_name("solution.lean").read_text(encoding="utf-8-sig") != src):
            continue
        card = extract_formalisation_card(m["target"],src,formal)
        by_paper[m["target"]] = card
        verified.append((m, card["id"]))
    changed = sorted(k for card in by_paper.values() if (k := upsert_formalisation_card(card)))
    if on_verified is not None:
        for m, card_id in verified:
            on_verified(m, card_id)
    return changed
