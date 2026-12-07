"""版本比对、发布门禁、历史回滚归档。"""
from __future__ import annotations

from pathlib import Path

from rdflib import Graph

from ..namespaces import MVC
from ..onto import EVIDENCE_DIR
from ..util import now_iso, write_json

REQUIRED_EVIDENCE = [
    "cq_report.json", "shacl_report.json", "shacl_report.ttl", "consistency_report.json",
    "inference_trace.jsonl", "inference_summary.json", "ontology_stats.json",
    "core.jsonld", "core_snapshot.ttl", "alignment_evidence.json", "access_control_report.json",
    "agent_actions.json", "agent_trace.jsonl", "agent_audit_log.jsonl",
    "agent_writeback.ttl", "agent_writeback_shacl.json", "agent_session.json",
    "conformance_matrix.json", "metrics.json",
    "breaking_change_report.json", "invariant_counterexamples.json",
]


def read_grants(graph: Graph) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for p, _, a in graph.triples((None, MVC.authorizedFor, None)):
        out.setdefault(str(p), set()).add(str(a))
    return out


class VersionStore:
    def __init__(self, evidence_dir: Path | None = None):
        self.ev = Path(evidence_dir) if evidence_dir else EVIDENCE_DIR
        self.versions = self.ev / "versions"
        self.archive = self.ev / "archive"
        self.versions.mkdir(parents=True, exist_ok=True)
        self.archive.mkdir(parents=True, exist_ok=True)

    def save(self, graph: Graph, tag: str, filename: str | None = None) -> Path:
        dest = self.versions / (filename or f"v{tag}.ttl")
        graph.serialize(destination=str(dest), format="turtle")
        return dest

    def load(self, tag: str) -> Graph:
        g = Graph()
        g.parse(self.versions / f"v{tag}.ttl", format="turtle")
        return g

    def diff(self, tag_a: str, tag_b: str) -> dict:
        a = {(str(s), str(p), str(o)) for s, p, o in self.load(tag_a)}
        b = {(str(s), str(p), str(o)) for s, p, o in self.load(tag_b)}
        return {
            "from": tag_a, "to": tag_b,
            "added_count": len(b - a), "removed_count": len(a - b),
            "added": [list(x) for x in sorted(b - a)],
            "removed": [list(x) for x in sorted(a - b)],
        }

    def archive_current(self, graph: Graph, target_tag: str) -> Path:
        dest = self.archive / f"pre_rollback_to_{target_tag}.ttl"
        graph.serialize(destination=str(dest), format="turtle")
        return dest


def release_gate(root: Path, extra_checks: dict | None = None) -> dict:
    """发布门禁：全部机器可判据为真才放行；人工核验项显式列出但不静默放行。"""
    ev = root / "evidence"
    from ..util import read_json

    def get(name):
        p = ev / name
        return read_json(p) if p.exists() and p.stat().st_size > 0 else {}

    cq, shacl, cons = get("cq_report.json"), get("shacl_report.json"), get("consistency_report.json")
    align, agent = get("alignment_evidence.json"), get("agent_session.json")
    wb = get("agent_writeback_shacl.json")
    matrix = get("conformance_matrix.json")
    breaking = get("breaking_change_report.json")
    invariants = get("invariant_counterexamples.json")

    checks = [
        ("SHACL 校验通过", bool(shacl.get("conforms"))),
        ("CQ 通过率 100%", cq.get("pass_rate") == 1.0),
        ("语义冲突数 = 0", cons.get("semantic_conflict_count") == 0),
        ("推理一致性", bool(cons.get("inference_consistency"))),
        ("对齐与权限 5 条规则全通过", bool(align.get("all_rules_passed"))),
        ("智能体审计哈希链有效", bool(agent.get("audit_chain", {}).get("chain_valid"))),
        ("写回后 SHACL 仍通过", bool(wb.get("conforms"))),
        ("符合性对照表无待补行", matrix.get("counts", {}).get("partial", 1) == 0),
        ("breaking change 检测通过", breaking.get("decision") == "NO_BREAKING"),
        ("不变式反例集全部通过", bool(invariants.get("all_passed"))),
    ]
    missing = [f for f in REQUIRED_EVIDENCE if not (ev / f).exists() or (ev / f).stat().st_size == 0]
    checks.append(("证据文件齐全", not missing))
    if extra_checks:
        checks.extend(extra_checks.items())

    failed = [name for name, ok in checks if not ok]
    result = {
        "generated_at": now_iso(),
        "policy": "CQ/SHACL/冲突/权限回归/审计链全绿才放行；人工核验项显式登记，不视为已满足",
        "checks": [{"name": n, "passed": bool(ok)} for n, ok in checks],
        "failed_checks": failed,
        "missing_evidence_files": missing,
        "human_review_pending": [h["item"] for h in matrix.get("human_rows", [])],
        "decision": "PASS" if not failed else "BLOCKED",
    }
    write_json(ev / "release_gate.json", result)
    return result
