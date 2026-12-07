"""治理与资产化：门禁、质量、版本、试点闭环、指标占位。"""
def test_release_gate_passes_after_report(report_result):
    gate = report_result["gate"]
    assert gate["decision"] == "PASS"
    assert gate["failed_checks"] == []
    assert gate["missing_evidence_files"] == []
    assert len(gate["human_review_pending"]) == 8


def test_four_dimension_quality(report_result):
    q = report_result["quality"]
    assert [d["dimension"] for d in q["dimensions"]] == [
        "业务合理性", "语义质量", "结构质量", "数据可达性"]
    assert q["overall_score"] >= 90
    for d in q["dimensions"]:
        assert d["sub_indicators"]
        assert d["score"] == sum(i["earned"] for i in d["sub_indicators"])


def test_pilot_has_real_failure_and_corrections(report_result):
    f = report_result["pilot"]["failure"]
    s = report_result["pilot"]["success"]
    assert f["verdict"] == "FAILED"
    assert f["failure_count"] == 2
    assert f["shacl"]["conforms"] is False
    assert f["shacl"]["violation_count"] >= 1
    assert f["cq_pass_rate"] < 1.0
    assert f["cq_failed_ids"]
    assert s["verdict"] == "PASSED"
    assert s["cq_pass_rate"] == 1.0
    assert s["shacl"]["conforms"] is True
    assert {c["id"] for c in s["corrections"]} == {"F-01", "F-02", "F-03"}


def test_version_diff_and_archive(report_result):
    d = report_result["pilot"]["diff"]
    assert d["added_count"] > 0 and d["removed_count"] > 0
    rb = report_result["rollback"]
    assert rb["privilege_resurrection"] is False
    assert rb["resurrection_attempts_blocked"] >= 1
    from mvc.onto import ROOT
    assert (ROOT / rb["archive_file"]).exists()


def test_business_metrics_are_not_faked(report_result):
    m = report_result["metrics"]
    assert m["measurement_status"] == "pending-field-measurement"
    assert all(x["value"] is None and x["status"] == "pending-field-measurement" for x in m["metrics"])
    assert {x["id"] for x in m["metrics"]} == {"M-ACC", "M-CONS", "M-REVIEW"}


def test_apply_field_measurement_changes_status(tmp_path):
    """回填入口可用；不改变工作区真实 evidence。"""
    from mvc.governance.metrics import apply_field_measurement, produce
    root = tmp_path
    (root / "evidence").mkdir()
    produce(root)
    out = apply_field_measurement({"M-ACC": 91.2, "M-CONS": 88.0, "M-REVIEW": 6.5},
                                  baselines={"M-ACC": 70.0}, root=root)
    assert out["measurement_status"] == "measured"
    assert out["metrics"][0]["value"] == 91.2
