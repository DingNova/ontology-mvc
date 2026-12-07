"""形式化本体工件的加载、双导出与 SHACL 形状加载。"""
from __future__ import annotations

import json
from pathlib import Path

from rdflib import Graph
from rdflib.namespace import RDF, RDFS, OWL, SH

from .namespaces import JSONLD_CONTEXT, PREFIXES, IRI_PLACEHOLDER_NOTE
from .util import sha256_text

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY_DIR = ROOT / "ontology"
EVIDENCE_DIR = ROOT / "evidence"

DATA_FILES = ("core.ttl", "industry_std.ttl", "industry_ep.ttl", "instances.ttl")
SHAPES_FILE = ROOT / "shapes" / "shacl.ttl"


class OntologyStore:
    """把核心本体 + 两个行业扩展 + ABox 实例合并为一张 RDF 图。

    核心本体文件（core.ttl）从不由行业扩展改写，仅在加载时合并 —— 这是
    「核心本体不动、行业用独立命名空间扩展」在运行期的落实。
    """

    def __init__(self, evidence_dir: Path | None = None):
        self.evidence_dir = Path(evidence_dir) if evidence_dir else EVIDENCE_DIR
        self.graph = Graph()
        self.sources: list[str] = []
        for name in DATA_FILES:
            path = ONTOLOGY_DIR / name
            self.graph.parse(path, format="turtle")
            self.sources.append(name)
        for prefix, uri in PREFIXES.items():
            self.graph.bind(prefix, uri, override=False)

    # ---------- 形状 ----------
    def shapes(self) -> Graph:
        g = Graph()
        g.parse(SHAPES_FILE, format="turtle")
        for prefix, uri in PREFIXES.items():
            g.bind(prefix, uri, override=False)
        return g

    # ---------- 导出 ----------
    def export_jsonld(self, dest: Path) -> Path:
        raw = self.graph.serialize(format="json-ld", context=JSONLD_CONTEXT, auto_compact=True)
        obj = json.loads(raw)
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return dest

    def export_turtle_snapshot(self, dest: Path) -> Path:
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        self.graph.serialize(destination=str(dest), format="turtle")
        return dest

    # ---------- 结构统计（供 CQ 与质量评估使用）----------
    def stats(self) -> dict:
        g = self.graph
        return {
            "triples": len(g),
            "owl_classes": len(set(g.subjects(RDF.type, OWL.Class))),
            "object_properties": len(set(g.subjects(RDF.type, OWL.ObjectProperty))),
            "datatype_properties": len(set(g.subjects(RDF.type, OWL.DatatypeProperty))),
            "named_individuals": len(set(g.subjects(RDF.type, OWL.NamedIndividual))),
            "shacl_node_shapes": len(set(self.shapes().subjects(RDF.type, SH.NodeShape))),
            "subclass_axioms": len(list(g.triples((None, RDFS.subClassOf, None)))),
            "sources": self.sources,
            "graph_sha256": sha256_text("\n".join(sorted(str(t) for t in g))),
            "iri_placeholder_note": IRI_PLACEHOLDER_NOTE,
        }
