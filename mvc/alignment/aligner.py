"""跨源语义映射与对齐：同词异义/异词同义消解 + 二级架构映射 + 权限规则自检。"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from rdflib.namespace import RDF, RDFS, OWL

from ..namespaces import MVC, STD, EP
from ..onto import ONTOLOGY_DIR, OntologyStore
from ..util import read_json, write_json, now_iso, sha256_file
from .access_control import SemanticAccessControl

SOURCES_FILE = Path(__file__).resolve().parent / "sources.json"


class AlignmentEngine:
    def __init__(self, store: OntologyStore | None = None, acl: SemanticAccessControl | None = None):
        self.store = store or OntologyStore()
        self.acl = acl or SemanticAccessControl.from_graph(self.store.graph)
        self.spec = read_json(SOURCES_FILE)
        self._terms = [
            {**t, "source": src, "level": meta["level"], "namespace": meta["namespace"]}
            for src, meta in self.spec["sources"].items() for t in meta["terms"]
        ]

    # ------------------------------------------------------------------
    def homonyms(self) -> list[dict]:
        """同词异义：同一 term 映射到不同概念 IRI。"""
        by_term: dict[str, list] = defaultdict(list)
        for t in self._terms:
            by_term[t["term"]].append(t)
        out = []
        for term, items in sorted(by_term.items()):
            iris = {i["mapped_iri"] for i in items}
            if len(iris) > 1:
                out.append({
                    "id": f"HOM-{len(out)+1:02d}", "type": "homonym", "term": term,
                    "senses": sorted({i["sense"] for i in items}),
                    "sources": sorted({i["source"] for i in items}),
                    "resolved_iris": sorted(iris),
                    "resolution": "不建立 exactMatch；分别保留独立 IRI，并登记 mvc:alignmentType=homonym 消解实例",
                    "authorization_effect": "none",
                })
        return out

    def synonyms(self) -> list[dict]:
        """异词同义：不同 term 映射到同一概念 IRI。"""
        by_iri: dict[str, list] = defaultdict(list)
        for t in self._terms:
            by_iri[t["mapped_iri"]].append(t)
        out = []
        for iri, items in sorted(by_iri.items()):
            terms = {i["term"] for i in items}
            if len(terms) > 1:
                out.append({
                    "id": f"SYN-{len(out)+1:02d}", "type": "synonym",
                    "terms": sorted(terms), "target": iri,
                    "sources": sorted({i["source"] for i in items}),
                    "resolution": "skos:exactMatch 合并到同一概念 IRI，登记为 synonym 对齐关系",
                    "authorization_effect": "none",
                })
        return out

    def secondary_mappings(self) -> list[dict]:
        """行业级 ↔ 通用级二级架构映射规则实例。"""
        out = []
        for i, m in enumerate(self.spec["close_matches"], 1):
            out.append({
                "id": f"MAP-{i:02d}", "type": m["type"],
                "source": m["source"], "target": m["target"],
                "level_from": m["level_from"], "level_to": m["level_to"],
                "rationale": m["rationale"],
                "authorization_effect": "none",
            })
        return out

    def records(self) -> list[dict]:
        return self.homonyms() + self.synonyms() + self.secondary_mappings()

    # ------------------------------------------------------------------
    def rule_checks(self) -> list[dict]:
        g = self.store.graph
        checks = []

        # R1 行业类必须桥接到通用级核心类
        industry_ns = (str(STD), str(EP))
        industry_classes = sorted(
            {s for s in g.subjects(RDF.type, OWL.Class) if str(s).startswith(industry_ns)}
        )
        violations = []
        for c in industry_classes:
            supers = [str(o) for o in g.objects(c, RDFS.subClassOf)]
            if not any(x.startswith(str(MVC)) for x in supers):
                violations.append(str(c))
        checks.append({"id": "R1", "check": "industry_class_has_core_superclass",
                       "rule": self.spec["architecture_rules"][0]["rule"],
                       "checked": len(industry_classes), "violations": violations,
                       "passed": not violations})

        # R2 核心本体不动
        core_sha = sha256_file(ONTOLOGY_DIR / "core.ttl")
        ext_text = ((ONTOLOGY_DIR / "industry_std.ttl").read_text(encoding="utf-8")
                    + (ONTOLOGY_DIR / "industry_ep.ttl").read_text(encoding="utf-8"))
        declares_core = ("mvc:SemanticAsset a owl:Class" in ext_text
                         or "mvc:authorizedFor a owl:ObjectProperty" in ext_text)
        checks.append({"id": "R2", "check": "core_file_unchanged_by_extension",
                       "rule": self.spec["architecture_rules"][1]["rule"],
                       "core_ttl_sha256": core_sha,
                       "extension_declares_core_classes_or_properties": declares_core,
                       "passed": not declares_core})

        # R3 对齐关系类型化
        typed = list(g.subjects(MVC.alignmentType, None))
        bad = [str(x) for x in typed if (x, RDF.type, MVC.AlignmentRelation) not in g]
        checks.append({"id": "R3", "check": "alignment_relation_typed",
                       "rule": self.spec["architecture_rules"][2]["rule"],
                       "checked": len(typed), "violations": bad, "passed": not bad})

        # R4 映射不扩权
        r4 = self.acl.assert_no_escalation(self.records())
        checks.append({"id": "R4", "check": "no_authorization_escalation",
                       "rule": self.spec["architecture_rules"][3]["rule"],
                       **r4, "passed": r4["escalations_found"] == 0})

        # R5 撤销不因回退恢复（用独立副本真实跑一遍，不污染主 ACL）
        probe = SemanticAccessControl.from_graph(g)
        p = sorted(probe.grants)[0]
        a = sorted(probe.grants[p])[0]
        probe.revoke(p, a, version="0.2.0")
        rb = probe.rollback_model("0.1.0", restore_grants={p: {a}})
        checks.append({"id": "R5", "check": "revocation_survives_rollback",
                       "rule": self.spec["architecture_rules"][4]["rule"],
                       "simulation": {"principal": p, "asset": a, **rb},
                       "passed": rb["privilege_resurrection"] is False
                                 and rb["resurrection_attempts_blocked"] >= 1})
        return checks

    # ------------------------------------------------------------------
    def produce_evidence(self, dest=None) -> dict:
        recs = self.records()
        checks = self.rule_checks()
        result = {
            "generated_at": now_iso(),
            "sources": self.spec["sources"],
            "architecture_rules": self.spec["architecture_rules"],
            "homonym_cases": self.homonyms(),
            "synonym_cases": self.synonyms(),
            "secondary_architecture_mappings": self.secondary_mappings(),
            "alignment_records": recs,
            "rule_checks": checks,
            "all_rules_passed": all(c["passed"] for c in checks),
            "authorization_effect": "none",
            "access_control": {
                "rules": [
                    "概念映射、近似或继承不自动扩大授权",
                    "权限撤销后不因模型回退而恢复",
                ],
                "grants_snapshot": self.acl.snapshot(),
            },
        }
        write_json(dest or self.store.evidence_dir / "alignment_evidence.json", result)
        self.acl.export(self.store.evidence_dir / "access_control_report.json")
        return result
