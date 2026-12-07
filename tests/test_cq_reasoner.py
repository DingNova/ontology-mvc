"""CQ 测试集、推理链路可追溯与语义冲突检测。"""


def test_all_cq_pass(verified):
    cq = verified["cq"]
    assert cq["passed"] == cq["total"] == 20
    assert cq["pass_rate"] == 1.0
    assert cq["inference_consistency_checks"]


def test_reasoner_is_deterministic(store):
    from mvc.reasoner import Reasoner
    a = Reasoner(store.graph).closure(6)
    b = Reasoner(store.graph).closure(6)
    assert a.inferred_count == b.inferred_count == 52
    assert [s["derived"] for s in a.steps] == [s["derived"] for s in b.steps]


def test_inference_trace_has_full_provenance(store):
    from mvc.reasoner import Reasoner
    steps = Reasoner(store.graph).closure(6).steps
    assert steps
    for s in steps:
        assert {"seq", "rule", "rule_label", "depth", "derived", "premises"} <= set(s)
        assert s["premises"], "每条推导必须有前提三元组"
        assert s["rule"].startswith("R-")
    assert any(s["rule"] == "R-PROPERTY-CHAIN" for s in steps)
    assert any(s["rule"] == "R-INVERSE" for s in steps)


def test_no_semantic_conflicts(verified):
    assert verified["consistency"]["semantic_conflict_count"] == 0
    assert verified["consistency"]["overall_consistent"] is True
    assert verified["consistency"]["inference_consistency"] is True


def test_consistency_report_links_to_cq_and_shacl(verified):
    c = verified["consistency"]
    assert c["shacl_conforms"] is True
    assert c["shacl_violations"] == 0
    assert c["cq_pass_rate"] == 1.0
