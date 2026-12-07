"""四维质量评估：分数由可核验子指标加权计算，不做主观打分。"""
from __future__ import annotations

from pathlib import Path

from ..onto import ROOT
from ..util import read_json, now_iso

DIMENSIONS = ("业务合理性", "语义质量", "结构质量", "数据可达性")


def _indicator(name, observed, expected, weight, earned) -> dict:
    return {"name": name, "observed": observed, "expected": expected,
            "weight": weight, "earned": int(earned)}


def assess(root: Path | None = None) -> dict:
    root = Path(root) if root else ROOT
    ev = root / "evidence"

    def get(name):
        p = ev / name
        return read_json(p) if p.exists() and p.stat().st_size else {}

    cq, shacl, cons = get("cq_report.json"), get("shacl_report.json"), get("consistency_report.json")
    stats, align = get("ontology_stats.json"), get("alignment_evidence.json")
    agent, wb = get("agent_session.json"), get("agent_writeback_shacl.json")
    gate = get("release_gate.json")
    cq_map = {r["id"]: r for r in cq.get("results", [])}

    def passed(cid):
        return cq_map.get(cid, {}).get("verdict") == "PASS"

    dims = []

    # 业务合理性
    inds = [
        _indicator("能力项-证据覆盖率", 20 if passed("CQ-06") else 0, "20/20", 40,
                   40 if passed("CQ-06") else 0),
        _indicator("CQ 覆盖能力域数", len({r.get("domain") for r in cq.get("results", [])}), "5 域", 30,
                   30 if len({r.get("domain") for r in cq.get("results", [])}) >= 5 else 0),
        _indicator("跨源同词异义/异词同义消解实例",
                   len(align.get("homonym_cases", [])) + len(align.get("synonym_cases", [])),
                   "≥2", 30,
                   30 if len(align.get("homonym_cases", [])) + len(align.get("synonym_cases", [])) >= 2 else 0),
    ]
    dims.append({"dimension": DIMENSIONS[0], "score": sum(i["earned"] for i in inds),
                 "max": 100, "sub_indicators": inds,
                 "note": "业务效果类指标（取数准确率、口径一致性、复核时长）需人工实测，见 metrics.json"})

    # 语义质量
    inds = [
        _indicator("SHACL conforms", shacl.get("conforms"), True, 30, 30 if shacl.get("conforms") else 0),
        _indicator("语义冲突数", cons.get("semantic_conflict_count"), 0, 25,
                   25 if cons.get("semantic_conflict_count") == 0 else 0),
        _indicator("推理一致性", cons.get("inference_consistency"), True, 20,
                   20 if cons.get("inference_consistency") else 0),
        _indicator("推理链路可追溯条数", cons.get("inference_closure_size"), ">0", 15,
                   15 if (cons.get("inference_closure_size") or 0) > 0 else 0),
        _indicator("对齐与权限 5 条规则", align.get("all_rules_passed"), True, 10,
                   10 if align.get("all_rules_passed") else 0),
    ]
    dims.append({"dimension": DIMENSIONS[1], "score": sum(i["earned"] for i in inds),
                 "max": 100, "sub_indicators": inds})

    # 结构质量
    inds = [
        _indicator("OWL 类数量", stats.get("owl_classes"), "≥30", 20,
                   20 if (stats.get("owl_classes") or 0) >= 30 else 0),
        _indicator("对象/数据属性分离", stats.get("object_properties"), "≥10", 20,
                   20 if (stats.get("object_properties") or 0) >= 10 else 0),
        _indicator("显式本体公理", passed("CQ-12"), True, 20, 20 if passed("CQ-12") else 0),
        _indicator("IRI 全局唯一", passed("CQ-11"), True, 20, 20 if passed("CQ-11") else 0),
        _indicator("核心本体与扩展隔离(R2)",
                   next((c["passed"] for c in align.get("rule_checks", []) if c["id"] == "R2"), False),
                   True, 20,
                   20 if next((c["passed"] for c in align.get("rule_checks", []) if c["id"] == "R2"), False) else 0),
    ]
    dims.append({"dimension": DIMENSIONS[2], "score": sum(i["earned"] for i in inds),
                 "max": 100, "sub_indicators": inds})

    # 数据可达性
    dual = (ev / "core.jsonld").exists() and (ev / "core_snapshot.ttl").exists()
    missing = gate.get("missing_evidence_files", [])
    inds = [
        _indicator("Turtle + JSON-LD 双导出", dual, True, 25, 25 if dual else 0),
        _indicator("证据文件齐全", len(missing), 0, 25, 25 if not missing else 0),
        _indicator("审计哈希链有效", agent.get("audit_chain", {}).get("chain_valid"), True, 25,
                   25 if agent.get("audit_chain", {}).get("chain_valid") else 0),
        _indicator("写回后 SHACL 通过", wb.get("conforms"), True, 25,
                   25 if wb.get("conforms") else 0),
    ]
    dims.append({"dimension": DIMENSIONS[3], "score": sum(i["earned"] for i in inds),
                 "max": 100, "sub_indicators": inds})

    total = round(sum(d["score"] for d in dims) / len(dims), 2)
    return {
        "generated_at": now_iso(),
        "method": "四维各 100 分，由可核验子指标加权；不使用主观打分",
        "dimensions": dims,
        "overall_score": total,
        "grade": "可举证" if total >= 90 else "需补强",
        "human_dependency": "业务合理性维度的业务效果指标仍待试点单位实测回填",
    }
