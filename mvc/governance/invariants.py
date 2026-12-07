"""语义访问控制三条不变式的可复现反例集（规划 2.1(5)）。

每条反例真实跑一遍 ACL，记录期望、拒绝原因码与复现命令。
"""
from __future__ import annotations

from pathlib import Path

from ..alignment.access_control import SemanticAccessControl
from ..namespaces import DATA, MVC
from ..onto import ROOT, OntologyStore
from ..util import now_iso, write_json, write_text

ANALYST = str(DATA["pr-analyst"])
GUEST = str(DATA["pr-guest"])
CORE_ASSET = str(DATA["asset-core-shacl"])
TARIFF = "https://example.org/onto/electric-power#CM-TariffRule"
SEMANTIC_RULE = str(MVC.SemanticRule)


def run(root: Path | None = None, store: OntologyStore | None = None) -> dict:
    root = Path(root) if root else ROOT
    store = store or OntologyStore()
    acl = SemanticAccessControl.from_graph(store.graph)

    cases = []

    # ① 概念映射 / 近似匹配不自动扩大授权
    d1 = acl.authorize(ANALYST, TARIFF,
                       derivation_path=["skos:closeMatch", SEMANTIC_RULE, TARIFF],
                       required_permission="semantic:write")
    cases.append({
        "invariant": "对齐不扩权（概念映射/近似匹配）",
        "counterexample": "由 skos:closeMatch 推导出的行业资产 CM-TariffRule，请求 semantic:write",
        "expected": "拒绝且授权集合不变",
        "reason_code": d1.reason_code,
        "observed_allowed": d1.allowed,
        "reproduce": "python -m pytest -q tests/test_access_control.py::test_mapping_does_not_escalate_authorization",
        "evidence_ref": "evidence/access_control_report.json",
    })

    # ② 继承不继承授权
    d2 = acl.authorize(ANALYST, SEMANTIC_RULE,
                       derivation_path=["rdfs:subClassOf", "owl:equivalentClass", SEMANTIC_RULE])
    cases.append({
        "invariant": "继承不继承授权",
        "counterexample": "沿 rdfs:subClassOf / owl:equivalentClass 推导出核心类 SemanticRule 作为候选资产",
        "expected": "拒绝且不得据继承路径获得授权",
        "reason_code": d2.reason_code,
        "observed_allowed": d2.allowed,
        "reproduce": "python -m pytest -q tests/test_access_control.py::test_inheritance_does_not_escalate_authorization",
        "evidence_ref": "evidence/alignment_evidence.json (R4)",
    })

    # ③ 回退不恢复撤销
    acl.revoke(ANALYST, CORE_ASSET, version="0.2.0")
    rb = acl.rollback_model("0.1.0", restore_grants={ANALYST: {CORE_ASSET}})
    d3 = acl.authorize(ANALYST, CORE_ASSET, required_permission="semantic:read")
    cases.append({
        "invariant": "回退不恢复撤销",
        "counterexample": "模型回退到 0.1.0，且旧版本快照携带已撤销的授权",
        "expected": "阻断复活，撤销仍生效",
        "reason_code": d3.reason_code,
        "observed_allowed": d3.allowed,
        "rollback_event": "ROLLBACK_PRIVILEGE_RESURRECTION_BLOCKED",
        "resurrection_attempts_blocked": rb["resurrection_attempts_blocked"],
        "reproduce": "python -m pytest -q tests/test_access_control.py::test_revocation_survives_model_rollback",
        "evidence_ref": "evidence/rollback_drill.json",
    })

    result = {
        "generated_at": now_iso(),
        "policy": "三条不变式各配一条可复现反例与拒绝原因码；映射/继承/回退均不得改变显式授权集合",
        "invariants": cases,
        "all_passed": all(not c["observed_allowed"] for c in cases),
    }
    write_json(root / "evidence" / "invariant_counterexamples.json", result)

    write_text(root / "verification" / "invariant_counterexamples.md", "\n".join([
        "# 语义访问控制不变式反例集", "",
        "> 证据等级：E0（自测，非认证、非送审材料）",
        "> 公开链接或DOI：—",
        "> 复现命令：`python -m mvc report`",
        "> 对应判据条款：《语义描述和互操作要求》9.2 / 8.4 c) / 9.3；GB/T 48000.3—2026 8.2",
        "",
        result["policy"], "",
        "| 不变式 | 反例 | 期望 | 拒绝原因码 | 复现 |", "|---|---|---|---|---|",
    ] + [f"| {c['invariant']} | {c['counterexample']} | {c['expected']} | `{c['reason_code']}` | "
         f"`{c['reproduce']}` |" for c in cases] + [
        "", f"全部反例通过：{result['all_passed']}；机器可读版 `evidence/invariant_counterexamples.json`。", "",
    ]))
    return result
