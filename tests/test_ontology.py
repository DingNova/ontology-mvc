"""形式化本体工件：可解析、SHACL 通过、双导出、公理与 IRI 唯一。"""
import json

from pyshacl import validate
from rdflib.namespace import RDF, RDFS, OWL

from mvc.namespaces import MVC


def test_all_ttl_parse_and_have_substance(store):
    assert len(store.graph) > 400
    assert len(set(store.graph.subjects(RDF.type, OWL.Class))) >= 30
    assert store.sources == ["core.ttl", "industry_std.ttl", "industry_ep.ttl", "instances.ttl"]


def test_shacl_conforms(store):
    conforms, report, _ = validate(store.graph, shacl_graph=store.shapes(), inference="none")
    assert conforms, report.serialize(format="turtle")[:2000]


def test_jsonld_export_is_valid_and_has_context(store, tmp_path):
    dest = store.export_jsonld(tmp_path / "core.jsonld")
    obj = json.loads(dest.read_text(encoding="utf-8"))
    assert "@context" in obj
    assert obj["@context"]["mvc"].startswith("https://")
    assert "@graph" in obj or isinstance(obj, list)


def test_object_and_datatype_properties_are_disjoint(store):
    objs = set(store.graph.subjects(RDF.type, OWL.ObjectProperty))
    datas = set(store.graph.subjects(RDF.type, OWL.DatatypeProperty))
    assert objs and datas
    assert not (objs & datas)


def test_object_properties_declare_domain_and_range(store):
    for p in store.graph.subjects(RDF.type, OWL.ObjectProperty):
        assert list(store.graph.objects(p, RDFS.domain)), f"{p} 缺少 rdfs:domain"
        assert list(store.graph.objects(p, RDFS.range)), f"{p} 缺少 rdfs:range"


def test_explicit_axioms_present(store):
    g = store.graph
    assert list(g.triples((None, OWL.disjointWith, None)))
    assert list(g.triples((None, OWL.inverseOf, None)))
    assert list(g.subjects(RDF.type, OWL.TransitiveProperty))
    assert list(g.subjects(RDF.type, OWL.FunctionalProperty))
    assert list(g.triples((None, OWL.propertyChainAxiom, None)))
    assert list(g.triples((None, OWL.equivalentClass, None)))


def test_iri_template_unique(store):
    seen = {}
    for s, _, iri in store.graph.triples((None, MVC.iriTemplate, None)):
        assert iri not in seen, f"IRI 冲突: {iri}"
        seen[iri] = str(s)
    assert len(seen) > 20


def test_core_not_modified_by_extensions(store):
    from mvc.alignment.aligner import AlignmentEngine
    checks = {c["id"]: c for c in AlignmentEngine(store).rule_checks()}
    assert checks["R2"]["passed"]
    assert checks["R1"]["passed"]
