> 证据等级：E0（自测工件，非认证、非送审材料）
> 公开链接或DOI：—
> 复现命令：`make verify`
> 对应判据条款：GB/T 48000.3—2026 5.3 / 8.2；《语义描述和互操作要求》8.6 a)

# CQ 题库与回归测试

## 机读题库

`competency_questions.json`：**20 条 CQ**，每条含 `id / question / capability_item / domain / graph_mode / query / expected / case_type / failure_category`。

| 维度 | 分布 |
|---|---|
| 用例类型 | 正例 16 / 反例 4（反例 `expected.mode = zero_rows`） |
| 判定模式 | `min_rows` / `min_value` / `zero_rows` / `contains_values` |
| 图模式 | `base` / `closure` / `both`（both 额外校验推理前后结论一致） |
| 失败分类 | F1 形式化编码、F2 语义冲突、F3 权限越权、F4 审计留痕、F5 推理一致性、F6 证据链、F7 架构扩展 |

执行器 `mvc/cq/engine.py` 用 rdflib SPARQL 跑题库，结果落 `evidence/cq_report.json`；当前 **20/20 PASS**。

## 反例与失败分类口径

- 正例期望成立/存在；反例期望为空，用于把失败归入 `failure_category`；
- 「未授权主体无授权」「无治理规则的动作」「不相交类冲突」「IRI 不合规范」四类为反例，分别对应 F3 / F4 / F2 / F1；
- 失败分类不是事后归类，而是用例设计时的字段，便于 CI 输出机器可读的失败画像。

## 回归测试

`test_*.py`（pytest 9.2.0）覆盖本体、CQ/推理、访问控制不变式、智能体、治理、符合性对照表。`make verify` 会同时跑 `python -m mvc verify` 与 `pytest -q`。

## CI

`.github/workflows/verify.yml`：`pip install -r repro/requirements.lock` → `make verify` → `python -m mvc benchmark` → `python -m mvc report` → 上传 `evidence/`、`benchmark/`、`conformance/` 为 artifact。真实 CI 运行报告链接待人工 N-09 回填。
