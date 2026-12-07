"""量化业务指标：口径定义 + 采集模板 + 回填入口。

工程侧只固定口径与计算器，真实数值必须由试点单位业务方实测后回填
（apply_field_measurement）。未回填时状态恒为 pending-field-measurement，
不会伪造提升数字。
"""
from __future__ import annotations

from pathlib import Path

from ..onto import ROOT
from ..util import now_iso, read_json, write_json

METRIC_DEFS = [
    {
        "id": "M-ACC", "name": "取数/选表准确率", "unit": "%",
        "definition": "在给定自然语言取数需求下，智能体依据本体命中的表/字段与人工标注的标准答案一致的比例",
        "formula": "正确命中次数 / 总需求条数 × 100",
        "sample_requirement": "≥50 条真实取数需求，覆盖同词异义与异词同义各 ≥5 条",
        "baseline": "接入本体前的人工选表准确率",
        "value": None, "baseline_value": None, "status": "pending-field-measurement",
    },
    {
        "id": "M-CONS", "name": "口径一致性", "unit": "%",
        "definition": "跨源同一业务口径在本体对齐后取数结果一致的需求占比",
        "formula": "跨源结果一致的需求数 / 跨源需求总数 × 100",
        "sample_requirement": "≥30 条跨源需求，至少覆盖 SRC-A / SRC-B / SRC-C 两两组合",
        "baseline": "对齐前跨源人工核对一致率",
        "value": None, "baseline_value": None, "status": "pending-field-measurement",
    },
    {
        "id": "M-REVIEW", "name": "人工复核时长", "unit": "min/次",
        "definition": "单次取数结果由业务方人工复核确认所需的平均时长",
        "formula": "复核总时长 / 复核次数",
        "sample_requirement": "≥20 次复核，记录复核人、起止时间与是否打回",
        "baseline": "接入本体前的平均人工复核时长",
        "value": None, "baseline_value": None, "status": "pending-field-measurement",
    },
]


def produce(root: Path | None = None) -> dict:
    root = Path(root) if root else ROOT
    path = root / "evidence" / "metrics.json"
    existing = read_json(path) if path.exists() else None
    metrics = existing["metrics"] if existing else METRIC_DEFS
    result = {
        "generated_at": now_iso(),
        "measurement_status": ("measured" if all(m["value"] is not None for m in metrics)
                               else "pending-field-measurement"),
        "why_human_required": "三项指标均需在真实业务环境采样；工程侧不得用模拟数据冒充实测结果",
        "metrics": metrics,
        "how_to_cooperate": [
            "由试点单位业务方提供需求样本与标准答案（含同词异义/异词同义专项样本）",
            "按 formula 与 sample_requirement 记录原始数据与计算过程，保留复核签字",
            "调用 python -c \"from mvc.governance.metrics import apply_field_measurement; "
            "apply_field_measurement({'M-ACC': ..., 'M-CONS': ..., 'M-REVIEW': ...})\" 回填",
            "重跑 python -m mvc report，质量评估与成果集自动引用实测值",
        ],
    }
    write_json(path, result)
    return result


def apply_field_measurement(values: dict, baselines: dict | None = None,
                            root: Path | None = None) -> dict:
    """人工实测数值回填入口（需由试点单位业务方提供 values）。"""
    root = Path(root) if root else ROOT
    path = root / "evidence" / "metrics.json"
    current = read_json(path) if path.exists() else produce(root)
    baselines = baselines or {}
    for m in current["metrics"]:
        if m["id"] in values:
            m["value"] = values[m["id"]]
            m["status"] = "measured"
        if m["id"] in baselines:
            m["baseline_value"] = baselines[m["id"]]
    current["measurement_status"] = ("measured" if all(m["value"] is not None for m in current["metrics"])
                                     else "pending-field-measurement")
    current["generated_at"] = now_iso()
    write_json(path, current)
    return current
