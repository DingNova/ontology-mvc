"""CQ 能力问题执行器：把题库跑成可判定的通过率与推理一致性证据。"""
from __future__ import annotations

from pathlib import Path

from rdflib import Graph

from ..onto import ROOT
from ..util import read_json

QUESTIONS_FILE = ROOT / "tests" / "competency_questions.json"


def load_questions() -> dict:
    return read_json(QUESTIONS_FILE)


def _values(rows, var: str | None) -> list[str]:
    out = []
    for row in rows:
        if var is None:
            out.extend(str(x) for x in row)
        else:
            v = row[var]
            if v is not None:
                out.append(str(v))
    return out


def _judge(rows, expected: dict) -> tuple[bool, str]:
    mode = expected["mode"]
    if mode == "min_rows":
        ok = len(rows) >= expected["value"]
        return ok, f"rows={len(rows)} >= {expected['value']}"
    if mode == "zero_rows":
        ok = len(rows) == 0
        return ok, f"rows={len(rows)} (期望 0)"
    if mode == "min_value":
        vals = _values(rows, expected["var"])
        n = float(vals[0]) if vals else 0.0
        ok = n >= float(expected["value"])
        return ok, f"{expected['var']}={n} >= {expected['value']}"
    if mode == "contains_values":
        got = set(_values(rows, expected["var"]))
        missing = [v for v in expected["values"] if v not in got]
        return not missing, f"got={sorted(got)} missing={missing}"
    raise ValueError(f"未知判定模式: {mode}")


def _run_one(graph: Graph, query: str, prefixes: str, expected: dict) -> dict:
    rows = list(graph.query(prefixes + "\n" + query))
    ok, reason = _judge(rows, expected)
    return {"verdict": "PASS" if ok else "FAIL", "row_count": len(rows), "reason": reason,
            "sample": [str(r) for r in rows[:3]]}


def run_suite(base: Graph, closure: Graph) -> dict:
    spec = load_questions()
    prefixes = spec["prefixes"]
    results = []
    for cq in spec["questions"]:
        mode = cq["graph_mode"]
        item = {
            "id": cq["id"], "question": cq["question"],
            "capability_item": cq["capability_item"], "domain": cq["domain"],
            "graph_mode": mode, "expected": cq["expected"],
        }
        if mode == "both":
            b = _run_one(base, cq["query"], prefixes, cq["expected"])
            c = _run_one(closure, cq["query"], prefixes, cq["expected"])
            item["base"] = b
            item["closure"] = c
            item["inference_consistency"] = b["verdict"] == c["verdict"]
            item["verdict"] = "PASS" if (b["verdict"] == "PASS" and c["verdict"] == "PASS"
                                        and item["inference_consistency"]) else "FAIL"
        else:
            g = closure if mode == "closure" else base
            r = _run_one(g, cq["query"], prefixes, cq["expected"])
            item["result"] = r
            item["verdict"] = r["verdict"]
        results.append(item)
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    return {
        "schema_version": "1.0",
        "total": len(results), "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed / len(results), 4),
        "inference_consistency_checks": [r["id"] for r in results if r["graph_mode"] == "both"],
        "results": results,
    }
