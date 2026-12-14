"""Evaluation harness: test cases, cross-engine agreement and literature validation.

    python evaluation/run_evaluation.py

Writes into evaluation/results/: cases_results.csv, literature_results.csv, summary.json, summary.md.

Method
  * Every case has an expected result written by hand from the domain (see cases.csv).
  * The three engines (rules, ontology, graph) answer independently. A case passes when all
    three engines match the expected result. Agreement is measured separately: the three
    engines return the same answer, whatever that answer is.
  * Literature validation compares the model's structural prediction with effects reported
    after wolves returned to Yellowstone (see literature.csv and data/sources.csv).
"""
from __future__ import annotations

import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from kb import KnowledgeBase, UnknownSpeciesError, ask, assert_link, predict_return, remove_species  # noqa: E402
from kb.engines import ENGINES  # noqa: E402

RESULTS = ROOT / "results"


def fmt(items) -> str:
    items = sorted(items)
    return ";".join(items) if items else "-"


def norm_query(op: str, raw) -> str:
    """Render an engine answer in the same text form as the expected column."""
    if op in ("competes",):
        return fmt("%s+%s" % tuple(sorted(p)) for p in raw)
    if op == "sole_control":
        return fmt("%s>%s" % p for p in raw)
    return fmt(raw)


def run_query(engine, kb, op, args):
    return norm_query(op, engine.indirect(kb, args) if op == "indirect" else getattr(engine, op)(kb))


def run_removal(engine, kb, names):
    after_kb = kb.without(names)
    rel = engine.uncontrolled(after_kb) - engine.uncontrolled(kb)
    exp = engine.exposed(after_kb) - engine.exposed(kb)
    cut = engine.cut_off(after_kb) - engine.cut_off(kb)
    return "released=%s|exposed=%s|cut_off=%s|impact=%d" % (fmt(rel), fmt(exp), fmt(cut), len(rel) + len(exp) + len(cut))


def run_assert(engine, kb, eater, eaten):
    return "reject" if engine.violations(kb.with_link(eater, eaten)) else "accept"


def evaluate_cases(kb):
    rows = []
    with open(ROOT / "cases.csv", newline="", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            t0 = time.perf_counter()
            outputs = {}
            if c["expected"] == "error":
                try:
                    if c["operation"] == "remove":
                        remove_species(kb, c["args"].split(";"))
                    elif c["operation"] == "assert":
                        assert_link(kb, *c["args"].split(";"))
                    else:
                        ask(kb, c["operation"], c["args"])
                    got = "no error"
                except UnknownSpeciesError as e:
                    got = "error"
                outputs = {"system": got}
            else:
                for e in ENGINES:
                    if c["operation"] == "remove":
                        outputs[e.name] = run_removal(e, kb, c["args"].split(";"))
                    elif c["operation"] == "assert":
                        outputs[e.name] = run_assert(e, kb, *c["args"].split(";"))
                    else:
                        outputs[e.name] = run_query(e, kb, c["operation"], c["args"])
            vals = list(outputs.values())
            rows.append({
                **c,
                **{"out_" + k: v for k, v in outputs.items()},
                "passed": all(v == c["expected"] for v in vals),
                "engines_agree": len(set(vals)) == 1,
                "ms": round((time.perf_counter() - t0) * 1000, 1),
            })
    return rows


def evaluate_literature(kb):
    rows = []
    with open(ROOT / "literature.csv", newline="", encoding="utf-8") as f:
        for v in csv.DictReader(f):
            predicted = predict_return(kb, v["predator"])[v["species"]]
            if predicted == "none":
                verdict = "not predicted"
            elif predicted == v["observed"]:
                verdict = "match"
            else:
                verdict = "contradiction"
            rows.append({**v, "predicted": predicted, "verdict": verdict})
    return rows


def summarise(case_rows, lit_rows):
    by_cat = defaultdict(lambda: [0, 0, 0])
    for r in case_rows:
        c = by_cat[r["category"]]
        c[0] += 1
        c[1] += r["passed"]
        c[2] += r["engines_agree"]
    cats = {k: {"cases": v[0], "passed": v[1], "agree": v[2]} for k, v in by_cat.items()}
    total = {"cases": len(case_rows), "passed": sum(r["passed"] for r in case_rows),
             "agree": sum(r["engines_agree"] for r in case_rows)}
    verdicts = defaultdict(int)
    for r in lit_rows:
        verdicts[r["verdict"]] += 1
    predicted = verdicts["match"] + verdicts["contradiction"]
    lit = {"expectations": len(lit_rows), "match": verdicts["match"], "contradiction": verdicts["contradiction"],
           "not_predicted": verdicts["not predicted"],
           "accuracy_when_predicted": round(verdicts["match"] / predicted, 2) if predicted else None,
           "coverage": round(predicted / len(lit_rows), 2) if lit_rows else None}
    return {"by_category": cats, "total": total, "literature": lit}


def write_outputs(case_rows, lit_rows, summary):
    RESULTS.mkdir(exist_ok=True)
    for name, rows in (("cases_results.csv", case_rows), ("literature_results.csv", lit_rows)):
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with open(RESULTS / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    t, lit = summary["total"], summary["literature"]
    md = ["# Evaluation summary", "", "| Category | Cases | Passed | Engines agree |", "|---|---|---|---|"]
    for k, v in summary["by_category"].items():
        md.append("| %s | %d | %d | %d |" % (k, v["cases"], v["passed"], v["agree"]))
    md.append("| **total** | %d | %d | %d |" % (t["cases"], t["passed"], t["agree"]))
    md += ["", "## Literature validation", "", "| Statement | Observed | Model | Verdict |", "|---|---|---|---|"]
    for r in lit_rows:
        md.append("| %s | %s | %s | %s |" % (r["statement"], r["observed"], r["predicted"], r["verdict"]))
    md += ["", "%d match, %d contradiction, %d not predicted (accuracy when predicted %s, coverage %s)."
           % (lit["match"], lit["contradiction"], lit["not_predicted"], lit["accuracy_when_predicted"], lit["coverage"])]
    failed = [r for r in case_rows if not r["passed"]]
    md += ["", "## Failed cases", ""] + (["- %s %s: expected %s" % (r["id"], r["description"], r["expected"]) for r in failed] or ["none"])
    (RESULTS / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    kb = KnowledgeBase.load()
    cases = evaluate_cases(kb)
    lit = evaluate_literature(kb)
    summary = summarise(cases, lit)
    write_outputs(cases, lit, summary)
    t = summary["total"]
    print("cases passed %d/%d, engines agree %d/%d" % (t["passed"], t["cases"], t["agree"], t["cases"]))
    for k, v in summary["by_category"].items():
        print("  %-11s %2d/%2d passed" % (k, v["passed"], v["cases"]))
    print("literature:", summary["literature"])
    for r in cases:
        if not r["passed"]:
            print("FAILED", r["id"], r["description"], {k: v for k, v in r.items() if k.startswith("out_")}, "expected", r["expected"])
    return 0 if t["passed"] == t["cases"] else 1


if __name__ == "__main__":
    sys.exit(main())
