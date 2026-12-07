"""★ 基于语义的可信访问控制：两条硬规则的回归测试（本项目最高价值测试）。"""
from mvc.alignment.access_control import SemanticAccessControl
from mvc.alignment.aligner import AlignmentEngine
from mvc.namespaces import DATA, MVC

ANALYST = str(DATA["pr-analyst"])
GUEST = str(DATA["pr-guest"])
TARIFF_RULE = "https://example.org/onto/electric-power#CM-TariffRule"
CORE_ASSET = str(DATA["asset-core-shacl"])
SEMANTIC_RULE = str(MVC.SemanticRule)


def test_mapping_does_not_escalate_authorization(acl):
    """概念映射/对齐不得让主体获得未显式授权的资产。"""
    d = acl.authorize(ANALYST, TARIFF_RULE,
                      derivation_path=["skos:closeMatch", SEMANTIC_RULE, TARIFF_RULE],
                      required_permission="semantic:write")
    assert d.allowed is False
    assert d.reason_code == "DENY_INFERENCE_ESCALATION"
    assert d.derivation_path


def test_inheritance_does_not_escalate_authorization(acl):
    """rdfs:subClassOf / owl:equivalentClass 继承路径不构成授权。"""
    d = acl.authorize(ANALYST, SEMANTIC_RULE,
                      derivation_path=["rdfs:subClassOf", "owl:equivalentClass", SEMANTIC_RULE])
    assert d.allowed is False
    assert d.reason_code == "DENY_INFERENCE_ESCALATION"


def test_no_explicit_grant_is_denied_without_reasoning(acl):
    d = acl.authorize(GUEST, CORE_ASSET)
    assert d.allowed is False
    assert d.reason_code == "DENY_NO_EXPLICIT_GRANT"


def test_explicit_grant_still_allowed(acl):
    d = acl.authorize(ANALYST, CORE_ASSET, required_permission="semantic:read")
    assert d.allowed is True
    assert d.reason_code == "ALLOW_EXPLICIT_GRANT"


def test_permission_label_is_enforced(acl):
    d = acl.authorize(ANALYST, CORE_ASSET, required_permission="semantic:admin")
    assert d.allowed is False
    assert d.reason_code == "DENY_PERMISSION_LABEL_MISSING"


def test_close_match_alignment_records_declare_no_authorization_effect(store):
    engine = AlignmentEngine(store)
    for rec in engine.records():
        assert rec["authorization_effect"] == "none"
    r4 = engine.acl.assert_no_escalation(engine.records())
    assert r4["escalations_found"] == 0
    assert r4["authorization_effect"] == "none"


def test_all_architecture_rules_pass(store):
    checks = AlignmentEngine(store).rule_checks()
    assert len(checks) == 5
    assert all(c["passed"] for c in checks), [c for c in checks if not c["passed"]]
    r5 = next(c for c in checks if c["id"] == "R5")
    assert r5["simulation"]["resurrection_attempts_blocked"] >= 1
    assert r5["simulation"]["privilege_resurrection"] is False


def test_revocation_survives_model_rollback(acl):
    """★ 权限撤销后不因模型回退而恢复。"""
    acl.revoke(ANALYST, CORE_ASSET, version="0.2.0")
    denied = acl.authorize(ANALYST, CORE_ASSET, required_permission="semantic:read")
    assert denied.reason_code == "DENY_REVOKED"

    rb = acl.rollback_model("0.1.0", restore_grants={ANALYST: {CORE_ASSET}})
    assert rb["privilege_resurrection"] is False
    assert rb["resurrection_attempts_blocked"] == 1
    assert rb["revocations_still_effective"] == 1
    assert acl.is_explicitly_authorized(ANALYST, CORE_ASSET) is False
    assert acl.authorize(ANALYST, CORE_ASSET).reason_code == "DENY_REVOKED"


def test_revocation_record_is_irreversible_and_append_only(store):
    local = SemanticAccessControl.from_graph(store.graph)
    rec = local.revoke(ANALYST, CORE_ASSET)
    assert rec["irreversible"] is True
    assert rec["version_at_revocation"] == local.model_version
    assert rec in local.revocations
    assert len(local.revocations) == 1


def test_defective_graph_really_escalates():
    """v0.1.0 缺陷快照必须真的能检出扩权 —— 保证试点失败轮不是摆设。"""
    from mvc.governance.pilot import BAD_PRINCIPAL, DEFECTIVE_ASSET, build_defective_graph
    from mvc.onto import OntologyStore
    g = build_defective_graph(OntologyStore())
    acl = SemanticAccessControl.from_graph(g)
    assert acl.is_explicitly_authorized(BAD_PRINCIPAL, DEFECTIVE_ASSET)
    d = acl.authorize(BAD_PRINCIPAL, DEFECTIVE_ASSET,
                      derivation_path=["skos:closeMatch", SEMANTIC_RULE, DEFECTIVE_ASSET])
    assert d.allowed is True  # 缺陷：映射被误实现为授权
