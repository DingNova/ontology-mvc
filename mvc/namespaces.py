"""全局命名空间与 IRI 约定（唯一来源，禁止在别处硬编码 IRI 前缀）。"""
from rdflib import Namespace
from rdflib.namespace import RDF, RDFS, OWL, XSD, SKOS, SH, DCTERMS

MVC = Namespace("https://example.org/onto/mvc-core#")
STD = Namespace("https://example.org/onto/std-digital#")
EP = Namespace("https://example.org/onto/electric-power#")
SHAPES = Namespace("https://example.org/onto/mvc-shapes#")
DATA = Namespace("https://example.org/data/mvc#")

# 前缀表：同时用于 Turtle 绑定与 JSON-LD @context
PREFIXES = {
    "mvc": str(MVC),
    "std": str(STD),
    "ep": str(EP),
    "sh": str(SH),
    "owl": str(OWL),
    "rdf": str(RDF),
    "rdfs": str(RDFS),
    "xsd": str(XSD),
    "skos": str(SKOS),
    "dct": str(DCTERMS),
    "d": str(DATA),
}

JSONLD_CONTEXT = dict(PREFIXES)
JSONLD_CONTEXT.update({
    "iriTemplate": {"@id": str(MVC.iriTemplate), "@type": str(XSD.string)},
    "namespaceIRI": {"@id": str(MVC.namespaceIRI)},
    "versionTag": {"@id": str(MVC.versionTag)},
    "clauseNo": {"@id": str(MVC.clauseNo)},
    "verificationStatus": {"@id": str(MVC.verificationStatus)},
    "alignmentType": {"@id": str(MVC.alignmentType)},
    "requiredPermission": {"@id": str(MVC.requiredPermission)},
    "auditRequired": {"@id": str(MVC.auditRequired), "@type": str(XSD.boolean)},
    "sourceId": {"@id": str(MVC.sourceId)},
    "issuedAt": {"@id": str(MVC.issuedAt), "@type": str(XSD.dateTime)},
    "passRate": {"@id": str(MVC.passRate), "@type": str(XSD.decimal)},
    "label": {"@id": str(SKOS.prefLabel)},
})

IRI_PLACEHOLDER_NOTE = (
    "IRI 前缀 https://example.org/ 为演示占位。"
    "正式发布/贯标前须人工注册持久 IRI（w3id.org 或本单位域名）并批量替换。"
)
