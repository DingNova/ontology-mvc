"""基于语义的可信访问控制（Semantic Trusted Access Control）。

两条硬规则（对应规划六件套④与官方已锁定术语）：
  1. 概念映射、近似（closeMatch）或继承（subClassOf）**不自动扩大授权**；
  2. 权限撤销后**不因模型回退而恢复**（模型版本与授权状态解耦）。

授权判定的唯一依据是 mvc:authorizedFor 显式授权；任何由推理/对齐/继承
得到的候选路径都只用于拒绝时给出可审计的理由码，绝不作为放行依据。
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Iterable

from rdflib import Graph

from ..namespaces import MVC
from ..util import now_iso, write_json

REVOCATION_IRREVERSIBLE = True


@dataclass
class Decision:
    allowed: bool
    principal: str
    asset: str
    reason_code: str
    derivation_path: list[str] = field(default_factory=list)
    timestamp: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


class SemanticAccessControl:
    def __init__(self, grants: dict[str, set[str]] | None = None):
        self.grants: dict[str, set[str]] = {p: set(a) for p, a in (grants or {}).items()}
        self._initial_grants: dict[str, set[str]] = {p: set(a) for p, a in self.grants.items()}
        self.permission_labels: dict[str, set[str]] = {}
        self.revocations: list[dict] = []
        self.events: list[dict] = []
        self.model_version = "0.2.0"

    @classmethod
    def from_graph(cls, graph: Graph) -> "SemanticAccessControl":
        grants: dict[str, set[str]] = {}
        for p, _, a in graph.triples((None, MVC.authorizedFor, None)):
            grants.setdefault(str(p), set()).add(str(a))
        acl = cls(grants)
        for p, _, label in graph.triples((None, MVC.grantedPermission, None)):
            acl.permission_labels.setdefault(str(p), set()).add(str(label))
        return acl

    # ------------------------------------------------------------------
    def _log(self, code: str, **kwargs) -> None:
        self.events.append({"ts": now_iso(), "code": code, **kwargs})

    def is_explicitly_authorized(self, principal: str, asset: str) -> bool:
        return asset in self.grants.get(principal, set())

    def _is_revoked(self, principal: str, asset: str) -> bool:
        return any(r["principal"] == principal and r["asset"] == asset for r in self.revocations)

    # ------------------------------------------------------------------
    def authorize(self, principal: str, asset: str,
                  derivation_path: Iterable[str] | None = None,
                  required_permission: str | None = None) -> Decision:
        path = list(derivation_path or [])
        if self._is_revoked(principal, asset):
            d = Decision(False, principal, asset, "DENY_REVOKED", path, now_iso())
        elif not self.is_explicitly_authorized(principal, asset):
            # 关键：由 equivalentClass / subClassOf / closeMatch / 属性链推导出的
            # 候选资产，一律拒绝，且留下可审计的扩权拒绝理由码。
            code = "DENY_INFERENCE_ESCALATION" if path else "DENY_NO_EXPLICIT_GRANT"
            d = Decision(False, principal, asset, code, path, now_iso())
        elif required_permission and required_permission not in self.permission_labels.get(principal, set()):
            d = Decision(False, principal, asset, "DENY_PERMISSION_LABEL_MISSING", path, now_iso())
        else:
            d = Decision(True, principal, asset, "ALLOW_EXPLICIT_GRANT", path, now_iso())
        self._log(d.reason_code, principal=principal, asset=asset, derivation_path=path)
        return d

    # ------------------------------------------------------------------
    def revoke(self, principal: str, asset: str, version: str | None = None) -> dict:
        was_granted = self.is_explicitly_authorized(principal, asset)
        self.grants.setdefault(principal, set()).discard(asset)
        record = {
            "principal": principal, "asset": asset,
            "version_at_revocation": version or self.model_version,
            "irreversible": REVOCATION_IRREVERSIBLE,
            "was_explicitly_granted": was_granted,
            "ts": now_iso(),
        }
        self.revocations.append(record)
        self._log("REVOKE", principal=principal, asset=asset)
        return record

    # ------------------------------------------------------------------
    def rollback_model(self, target_version: str,
                       restore_grants: dict[str, set[str]] | None = None) -> dict:
        """模型版本回退。授权状态不随模型回退；若旧版本快照试图恢复已撤销权限，逐条阻断。

        restore_grants 模拟「按模型版本连带恢复授权」的输入，用于证明规则 2
        在工程上真实生效，而不是靠文档声明。
        """
        before = self.model_version
        restore = {p: set(a) for p, a in (restore_grants or {}).items()}
        blocked: list[dict] = []
        for r in self.revocations:
            p, a = r["principal"], r["asset"]
            if a in restore.get(p, set()):
                blocked.append({"principal": p, "asset": a, "blocked_at": now_iso()})
                self._log("ROLLBACK_PRIVILEGE_RESURRECTION_BLOCKED", principal=p, asset=a)
                # 不把 a 写回 self.grants：撤销记录优先于模型版本
        self.model_version = target_version
        self._log("MODEL_ROLLBACK", version_before=before, version_after=target_version,
                  resurrection_attempts=len(blocked))
        still = sum(1 for r in self.revocations
                    if not self.is_explicitly_authorized(r["principal"], r["asset"]))
        return {
            "model_version_before": before,
            "model_version_after": target_version,
            "revocations_checked": len(self.revocations),
            "resurrection_attempts_blocked": len(blocked),
            "blocked": blocked,
            "revocations_still_effective": still,
            "grants_unchanged": True,
            "privilege_resurrection": False,
            "rule": "权限撤销后不因模型回退而恢复",
        }

    # ------------------------------------------------------------------
    def assert_no_escalation(self, alignment_records: list[dict]) -> dict:
        """检查所有对齐/映射记录均未扩大任何主体的显式授权集合。

        两条独立复核：① 记录自身不得声明授权效果；② grants 相对初始快照
        不得出现任何新增项（映射只允许减少授权，即 revoke，不允许增加）。
        """
        escalations: list[dict] = []
        for rec in alignment_records:
            if rec.get("authorization_effect", "none") != "none":
                escalations.append({"record": rec.get("id"), "reason": "记录声明了授权效果"})
        for p, assets in self.grants.items():
            newly_added = assets - self._initial_grants.get(p, set())
            for a in sorted(newly_added):
                escalations.append({"principal": p, "asset": a, "reason": "映射后授权集合出现新增项"})
        self._log("NO_ESCALATION_CHECKED", records=len(alignment_records),
                  escalations=len(escalations))
        return {
            "alignment_records_checked": len(alignment_records),
            "grant_pairs_checked": sum(len(a) for a in self.grants.values()),
            "escalations_found": len(escalations),
            "escalations": escalations,
            "authorization_effect": "none",
            "rule": "概念映射、近似或继承不自动扩大授权",
        }

    # ------------------------------------------------------------------
    def snapshot(self) -> dict:
        return {p: sorted(a) for p, a in sorted(self.grants.items())}

    def export(self, path) -> None:
        write_json(path, {
            "generated_at": now_iso(),
            "model_version": self.model_version,
            "rules": [
                "概念映射、近似或继承不自动扩大授权",
                "权限撤销后不因模型回退而恢复",
                "授权唯一依据为 mvc:authorizedFor 显式授权",
            ],
            "grants_snapshot": self.snapshot(),
            "permission_labels": {p: sorted(v) for p, v in sorted(self.permission_labels.items())},
            "revocations": self.revocations,
            "events": self.events,
        })
