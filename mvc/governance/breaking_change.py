"""语义化版本的 breaking change 检测（规划 2.1 治理证据）。

比对两个版本快照，按「删除/收缩 = breaking，新增/放宽 = additive」判定。
"""
from __future__ import annotations

from pathlib import Path

from rdflib import BNode, Graph
from rdflib.namespace import OWL, RDF, RDFS, SH

from ..onto import ROOT, EVIDENCE_DIR
from ..util import now_iso, write_json, write_text

DECLARATIONS = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.OntologyProperty)
AXIOM_PREDICATES = (
    OWL.disjointWith, OWL.inverseOf, OWL.equivalentClass, OWL.equivalentProperty,
    OWL.propertyChainAxiom, RDFS.subClassOf, RDFS.domain, RDFS.range,
)


def _load(path: Path) -> Graph:
    g = Graph()
    g.parse(path, format="turtle")
    return g


def _canon(g: Graph, term, depth: int = 0) -> str:
    """BNode 按出边结构规范化，避免 Turtle 重新解析后 BNode id 变化造成误报。"""
    if not isinstance(term, BNode) or depth > 6:
        return str(term)
    parts = sorted((str(p), _canon(g, o, depth + 1)) for p, o in g.predicate_objects(term))
    return "_bnode(" + "|".join(f"{p}:{o}" for p, o in parts) + ")"


def _axiom_set(g: Graph, predicate) -> set[tuple[str, str]]:
    return {(str(s), _canon(g, o)) for s, _, o in g.triples((None, predicate, None))}


def detect(old: Graph, new: Graph) -> dict:
    breaking: list[dict] = []
    additive: list[dict] = []
    warnings: list[dict] = []

    # ① 声明删除（类/属性/本体属性）→ breaking
    for t in DECLARATIONS:
        o, n = set(old.subjects(RDF.type, t)), set(new.subjects(RDF.type, t))
        for x in sorted(o - n, key=str):
            breaking.append({"kind": "declaration_removed", "type": str(t).split("#")[-1],
                             "iri": str(x), "why": "删除已发布的类型声明破坏下游引用"})
        for x in sorted(n - o, key=str):
            additive.append({"kind": "declaration_added", "type": str(t).split("#")[-1], "iri": str(x)})

    # ② 公理/定义域/值域/子类声明删除 → breaking
    for p in AXIOM_PREDICATES:
        o = _axiom_set(old, p)
        n = _axiom_set(new, p)
        for s, o2 in sorted(o - n):
            breaking.append({"kind": "axiom_removed", "predicate": str(p).split("#")[-1],
                             "subject": s, "object": o2,
                             "why": "删除公理/定义域/值域/子类声明属于语义收缩"})
        for s, o2 in sorted(n - o):
            additive.append({"kind": "axiom_added", "predicate": str(p).split("#")[-1],
                             "subject": s, "object": o2})

    # ③ SHACL 约束收紧 → warning（可能影响既有实例合规，但不必然 breaking）
    old_min = {(str(s), str(path)): int(v) for s, path, v in old.triples((None, SH.minCount, None))}
    new_min = {(str(s), str(path)): int(v) for s, path, v in new.triples((None, SH.minCount, None))}
    for k, v in sorted(new_min.items()):
        if v > old_min.get(k, 0):
            warnings.append({"kind": "shacl_mincount_tightened", "shape": k[0],
                             "path": k[1], "from": old_min.get(k, 0), "to": v})

    return {
        "generated_at": now_iso(),
        "policy": "删除或收缩已发布的声明/公理/定义域/值域 = breaking；新增/放宽 = additive；SHACL 收紧 = warning",
        "old_version": "0.1.0", "new_version": "0.2.0",
        "breaking_count": len(breaking), "additive_count": len(additive),
        "warning_count": len(warnings),
        "breaking": breaking, "additive": additive, "warnings": warnings,
        "decision": "NO_BREAKING" if not breaking else "BREAKING_DETECTED",
    }


def run(root: Path | None = None) -> dict:
    root = Path(root) if root else ROOT
    vs = root / "evidence" / "versions"
    report = detect(_load(vs / "v0.1.0.ttl"), _load(vs / "v0.2.0.ttl"))
    report["source_files"] = ["evidence/versions/v0.1.0.ttl", "evidence/versions/v0.2.0.ttl"]
    write_json(root / "evidence" / "breaking_change_report.json", report)
    write_text(root / "verification" / "breaking_change.md", "\n".join([
        "# Breaking change 检测（语义化版本治理证据）", "",
        f"> 生成时间：{report['generated_at']}　|　判定：`{report['decision']}`",
        "",
        report["policy"], "",
        f"- v0.1.0 → v0.2.0：breaking {report['breaking_count']}、additive {report['additive_count']}、"
        f"warning {report['warning_count']}",
        "- 机器可读报告：`evidence/breaking_change_report.json`；接入 `release_gate` 作为硬检查项。",
        "",
        "## Breaking 明细", "",
    ] + ([f"- `{x['kind']}` {x.get('iri', x.get('subject'))} — {x['why']}" for x in report["breaking"]]
         or ["- 无"]) + ["", "## 复现", "", "```bash", "python -m mvc report", "```", ""]))
    return report
