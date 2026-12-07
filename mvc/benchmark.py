"""B3 Benchmark：同一 CQ 集在两档推理器与两种 Agent 运行时上的比对。

诚实边界：本比对为工程内两档推理器（RDFS-Transitive / MVC-Full）与两种
运行时配置（QueryOnly / Full），不是第三方推理器或外部 Agent 框架；
升级为跨实现评测的路径见 REPORT.md 的 N-06。
"""
from __future__ import annotations

import time
from pathlib import Path

from rdflib import Graph
from rdflib.namespace import RDF, RDFS

from .agent.agent import OntologyAgent
from .cq.engine import _run_one, load_questions
from .onto import ROOT, OntologyStore
from .reasoner import Reasoner
from .util import now_iso, write_json


def minimal_closure(graph: Graph) -> Graph:
    """RDFS-Transitive 档：仅 subClassOf 传递 + 类型上推。"""
    g = Graph()
    for t in graph:
        g.add(t)
    for _ in range(6):
        before = len(g)
        subs = list(g.triples((None, RDFS.subClassOf, None)))
        for a, _, b in subs:
            for b2, _, c in subs:
                if b == b2 and a != c:
                    g.add((a, RDFS.subClassOf, c))
        subs = list(g.triples((None, RDFS.subClassOf, None)))
        for x, _, a in list(g.triples((None, RDF.type, None))):
            for a2, _, b in subs:
                if a == a2:
                    g.add((x, RDF.type, b))
        if len(g) == before:
            break
    return g


def _graph_for(graph: Graph, closure: Graph, mode: str) -> Graph:
    return closure if mode == "closure" else graph


def compare_reasoners(store: OntologyStore) -> dict:
    spec = load_questions()
    prefixes = spec["prefixes"]
    configs = {
        "RDFS-Transitive": minimal_closure(store.graph),
        "MVC-Full": Reasoner(store.graph).closure(6).facts,
    }
    out = {}
    per_cq = []
    for name, closure in configs.items():
        t0 = time.perf_counter()
        verdicts = {}
        for q in spec["questions"]:
            mode = q["graph_mode"]
            if mode == "both":
                a = _run_one(store.graph, q["query"], prefixes, q["expected"])
                b = _run_one(closure, q["query"], prefixes, q["expected"])
                ok = a["verdict"] == b["verdict"] == "PASS"
            else:
                g = _graph_for(store.graph, closure, mode)
                ok = _run_one(g, q["query"], prefixes, q["expected"])["verdict"] == "PASS"
            verdicts[q["id"]] = "PASS" if ok else "FAIL"
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        passed = sum(1 for v in verdicts.values() if v == "PASS")
        out[name] = {
            "closure_triples": len(closure),
            "passed": passed, "total": len(spec["questions"]),
            "accuracy": round(passed / len(spec["questions"]), 4),
            "elapsed_ms": elapsed,
            "verdicts": verdicts,
        }
        per_cq.append(verdicts)
    agree = sum(1 for a, b in zip(per_cq[0].values(), per_cq[1].values()) if a == b)
    failures = {}
    for q in spec["questions"]:
        for name, v in out.items():
            if v["verdicts"][q["id"]] == "FAIL":
                failures.setdefault(q["failure_category"], []).append(q["id"])
    return {
        "reasoners": [{"name": k, **{x: y for x, y in v.items() if x != "verdicts"}}
                      for k, v in out.items()],
        "consistency_rate": round(agree / len(spec["questions"]), 4),
        "agreed_cq": agree,
        "failure_classification": failures,
        "raw_verdicts": {k: v["verdicts"] for k, v in out.items()},
    }


def compare_runtimes(store: OntologyStore) -> dict:
    t0 = time.perf_counter()
    full = OntologyAgent(store).run_session()
    full_ms = round((time.perf_counter() - t0) * 1000, 2)

    t0 = time.perf_counter()
    q = ("PREFIX mvc: <https://example.org/onto/mvc-core#> "
         "SELECT DISTINCT ?ci WHERE { ?ci a mvc:CapabilityItem ; mvc:evidencedBy ?ev }")
    rows = list(store.graph.query(q))
    query_ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "runtimes": [
            {"name": "QueryOnly", "phases": ["DISCOVER", "QUERY"], "steps": 2,
             "query_rows": len(rows), "writeback_triples": 0, "elapsed_ms": query_ms},
            {"name": "Full", "phases": full["three_phases"], "steps": full["steps"],
             "query_rows": full["query_row_count"],
             "writeback_triples": len(full["writeback_new_triples"]), "elapsed_ms": full_ms},
        ],
        "note": "两种均为本工程内运行时配置，非第三方 Agent 框架",
    }


def run(root: Path | None = None) -> dict:
    root = Path(root) if root else ROOT
    store = OntologyStore()
    r = compare_reasoners(store)
    rt = compare_runtimes(store)
    result = {
        "generated_at": now_iso(),
        "scope_note": "工程内两档推理器 × 两种运行时配置，非第三方框架；升级路径见 REPORT.md N-06",
        "cq_set": "tests/competency_questions.json（20 条，含正例/反例/失败分类）",
        **r, **rt,
        "reproduce": "python -m mvc benchmark",
        "output": "benchmark/benchmark_results.json",
    }
    dest = root / "benchmark" / "benchmark_results.json"
    write_json(dest, result)
    write_json(root / "benchmark" / "raw" / "reasoner_verdicts.json", r["raw_verdicts"])
    write_json(root / "benchmark" / "raw" / "runtime_results.json", rt)
    write_text_benchmark_readme(root, result)
    return result


def write_text_benchmark_readme(root: Path, r: dict) -> None:
    from .util import write_text
    lines = [
        "# B3 Benchmark｜跨实现比对", "",
        "> 证据等级：E0（自测，非认证、非送审材料）",
        "> 公开链接或DOI：—",
        "> 复现命令：`python -m mvc benchmark`（或 `make benchmark`）",
        "> 对应判据条款：《语义描述和互操作要求》8.6；B2 评估体系分级判据",
        "",
        r["scope_note"], "",
        "## 两档推理器（同一 20 条 CQ 集）", "",
        "| 推理器 | 闭包三元组 | CQ 通过 | 准确率 | 耗时(ms) |", "|---|---|---|---|---|",
    ]
    for x in r["reasoners"]:
        lines.append(f"| {x['name']} | {x['closure_triples']} | {x['passed']}/{x['total']} | "
                     f"{x['accuracy']} | {x['elapsed_ms']} |")
    lines += ["", f"一致性率：{r['consistency_rate']}（{r['agreed_cq']}/20 条结论一致）", "",
              "## 失败分类", ""]
    lines += ([f"- {k}: {', '.join(v)}" for k, v in r["failure_classification"].items()]
              or ["- 无失败用例"])
    lines += ["", "## 两种运行时", "",
              "| 运行时 | 阶段 | 步数 | 查询行 | 写回三元组 | 耗时(ms) |", "|---|---|---|---|---|---|"]
    for x in r["runtimes"]:
        lines.append(f"| {x['name']} | {'→'.join(x['phases'])} | {x['steps']} | "
                     f"{x['query_rows']} | {x['writeback_triples']} | {x['elapsed_ms']} |")
    lines += ["", "原始输出：`benchmark/raw/`；机器可读结果：`benchmark/benchmark_results.json`。", ""]
    write_text(root / "benchmark" / "README.md", "\n".join(lines))
