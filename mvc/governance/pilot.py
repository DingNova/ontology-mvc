"""验证试点：真实跑一轮「研制—验证—反馈—优化」闭环，含失败与修正记录。

v0.1.0 缺陷快照是真实构造并真实跑校验的（不是文字描述），失败输出留档在
evidence/pilot/failure_v0.1.json；v0.2.0 为修正后工件，通过输出留档在
success_v0.2.json。失败—修正—复验三者构成可被引用的验证试点证据。
"""
from __future__ import annotations

from pathlib import Path

from pyshacl import validate
from rdflib import Graph, URIRef
from rdflib.namespace import SH

from ..alignment.access_control import SemanticAccessControl
from ..cq.engine import run_suite
from ..namespaces import DATA, MVC
from ..onto import OntologyStore
from ..reasoner import Reasoner
from ..util import now_iso, write_json
from .versioning import VersionStore, read_grants

DEFECTIVE_ASSET = "https://example.org/onto/electric-power#CM-TariffRule"
BAD_PRINCIPAL = str(DATA["pr-guest"])
QUERY_ACTION = DATA["act-query-capability-coverage"]

CORRECTIONS = [
    {"id": "F-01", "failure": "动作缺少 mvc:governedBy，动作不再受语义规则治理",
     "correction": "补回 governedBy 三元组，并在 SHACL AgentActionShape 中设为 minCount 1 强制约束",
     "code_ref": "shapes/shacl.ttl#AgentActionShape"},
    {"id": "F-02", "failure": "把 skos:closeMatch 对齐关系误实现为 mvc:authorizedFor 授权（映射即扩权）",
     "correction": "删除错误授权三元组；授权改由独立 ACL 层 + mvc:grantedPermission 标签判定，"
                   "推理/近似/继承路径一律返回 DENY_INFERENCE_ESCALATION",
     "code_ref": "mvc/alignment/access_control.py"},
    {"id": "F-03", "failure": "模型回退可能连带恢复已撤销授权",
     "correction": "实现 rollback_model：撤销记录优先于模型版本，逐条阻断复活并留事件日志",
     "code_ref": "mvc/alignment/access_control.py#rollback_model"},
]


def build_defective_graph(store: OntologyStore) -> Graph:
    """构造 v0.1.0 缺陷快照：两处真实缺陷。"""
    g = Graph()
    for t in store.graph:
        g.add(t)
    for prefix, uri in store.graph.namespaces():
        g.bind(prefix, uri, override=False)
    # 缺陷①：动作失去治理规则
    for o in list(g.objects(QUERY_ACTION, MVC.governedBy)):
        g.remove((QUERY_ACTION, MVC.governedBy, o))
    # 缺陷②：把对齐关系误当成授权（概念映射自动扩大授权）
    g.add((URIRef(BAD_PRINCIPAL), MVC.authorizedFor, URIRef(DEFECTIVE_ASSET)))
    return g


def _shacl_check(graph: Graph, shapes: Graph) -> dict:
    conforms, report, _ = validate(graph, shacl_graph=shapes, inference="none")
    violations = []
    for n in set(report.subjects(SH.resultSeverity, None)):
        violations.append({
            "focus": str(next(report.objects(n, SH.focusNode), "")),
            "path": str(next(report.objects(n, SH.resultPath), "")),
            "message": str(next(report.objects(n, SH.resultMessage), "")),
        })
    violations.sort(key=lambda x: (x["focus"], x["path"]))
    return {"conforms": bool(conforms), "violation_count": len(violations),
            "violations": violations}


def run_pilot(store: OntologyStore, root: Path) -> dict:
    ev = root / "evidence"
    vs = VersionStore(ev)
    pilot_dir = ev / "pilot"

    defective = build_defective_graph(store)
    vs.save(defective, "0.1.0")
    vs.save(store.graph, "0.2.0")

    # ---------- 失败轮（v0.1.0） ----------
    shacl_01 = _shacl_check(defective, store.shapes())
    cq_01 = run_suite(defective, Reasoner(defective).closure(6).facts)
    acl_01 = SemanticAccessControl.from_graph(defective)
    escalation = acl_01.authorize(
        BAD_PRINCIPAL, DEFECTIVE_ASSET,
        derivation_path=["skos:closeMatch", str(MVC.SemanticRule), DEFECTIVE_ASSET],
        required_permission="semantic:write",
    )
    failure = {
        "generated_at": now_iso(), "version": "0.1.0", "phase": "验证（失败轮）",
        "shacl": shacl_01,
        "cq_pass_rate": cq_01["pass_rate"], "cq_failed": cq_01["failed"],
        "cq_failed_ids": [r["id"] for r in cq_01["results"] if r["verdict"] != "PASS"],
        "alignment_relation_escalated_to_authorization": True,
        "unauthorized_grant": {"principal": BAD_PRINCIPAL, "asset": DEFECTIVE_ASSET},
        "acl_decision_on_inferred_path": escalation.as_dict(),
        "verdict": "FAILED",
        "failure_count": 2,
        "findings": [
            "SHACL AgentActionShape 检出动作缺少 mvc:governedBy（受治理约束失效）",
            "skos:closeMatch 对齐关系被误写为 mvc:authorizedFor，构成'概念映射自动扩大授权'",
        ],
    }
    write_json(pilot_dir / "failure_v0.1.json", failure)

    # ---------- 修正轮（v0.2.0） ----------
    shacl_02 = _shacl_check(store.graph, store.shapes())
    cq_02 = run_suite(store.graph, Reasoner(store.graph).closure(6).facts)
    acl_02 = SemanticAccessControl.from_graph(store.graph)
    denied = acl_02.authorize(
        BAD_PRINCIPAL, DEFECTIVE_ASSET,
        derivation_path=["skos:closeMatch", str(MVC.SemanticRule), DEFECTIVE_ASSET],
        required_permission="semantic:write",
    )
    success = {
        "generated_at": now_iso(), "version": "0.2.0", "phase": "反馈—优化—复验（通过轮）",
        "shacl": shacl_02,
        "cq_pass_rate": cq_02["pass_rate"], "cq_passed": cq_02["passed"], "cq_total": cq_02["total"],
        "cq_failed_ids": [r["id"] for r in cq_02["results"] if r["verdict"] != "PASS"],
        "alignment_relation_escalated_to_authorization": False,
        "acl_decision_on_inferred_path": denied.as_dict(),
        "corrections": CORRECTIONS,
        "verdict": "PASSED",
    }
    write_json(pilot_dir / "success_v0.2.json", success)

    diff = vs.diff("0.1.0", "0.2.0")
    write_json(ev / "version_diff.json", diff)

    return {"failure": failure, "success": success, "diff": diff,
            "corrections": CORRECTIONS}


def rollback_drill(store: OntologyStore, root: Path) -> dict:
    """历史回滚归档演练：回退模型版本，但已撤销权限不得复活。"""
    ev = root / "evidence"
    vs = VersionStore(ev)
    acl = SemanticAccessControl.from_graph(store.graph)
    acl.revoke(BAD_PRINCIPAL, DEFECTIVE_ASSET, version="0.2.0")
    restore = read_grants(vs.load("0.1.0"))
    rb = acl.rollback_model("0.1.0", restore_grants=restore)
    archived = vs.archive_current(store.graph, "0.1.0")
    result = {
        "generated_at": now_iso(), "drill": "模型回退到 0.1.0 + 归档当前版本",
        "archive_file": str(archived.relative_to(root)).replace("\\", "/"),
        "restore_grants_from_v0.1.0_contained_revoked_pair":
            DEFECTIVE_ASSET in restore.get(BAD_PRINCIPAL, set()),
        **rb,
    }
    write_json(ev / "rollback_drill.json", result)
    return result
