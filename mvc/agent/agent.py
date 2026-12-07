"""智能体消费层：本体作为 Agent 调用的语义控制层。

查询 — 推理 — 动作三段全部留记录；动作是受治理、可发现、可审计的一等公民；
写回以新增三元组落到 agent_writeback.ttl，并由哈希链审计日志留痕。
"""
from __future__ import annotations

from pyshacl import validate
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF, XSD, SKOS

from ..alignment.access_control import SemanticAccessControl
from ..namespaces import DATA, MVC, PREFIXES
from ..onto import OntologyStore
from ..reasoner import Reasoner
from ..util import append_jsonl, now_iso, reset_jsonl, sha256_text, write_json
from .actions import ActionRegistry
from .audit_log import AuditLog

QUERY_COVERAGE = """
PREFIX mvc: <https://example.org/onto/mvc-core#>
SELECT DISTINCT ?ci WHERE { ?ci a mvc:CapabilityItem ; mvc:evidencedBy ?ev }
"""

ANALYST = str(DATA["pr-analyst"])
TARIFF_RULE = "https://example.org/onto/electric-power#CM-TariffRule"
SEMANTIC_RULE = str(MVC.SemanticRule)


class OntologyAgent:
    def __init__(self, store: OntologyStore | None = None):
        self.store = store or OntologyStore()
        self.ev = self.store.evidence_dir
        self.registry = ActionRegistry(self.store.graph)
        # 会话内独立 ACL 副本：会话中的撤销不影响治理层主 ACL
        self.acl = SemanticAccessControl.from_graph(self.store.graph)
        self.writeback = Graph()
        for prefix, uri in PREFIXES.items():
            self.writeback.bind(prefix, uri, override=False)
        for t in self.store.graph:
            self.writeback.add(t)
        self.trace_path = self.ev / "agent_trace.jsonl"
        self.log_path = self.ev / "agent_audit_log.jsonl"
        self.session_id = "MVC-AGENT-0.2.0"
        self.steps: list[dict] = []
        self.new_triples: list[list[str]] = []

    # ------------------------------------------------------------------
    def _step(self, phase: str, **fields) -> dict:
        audit = self.log.append({
            "session_id": self.session_id, "step": len(self.steps) + 1,
            "phase": phase, **fields,
        })
        rec = {
            "session_id": self.session_id, "step": len(self.steps) + 1,
            "phase": phase, "ts": audit["ts"], "audit_hash": audit["hash"], **fields,
        }
        self.steps.append(rec)
        append_jsonl(self.trace_path, rec)
        return rec

    def _add_triple(self, s, p, o) -> None:
        triple = (s, p, o)
        if triple not in self.writeback:
            self.writeback.add(triple)
            self.new_triples.append([str(s), str(p), str(o)])

    # ------------------------------------------------------------------
    def run_session(self) -> dict:
        ev = self.ev
        reset_jsonl(self.trace_path)
        reset_jsonl(self.log_path)
        self.log = AuditLog(self.log_path)

        # 0) 发现（一等公民）
        actions = self.registry.discover()
        write_json(ev / "agent_actions.json", {
            "generated_at": now_iso(), "discovery_source": "本体图 mvc:AgentAction",
            "count": self.registry.size, "actions": actions,
        })
        self._step("DISCOVER", input="ActionRegistry.discover()",
                   output=f"{len(actions)} actions", action_iris=[a["iri"] for a in actions])

        # 1) 查询段
        rows = list(self.store.graph.query(QUERY_COVERAGE))
        self._step("QUERY", input="SPARQL: 能力项覆盖查询",
                   output=f"{len(rows)} capability items",
                   query_sha256=sha256_text(QUERY_COVERAGE))

        # 2) 推理段
        closure = Reasoner(self.store.graph).closure(max_depth=6)
        chain = [{"seq": s["seq"], "rule": s["rule"], "derived": s["derived"]}
                 for s in closure.steps[:5]]
        self._step("REASON", input="Reasoner.closure(max_depth=6)",
                   output=f"{closure.inferred_count} inferred triples",
                   inference_chain_sample=chain,
                   trace_ref=f"inference_trace.jsonl (1..{closure.inferred_count})")

        # 3) 动作段：三次真实判定（放行 / 推理扩权拒绝 / 撤销后拒绝）
        q_action = self.registry.get(str(DATA["act-query-capability-coverage"]))
        asset = q_action.consumes

        d1 = self.acl.authorize(ANALYST, asset, required_permission=q_action.required_permission)
        self._step("ACT", action_iri=q_action.iri, principal=ANALYST, asset=asset,
                   permission_decision=d1.as_dict(), writeback=d1.allowed)
        if d1.allowed:
            self._do_writeback(1, q_action, asset)

        d2 = self.acl.authorize(
            ANALYST, TARIFF_RULE,
            derivation_path=["skos:closeMatch", SEMANTIC_RULE, "rdfs:subClassOf", TARIFF_RULE],
            required_permission="semantic:write",
        )
        self._step("ACT", action_iri=str(DATA["act-writeback-alignment"]), principal=ANALYST,
                   asset=TARIFF_RULE, permission_decision=d2.as_dict(), writeback=d2.allowed,
                   note="由 closeMatch/继承推导出的候选资产，不得据此扩大授权")

        self.acl.revoke(ANALYST, asset, version="0.2.0")
        d3 = self.acl.authorize(ANALYST, asset, required_permission=q_action.required_permission)
        self._step("ACT", action_iri=q_action.iri, principal=ANALYST, asset=asset,
                   permission_decision=d3.as_dict(), writeback=d3.allowed,
                   note="权限撤销后立即生效；模型回退不得恢复（治理层复验）")

        # 4) 写回产物 + 写回后 SHACL 一致性
        self.writeback.serialize(destination=str(ev / "agent_writeback.ttl"), format="turtle")
        conforms, report, _ = validate(self.writeback, shacl_graph=self.store.shapes(), inference="none")
        write_json(ev / "agent_writeback_shacl.json", {
            "generated_at": now_iso(), "conforms": bool(conforms),
            "results_graph_triples": len(report),
        })

        chain_check = self.log.verify_chain()
        session = {
            "generated_at": now_iso(), "session_id": self.session_id,
            "three_phases": ["QUERY", "REASON", "ACT"],
            "steps": len(self.steps),
            "discovered_actions": len(actions),
            "query_row_count": len(rows),
            "inferred_triples": closure.inferred_count,
            "writeback_new_triples": self.new_triples,
            "writeback_shacl_conforms": bool(conforms),
            "permission_decisions": [s["permission_decision"] for s in self.steps
                                     if s["phase"] == "ACT"],
            "audit_chain": chain_check,
            "acl_state_after_session": {"grants": self.acl.snapshot(),
                                        "revocations": self.acl.revocations},
            "trace_file": "evidence/agent_trace.jsonl",
            "audit_log_file": "evidence/agent_audit_log.jsonl",
        }
        write_json(ev / "agent_session.json", session)
        return session

    def _do_writeback(self, seq: int, action, asset: str) -> None:
        audit = URIRef(str(DATA[f"agent-audit-{seq:02d}"]))
        inferred = URIRef(str(DATA[f"agent-inference-{seq:02d}"]))
        iri = str(DATA[f"agent-audit-{seq:02d}"])
        self._add_triple(audit, RDF.type, MVC.AuditRecord)
        self._add_triple(audit, RDF.type, MVC.SemanticAsset)
        self._add_triple(audit, MVC.iriTemplate, Literal(iri, datatype=XSD.string))
        self._add_triple(audit, MVC.issuedAt, Literal("2026-12-06T18:30:00+08:00", datatype=XSD.dateTime))
        self._add_triple(audit, MVC.derivedFrom, URIRef(asset))
        self._add_triple(audit, SKOS.prefLabel, Literal("智能体写回审计记录", lang="zh"))
        self._add_triple(URIRef(action.iri), MVC.loggedIn, audit)

        self._add_triple(inferred, RDF.type, MVC.InferenceResult)
        self._add_triple(inferred, RDF.type, MVC.SemanticAsset)
        self._add_triple(inferred, MVC.iriTemplate,
                         Literal(str(DATA[f"agent-inference-{seq:02d}"]), datatype=XSD.string))
        self._add_triple(inferred, MVC.derivedFrom, URIRef(asset))
