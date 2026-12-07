# Breaking change 检测（语义化版本治理证据）

> 生成时间：2026-12-07T15:49:17+08:00　|　判定：`NO_BREAKING`

删除或收缩已发布的声明/公理/定义域/值域 = breaking；新增/放宽 = additive；SHACL 收紧 = warning

- v0.1.0 → v0.2.0：breaking 0、additive 0、warning 0
- 机器可读报告：`evidence/breaking_change_report.json`；接入 `release_gate` 作为硬检查项。

## Breaking 明细

- 无

## 复现

```bash
python -m mvc report
```
