"""动作注册表：把 mvc:AgentAction 作为受治理、可发现、可审计的一等公民暴露。"""
from __future__ import annotations

from dataclasses import dataclass, asdict

from rdflib import Graph
from rdflib.namespace import RDF, SKOS

from ..namespaces import MVC


@dataclass(frozen=True)
class ActionSpec:
    iri: str
    label: str
    consumes: str
    governing_rule: str
    audit_record: str
    required_permission: str
    audit_required: bool

    def as_dict(self) -> dict:
        return asdict(self)


class ActionRegistry:
    """发现接口的全部输入来自本体图，不在代码里另建一套动作清单。"""

    def __init__(self, graph: Graph):
        self.graph = graph
        self._specs: dict[str, ActionSpec] = {}
        for act in graph.subjects(RDF.type, MVC.AgentAction):
            spec = ActionSpec(
                iri=str(act),
                label=str(next(graph.objects(act, SKOS.prefLabel), "")),
                consumes=str(next(graph.objects(act, MVC.consumes), "")),
                governing_rule=str(next(graph.objects(act, MVC.governedBy), "")),
                audit_record=str(next(graph.objects(act, MVC.loggedIn), "")),
                required_permission=str(next(graph.objects(act, MVC.requiredPermission), "")),
                audit_required=bool(next(graph.objects(act, MVC.auditRequired), False)),
            )
            self._specs[spec.iri] = spec

    def discover(self) -> list[dict]:
        return [self._specs[k].as_dict() for k in sorted(self._specs)]

    def get(self, iri: str) -> ActionSpec:
        return self._specs[iri]

    @property
    def size(self) -> int:
        return len(self._specs)
