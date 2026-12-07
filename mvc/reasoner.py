"""RDFS/OWL 推理子集 + 语义冲突检测 + 推理链路可追溯记录。

每条推导三元组都保留 (rule_id, premises, depth)，落盘为
evidence/inference_trace.jsonl，满足「推理链路可追溯」的举证要求。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

from rdflib import Graph, URIRef, BNode
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, OWL

RULE_LABELS = {
    "R-SUBCLASS-TRANS": "rdfs:subClassOf 传递闭包（A-04）",
    "R-TYPE-UP": "实例类型沿类层次上推",
    "R-DOMAIN": "rdfs:domain 推导主体类型（A-05 定义域/值域/方向）",
    "R-RANGE": "rdfs:range 推导客体类型（A-05 定义域/值域/方向）",
    "R-INVERSE": "owl:inverseOf 双向关系方向（A-05）",
    "R-SYMMETRIC": "owl:SymmetricProperty 对称性",
    "R-TRANSITIVE": "owl:TransitiveProperty 传递性（A-04）",
    "R-EQ-CLASS": "owl:equivalentClass 等价类推导",
    "R-EQ-PROPERTY": "owl:equivalentProperty 等价属性推导",
    "R-PROPERTY-CHAIN": "owl:propertyChainAxiom 属性链（A-08）",
}

CONFLICT_LABELS = {
    "C-DISJOINT": "实例同时属于 owl:disjointWith 的两个类（A-01/A-02）",
    "C-FUNCTIONAL": "owl:FunctionalProperty 出现两个不同取值（A-03）",
    "C-DOMAIN-RANGE-VIOLATION": "属性主/客体类型与 domain/range 声明的不相交类冲突",
}


def _t(triple) -> list[str]:
    return [str(triple[0]), str(triple[1]), str(triple[2])]


@dataclass
class ClosureResult:
    facts: Graph
    steps: list[dict] = field(default_factory=list)
    conflicts: list[dict] = field(default_factory=list)
    depth_reached: int = 0

    @property
    def inferred_count(self) -> int:
        return len(self.steps)

    def to_dict(self) -> dict:
        return {
            "inferred_triples": self.inferred_count,
            "depth_reached": self.depth_reached,
            "rules_fired": sorted({s["rule"] for s in self.steps}),
            "rule_labels": RULE_LABELS,
            "conflict_count": len(self.conflicts),
            "conflicts": self.conflicts,
            "steps": self.steps,
        }


class Reasoner:
    """在给定 RDF 图上求推理闭包，不做任何外部调用，结果完全可复现。"""

    def __init__(self, graph: Graph):
        self.base = graph
        self.facts = Graph()
        for triple in graph:
            self.facts.add(triple)
        self.steps: list[dict] = []
        self._seen: set[tuple] = set(self.facts)

    # ------------------------------------------------------------------
    def _triples(self, pattern):
        """确定性排序的三元组迭代：保证推理链路跨进程完全一致。"""
        return sorted(self.facts.triples(pattern), key=lambda x: tuple(str(i) for i in x))

    def _emit(self, triple, rule: str, premises: list, depth: int) -> bool:
        if triple in self._seen:
            return False
        self._seen.add(triple)
        self.facts.add(triple)
        self.steps.append({
            "seq": len(self.steps) + 1,
            "rule": rule,
            "rule_label": RULE_LABELS[rule],
            "depth": depth,
            "derived": _t(triple),
            "premises": [_t(p) for p in premises],
        })
        return True

    # ------------------------------------------------------------------
    def _rules(self, depth: int) -> int:
        f = self.facts
        added = 0

        # R-SUBCLASS-TRANS
        subs = list(self._triples((None, RDFS.subClassOf, None)))
        for (a, p1, b), (b2, p2, c) in product(subs, subs):
            if b == b2 and a != c and not isinstance(a, BNode) and not isinstance(c, BNode):
                added += self._emit((a, RDFS.subClassOf, c), "R-SUBCLASS-TRANS",
                                   [(a, p1, b), (b2, p2, c)], depth)

        # R-TYPE-UP
        for (x, _, a), (a2, p2, b) in product(list(self._triples((None, RDF.type, None))), subs):
            if a == a2:
                added += self._emit((x, RDF.type, b), "R-TYPE-UP",
                                   [(x, RDF.type, a), (a2, p2, b)], depth)

        # R-DOMAIN / R-RANGE
        for (p, _, c), (s, p2, o) in product(
            list(self._triples((None, RDFS.domain, None))), list(self._triples((None, None, None)))
        ):
            if p == p2:
                added += self._emit((s, RDF.type, c), "R-DOMAIN",
                                   [(p, RDFS.domain, c), (s, p2, o)], depth)
        for (p, _, c), (s, p2, o) in product(
            list(self._triples((None, RDFS.range, None))), list(self._triples((None, None, None)))
        ):
            if p == p2 and isinstance(o, (URIRef, BNode)):
                added += self._emit((o, RDF.type, c), "R-RANGE",
                                   [(p, RDFS.range, c), (s, p2, o)], depth)

        # R-INVERSE
        for p, _, q in self._triples((None, OWL.inverseOf, None)):
            for s, p2, o in list(self._triples((None, p, None))):
                added += self._emit((o, q, s), "R-INVERSE",
                                   [(p, OWL.inverseOf, q), (s, p2, o)], depth)
            for s, q2, o in list(self._triples((None, q, None))):
                added += self._emit((o, p, s), "R-INVERSE",
                                   [(p, OWL.inverseOf, q), (s, q2, o)], depth)

        # R-SYMMETRIC
        for p in set(f.subjects(RDF.type, OWL.SymmetricProperty)):
            for s, p2, o in list(self._triples((None, p, None))):
                added += self._emit((o, p, s), "R-SYMMETRIC",
                                   [(p, RDF.type, OWL.SymmetricProperty), (s, p2, o)], depth)

        # R-TRANSITIVE
        for p in set(f.subjects(RDF.type, OWL.TransitiveProperty)):
            ts = list(self._triples((None, p, None)))
            for (s, p1, o), (o2, p2, z) in product(ts, ts):
                if o == o2 and s != z:
                    added += self._emit((s, p, z), "R-TRANSITIVE",
                                       [(s, p1, o), (o2, p2, z)], depth)

        # R-EQ-CLASS
        for a, _, b in self._triples((None, OWL.equivalentClass, None)):
            if isinstance(b, BNode):
                continue
            for x, _, a2 in list(self._triples((None, RDF.type, a))):
                added += self._emit((x, RDF.type, b), "R-EQ-CLASS",
                                   [(a, OWL.equivalentClass, b), (x, RDF.type, a2)], depth)
            for x, _, b2 in list(self._triples((None, RDF.type, b))):
                added += self._emit((x, RDF.type, a), "R-EQ-CLASS",
                                   [(a, OWL.equivalentClass, b), (x, RDF.type, b2)], depth)

        # R-EQ-PROPERTY
        for p, _, q in self._triples((None, OWL.equivalentProperty, None)):
            for s, p1, o in list(self._triples((None, p, None))):
                added += self._emit((s, q, o), "R-EQ-PROPERTY",
                                   [(p, OWL.equivalentProperty, q), (s, p1, o)], depth)

        # R-PROPERTY-CHAIN (OWL2)
        for p, _, head in self._triples((None, OWL.propertyChainAxiom, None)):
            try:
                chain = [x for x in Collection(f, head)]
            except Exception:
                continue
            if len(chain) < 2:
                continue
            # 支持任意长度链的逐步连接（此处数据集中为 2 段）
            paths: list[tuple] = [(s, o) for s, _, o in self._triples((None, chain[0], None))]
            premise_pool: dict[tuple, list] = {(s, o): [(s, chain[0], o)] for s, o in paths}
            for q in chain[1:]:
                nxt: dict[tuple, list] = {}
                for (s, mid), prem in premise_pool.items():
                    for mid2, q2, z in list(self._triples((None, q, None))):
                        if mid2 == mid:
                            key = (s, z)
                            nxt.setdefault(key, prem + [(mid2, q2, z)])
                premise_pool = nxt
            for (s, z), prem in premise_pool.items():
                added += self._emit((s, p, z), "R-PROPERTY-CHAIN", prem, depth)

        return added

    # ------------------------------------------------------------------
    def _detect_conflicts(self) -> list[dict]:
        f = self.facts
        conflicts: list[dict] = []
        disjoint = set()
        for a, _, b in self._triples((None, OWL.disjointWith, None)):
            disjoint.add((a, b))
            disjoint.add((b, a))
        types: dict[URIRef, set] = {}
        for s, _, o in self._triples((None, RDF.type, None)):
            types.setdefault(s, set()).add(o)
        for s, ts in types.items():
            for a, b in disjoint:
                if a in ts and b in ts:
                    conflicts.append({
                        "type": "C-DISJOINT", "label": CONFLICT_LABELS["C-DISJOINT"],
                        "subject": str(s), "class_a": str(a), "class_b": str(b),
                        "premises": [[str(s), str(RDF.type), str(a)], [str(s), str(RDF.type), str(b)]],
                    })
        for p in set(f.subjects(RDF.type, OWL.FunctionalProperty)):
            by_s: dict = {}
            for s, p1, o in self._triples((None, p, None)):
                by_s.setdefault(s, set()).add(o)
            for s, os in by_s.items():
                if len(os) > 1:
                    conflicts.append({
                        "type": "C-FUNCTIONAL", "label": CONFLICT_LABELS["C-FUNCTIONAL"],
                        "subject": str(s), "property": str(p),
                        "values": sorted(str(o) for o in os),
                    })
        for (p, _, dom), (p2, _, rng) in product(
            list(self._triples((None, RDFS.domain, None))), list(self._triples((None, RDFS.range, None)))
        ):
            if p != p2:
                continue
            for s, p3, o in list(self._triples((None, p, None))):
                st, ot = types.get(s, set()), types.get(o, set())
                for a, b in disjoint:
                    if (a in st and dom == b) or (b in st and dom == a):
                        conflicts.append({
                            "type": "C-DOMAIN-RANGE-VIOLATION",
                            "label": CONFLICT_LABELS["C-DOMAIN-RANGE-VIOLATION"],
                            "subject": str(s), "property": str(p), "declared_domain": str(dom),
                        })
                    if (a in ot and rng == b) or (b in ot and rng == a):
                        conflicts.append({
                            "type": "C-DOMAIN-RANGE-VIOLATION",
                            "label": CONFLICT_LABELS["C-DOMAIN-RANGE-VIOLATION"],
                            "object": str(o), "property": str(p), "declared_range": str(rng),
                        })
        # 去重
        seen, uniq = set(), []
        for c in conflicts:
            key = str(sorted(c.items()))
            if key not in seen:
                seen.add(key)
                uniq.append(c)
        return uniq

    # ------------------------------------------------------------------
    def closure(self, max_depth: int = 6) -> ClosureResult:
        for depth in range(1, max_depth + 1):
            added = self._rules(depth)
            if added == 0:
                return ClosureResult(self.facts, self.steps, self._detect_conflicts(), depth - 1)
        return ClosureResult(self.facts, self.steps, self._detect_conflicts(), max_depth)
