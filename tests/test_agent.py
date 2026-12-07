"""智能体消费层：三段闭环、动作一等公民、写回留痕与哈希链。"""


def test_action_registry_discovers_from_ontology(store):
    from mvc.agent.actions import ActionRegistry
    reg = ActionRegistry(store.graph)
    actions = reg.discover()
    assert len(actions) == 3
    for a in actions:
        assert a["iri"] and a["governing_rule"] and a["audit_record"]
        assert a["required_permission"] and a["audit_required"] is True
        assert a["consumes"]


def test_agent_three_phase_session():
    from mvc.agent.agent import OntologyAgent
    s = OntologyAgent().run_session()
    assert s["three_phases"] == ["QUERY", "REASON", "ACT"]
    assert s["steps"] == 6
    assert s["query_row_count"] == 20
    assert s["inferred_triples"] == 52
    assert s["discovered_actions"] == 3


def test_permission_decisions_cover_three_codes():
    from mvc.agent.agent import OntologyAgent
    s = OntologyAgent().run_session()
    codes = [d["reason_code"] for d in s["permission_decisions"]]
    assert codes == ["ALLOW_EXPLICIT_GRANT", "DENY_INFERENCE_ESCALATION", "DENY_REVOKED"]


def test_writeback_is_shacl_valid():
    from mvc.agent.agent import OntologyAgent
    s = OntologyAgent().run_session()
    assert len(s["writeback_new_triples"]) == 11
    assert s["writeback_shacl_conforms"] is True


def test_audit_hash_chain_valid():
    from mvc.agent.agent import OntologyAgent
    s = OntologyAgent().run_session()
    c = s["audit_chain"]
    assert c["entries"] == 6
    assert c["broken_links"] == []
    assert c["chain_valid"] is True


def test_audit_chain_detects_tampering(tmp_path):
    from mvc.agent.audit_log import AuditLog
    log = AuditLog(tmp_path / "chain.jsonl")
    log.append({"phase": "QUERY"})
    log.append({"phase": "ACT"})
    assert log.verify_chain()["chain_valid"]
    p = tmp_path / "chain.jsonl"
    lines = p.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace('"phase": "QUERY"', '"phase": "TAMPERED"')
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert not AuditLog(p).verify_chain()["chain_valid"]
