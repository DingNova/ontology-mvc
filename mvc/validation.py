"""验证流水线：SHACL 校验、推理闭包、冲突检测、CQ 通过率、JSON-LD 双导出。

产出 evidence/ 下第一批证据文件，全部由机器生成，可重复运行比对哈希。
"""
from __future__ import annotations

from pathlib import Path

from pyshacl import validate
from rdflib.namespace import SH

from .cq.engine import run_suite
from .onto import OntologyStore
from .reasoner import Reasoner
from .util import now_iso, reset_jsonl, append_jsonl, write_json


class VerificationPipeline:
    def __init__(self, evidence_dir: Path | None = None):
        self.store = OntologyStore(evidence_dir)
        self.ev = self.store.evidence_dir
        self.ev.mkdir(parents=True, exist_ok=True)

    def run(self) -> dict:
        ev = self.ev
        stats = self.store.stats()

        # --- ① 双导出 ---
        self.store.export_jsonld(ev / "core.jsonld")
        self.store.export_turtle_snapshot(ev / "core_snapshot.ttl")
        write_json(ev / "ontology_stats.json", {"generated_at": now_iso(), **stats})

        # --- ② SHACL ---
        conforms, report_graph, report_text = validate(
            self.store.graph, shacl_graph=self.store.shapes(), inference="none"
        )
        report_graph.serialize(destination=str(ev / "shacl_report.ttl"), format="turtle")
        violations = []
        for node in set(report_graph.subjects(SH.resultSeverity, None)):
            violations.append({
                "focus": str(next(report_graph.objects(node, SH.focusNode), "")),
                "path": str(next(report_graph.objects(node, SH.resultPath), "")),
                "message": str(next(report_graph.objects(node, SH.resultMessage), "")),
                "severity": str(next(report_graph.objects(node, SH.resultSeverity), "")),
            })
        violations.sort(key=lambda x: (x["focus"], x["path"], x["message"]))
        write_json(ev / "shacl_report.json", {
            "generated_at": now_iso(), "conforms": bool(conforms),
            "violation_count": len(violations), "violations": violations,
            "shapes_count": stats["shacl_node_shapes"],
        })

        # --- ③ 推理闭包与链路 ---
        closure = Reasoner(self.store.graph).closure(max_depth=6)
        reset_jsonl(ev / "inference_trace.jsonl")
        for step in closure.steps:
            append_jsonl(ev / "inference_trace.jsonl", step)
        write_json(ev / "inference_summary.json", {
            "generated_at": now_iso(), **{k: v for k, v in closure.to_dict().items() if k != "steps"}
        })

        # --- ④ CQ 测试集 ---
        cq = run_suite(self.store.graph, closure.facts)
        cq["generated_at"] = now_iso()
        write_json(ev / "cq_report.json", cq)

        # --- ⑤ 一致性 / 冲突报告 ---
        consistency = {
            "generated_at": now_iso(),
            "ontology_graph_sha256": stats["graph_sha256"],
            "shacl_conforms": bool(conforms),
            "shacl_violations": len(violations),
            "semantic_conflicts": closure.conflicts,
            "semantic_conflict_count": len(closure.conflicts),
            "inference_closure_size": closure.inferred_count,
            "inference_rules_fired": sorted({s["rule"] for s in closure.steps}),
            "inference_consistency": all(
                r.get("inference_consistency", True) for r in cq["results"]
            ),
            "cq_total": cq["total"], "cq_passed": cq["passed"], "cq_pass_rate": cq["pass_rate"],
            "overall_consistent": bool(
                conforms and not closure.conflicts and cq["passed"] == cq["total"]
            ),
        }
        write_json(ev / "consistency_report.json", consistency)
        return {
            "stats": stats, "shacl_conforms": bool(conforms), "violations": violations,
            "closure": closure, "cq": cq, "consistency": consistency,
        }
