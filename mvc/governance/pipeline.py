"""治理与资产化总流水线：串起版本、试点、回滚演练、门禁、质量、指标。"""
from __future__ import annotations

from pathlib import Path

from ..onto import ROOT, OntologyStore
from ..util import now_iso, write_json
from .breaking_change import run as run_breaking_change
from .invariants import run as run_invariants
from .metrics import produce as produce_metrics
from .pilot import run_pilot, rollback_drill
from .quality import assess
from .versioning import release_gate

ASSET_PACKAGE = {
    "namespace_spec": "ontology/NAMESPACES.md + ontology/core.ttl（核心/行业独立命名空间）",
    "extension_guide": "ontology/industry_std.ttl / industry_ep.ttl + alignment R1~R5 规则",
    "cq_library": "tests/competency_questions.json（20 条机读 CQ，含正例/反例/失败分类）",
    "shacl_library": "shapes/shacl.ttl（10 个 NodeShape）",
    "human_replacement_required": "IRI 前缀为演示占位，正式分发前须人工注册持久 IRI",
}


def run(root: Path | None = None, store: OntologyStore | None = None) -> dict:
    root = Path(root) if root else ROOT
    store = store or OntologyStore()
    ev = root / "evidence"

    # 顺序：指标占位 → 试点闭环 → 回滚演练 → 对照表 → breaking/不变式 → 门禁 → 质量 → 汇总
    # 对照表与两项新增证据必须在门禁之前生成；其证据引用均指向本步之前已产出的文件，
    # 因此首次运行即可全绿，不存在"跑两遍才对"的顺序依赖。
    from ..conformance.generator import generate as generate_matrix
    metrics = produce_metrics(root)
    pilot = run_pilot(store, root)
    rollback = rollback_drill(store, root)
    matrix = generate_matrix(root)
    breaking = run_breaking_change(root)
    invariants = run_invariants(root, store)
    gate = release_gate(root)
    quality = assess(root)

    report = {
        "generated_at": now_iso(),
        "version_chain": ["0.1.0（试点缺陷版，留档）", "0.2.0（修正发布版）"],
        "version_diff": {
            "added_count": pilot["diff"]["added_count"],
            "removed_count": pilot["diff"]["removed_count"],
            "evidence_file": "evidence/version_diff.json",
        },
        "release_gate": {"decision": gate["decision"], "failed_checks": gate["failed_checks"],
                         "human_review_pending": gate["human_review_pending"]},
        "rollback_drill": {
            "model_version_after": rollback["model_version_after"],
            "resurrection_attempts_blocked": rollback["resurrection_attempts_blocked"],
            "privilege_resurrection": rollback["privilege_resurrection"],
            "archive_file": rollback["archive_file"],
        },
        "four_dimension_quality": {
            "overall_score": quality["overall_score"], "grade": quality["grade"],
            "dimensions": [{"dimension": d["dimension"], "score": d["score"]}
                           for d in quality["dimensions"]],
        },
        "business_metrics": {
            "measurement_status": metrics["measurement_status"],
            "metrics": [{"id": m["id"], "name": m["name"], "status": m["status"]}
                        for m in metrics["metrics"]],
        },
        "pilot": {
            "failure_version": "0.1.0", "failure_verdict": pilot["failure"]["verdict"],
            "failure_count": pilot["failure"]["failure_count"],
            "success_version": "0.2.0", "success_verdict": pilot["success"]["verdict"],
            "corrections": [c["id"] for c in pilot["corrections"]],
            "evidence": ["evidence/pilot/failure_v0.1.json", "evidence/pilot/success_v0.2.json"],
        },
        "reusable_asset_package": ASSET_PACKAGE,
        "evidence_files": [
            "evidence/version_diff.json", "evidence/pilot/failure_v0.1.json",
            "evidence/pilot/success_v0.2.json", "evidence/rollback_drill.json",
            "evidence/release_gate.json", "evidence/metrics.json",
            "evidence/governance_report.json", "evidence/archive/",
        ],
    }
    write_json(ev / "governance_report.json", report)
    return {"report": report, "gate": gate, "quality": quality, "matrix": matrix,
            "pilot": pilot, "rollback": rollback, "metrics": metrics,
            "breaking": breaking, "invariants": invariants}
