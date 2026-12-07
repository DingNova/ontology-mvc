"""标准符合性对照表：状态由证据回填、条款号/原文摘要已按正式文本核验。"""
from mvc.onto import ROOT


def test_matrix_is_evidence_driven(report_result):
    m = report_result["matrix"]
    assert m["total_rows"] == 36
    assert m["counts"]["satisfied"] == 36
    assert m["counts"]["partial"] == 0
    assert m["satisfied_rate"] == 1.0


def test_clause_fields_are_verified(report_result):
    rows = report_result["matrix"]["rows"]
    assert sum(1 for r in rows if r.get("clause_verified")) == 36
    for row in rows:
        assert row["clause_no"] not in ("", "PENDING_HUMAN_VERIFICATION")
        assert row["clause_text"] not in ("", "PENDING_HUMAN_VERIFICATION")
        assert len(row["clause_text"]) > 40
        assert row["evidence_files"] and row["test_ids"]


def test_clause_verification_ledger(report_result):
    v = report_result["matrix"]["clause_verification"]
    assert v["status"] == "verified"
    assert v["verified_rows"] == 36
    assert len(v["source_documents"]) == 3
    assert len(v["deviations"]) >= 3
    assert any("SAC/SWG29" in x for x in v["deviations"])


def test_c_section_uses_official_domains(report_result):
    m = report_result["matrix"]
    assert m["engineering_domains"] == ["需求分析", "本体设计", "本体实现", "验证测试", "发布运维"]
    c = [r for r in m["rows"] if r["section"] == "C"]
    assert len(c) == 20
    assert all(r.get("official_domain") and r.get("official_item") for r in c)
    assert all(r["official_domain"] in m["engineering_domains"] for r in c)
    assert all(r["capability_label"] == r["official_item"] for r in c)


def test_h02_item_numbers_and_secondary_groups(report_result):
    m = report_result["matrix"]
    c = [r for r in m["rows"] if r["section"] == "C"]
    nos = [r["official_item_no"] for r in c]
    assert nos == [f"xlsx!B{i}" for i in range(2, 22)]
    assert len(set(nos)) == 20
    assert m["item_number_policy"]["official_number_column"] == "未提供"
    assert len(m["engineering_domains_legacy"]) == 5
    assert len({r["internal_group"] for r in c}) == 5
    assert all(r["internal_group"] in m["engineering_domains_legacy"] for r in c)
    assert all(r["auto_status"] == "satisfied" for r in c)
    assert m["clause_verification"]["h02_confirmed"]["status"] == "confirmed"


def test_human_rows_cover_external_actions(report_result):
    h = report_result["matrix"]["human_rows"]
    assert len(h) == 8
    assert {x["row_id"] for x in h} == {f"H-{i:02d}" for i in range(1, 9)}
    for x in h:
        assert x["why"] and x["owner"] and x["acceptance"]


def test_three_frameworks_are_present(report_result):
    f = report_result["matrix"]["frameworks"]
    assert "GB/T 48000.3" in f["A"]
    assert "语义描述和互操作" in f["B"]
    assert "建模能力要求" in f["C"]
    assert len(report_result["matrix"]["engineering_domains"]) == 5


def test_generated_docs_exist():
    """按一源两包交付规范3.1 重构后的交付结构。"""
    expected = [
        "ontology/core.ttl", "ontology/NAMESPACES.md", "shapes/shacl.ttl", "shapes/README.md",
        "tests/competency_questions.json", "conformance/matrix_spec.json",
        "conformance/标准符合性对照表.md", "conformance/C段官方域名项号对位表.md",
        "verification/VERIFICATION.md", "verification/invariant_counterexamples.md",
        "benchmark/benchmark_results.json", "benchmark/reproduce.py",
        "drafts/A1_标准草案样章.md", "drafts/A2_编制说明.md",
        "drafts/A3_征求意见汇总处理表.md", "drafts/A4_标准查重与体系缺口表.md",
        "reports/B1_研究报告.md", "reports/B2_评估体系设计稿.md", "reports/B4_案例卡.md",
        "repro/requirements.lock", "repro/README.md", "evidence/EVIDENCE.md",
        "evidence/evidence-manifest.json", "evidence/audit_profile.md",
        "packages/Package-A-CESI标准岗.md", "packages/Package-B-CAICT科研岗.md",
        "REPORT.md", "Makefile", "CITATION.cff", ".github/workflows/verify.yml",
    ]
    for name in expected:
        p = ROOT / name
        assert p.exists() and p.stat().st_size > 30, name


def test_human_cooperation_checklist_in_report():
    text = (ROOT / "REPORT.md").read_text(encoding="utf-8")
    for key in ["需人工配合", "怎么配合", "验收判据", "完成情况", "已知限制", "三条必须守住的边界"]:
        assert key in text
    assert text.count("### N-") >= 10


def test_03_matrix_has_no_pending_placeholders():
    text = (ROOT / "conformance" / "标准符合性对照表.md").read_text(encoding="utf-8")
    assert "PENDING_HUMAN_VERIFICATION" not in text
    assert "| 条款号 | 条款原文摘要 |" in text
    assert "完整条款原文摘要清单" in text
    assert text.count("- **A-") + text.count("- **B-") + text.count("- **C-") >= 36


def test_pairing_table_is_complete():
    text = (ROOT / "conformance" / "C段官方域名项号对位表.md").read_text(encoding="utf-8")
    assert "C 段官方域名/项号对位表" in text
    for i in range(2, 22):
        assert f"xlsx!B{i}" in text, i
    assert text.count("| C-") >= 20
    assert "次级分组（仅内部）" in text
    # 对外材料中不得把工程内部分组当官方域名：C 段表格只用官方域名
    matrix = (ROOT / "conformance" / "标准符合性对照表.md").read_text(encoding="utf-8")
    c_part = matrix.split("### C 段")[1].split("## 3.")[0]
    assert "模型构建域" not in c_part and "形式化编码域" not in c_part


def test_drafts_and_reports_have_four_line_metadata():
    files = list((ROOT / "drafts").glob("*.md")) + list((ROOT / "reports").glob("*.md"))
    assert len(files) == 7
    for p in files:
        head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:4])
        for key in ["证据等级", "公开链接或DOI", "复现命令", "对应判据条款"]:
            assert key in head, (p.name, key)


def test_two_packages_share_one_source():
    a = (ROOT / "packages" / "Package-A-CESI标准岗.md").read_text(encoding="utf-8")
    b = (ROOT / "packages" / "Package-B-CAICT科研岗.md").read_text(encoding="utf-8")
    assert "A1" in a and "A4" in a and "GB/T 1.1" in a
    assert "B1" in b and "B4" in b and "评估体系" in b
    assert "同一份原始数据" in b and "两套事实" in b
    assert "E0" in a and "E0" in b


def test_evidence_manifest_levels():
    import json
    m = json.loads((ROOT / "evidence" / "evidence-manifest.json").read_text(encoding="utf-8"))
    assert m["l0_doi"] is None
    assert all(e["claim_level"] == "E0" for e in m["entries"])
    assert len(m["entries"]) >= 20
    assert len(m["level_scale"]) == 6
    assert len(m["boundaries"]) >= 3
