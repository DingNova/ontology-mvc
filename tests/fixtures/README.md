# 测试夹具与反例数据

| 类型 | 位置 |
|---|---|
| CQ 机读题库（20 条，含正例/反例/失败分类） | `tests/competency_questions.json` |
| 预期结果与判定模式 | 题库中每条 `expected` 字段 |
| 失败分类定义 | 题库顶层 `failure_categories` |
| 缺陷版反例快照（v0.1.0） | `evidence/versions/v0.1.0.ttl` |
| 访问控制不变式反例 | `evidence/invariant_counterexamples.json`、`verification/invariant_counterexamples.md` |
| 实例数据（ABox） | `ontology/instances.ttl` |
| pytest 回归用例 | `tests/test_*.py` |

> 反例数据不放在本目录，是为了遵守「一源」原则：同一份原始数据同时供 A/B 两包与 CI 使用，避免出现两套事实、两个数字。
