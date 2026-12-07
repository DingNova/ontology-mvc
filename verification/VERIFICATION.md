# 验证试点报告（研制—验证—反馈—优化闭环）

> 证据等级：E0（自测，非认证、非送审材料）
> 公开链接或DOI：—
> 复现命令：`python -m mvc pilot`
> 对应判据条款：《语义描述和互操作要求》6.3 c)/8.6 a)；GB/T 48000.3—2026 8.2

## 1. 闭环时间线

```text
研制  v0.1.0 工件（含两处真实缺陷）
  ↓ 验证  SHACL + CQ + ACL 自检 → failure_v0.1.json
  ↓ 反馈  缺陷定位 + 修正项 F-01~F-03
  ↓ 优化  v0.2.0（补约束 / 拆授权层 / 加回退阻断）
  ↓ 复验  SHACL + CQ + 门禁 → success_v0.2.json
  ↓ 治理  版本 diff + 回滚归档 + 权限不复活演练
```

## 2. 失败—修正轨迹（本报告的判据核心）

- 失败轮 v0.1.0：`FAILED`，SHACL conforms=False，违规 1 条，CQ 通过率 0.85，失败 ID ['CQ-09', 'CQ-16', 'CQ-17']；检出「映射即授权」越权三元组
- 复验轮 v0.2.0：`PASSED`，CQ 20/20，SHACL conforms=True

| 编号 | 失败 | 修正 | 代码位置 |
|---|---|---|---|
| F-01 | 动作缺少 mvc:governedBy，动作不再受语义规则治理 | 补回 governedBy 三元组，并在 SHACL AgentActionShape 中设为 minCount 1 强制约束 | `shapes/shacl.ttl#AgentActionShape` |
| F-02 | 把 skos:closeMatch 对齐关系误实现为 mvc:authorizedFor 授权（映射即扩权） | 删除错误授权三元组；授权改由独立 ACL 层 + mvc:grantedPermission 标签判定，推理/近似/继承路径一律返回 DENY_INFERENCE_ESCALATION | `mvc/alignment/access_control.py` |
| F-03 | 模型回退可能连带恢复已撤销授权 | 实现 rollback_model：撤销记录优先于模型版本，逐条阻断复活并留事件日志 | `mvc/alignment/access_control.py#rollback_model` |

## 3. 三条不变式反例集

> 规划 2.1(5)：对齐不扩权、继承不继承授权、回退不恢复撤销，各配可复现反例与拒绝原因码。

| 不变式 | 反例 | 拒绝原因码 | 复现 |
|---|---|---|---|
| 对齐不扩权（概念映射/近似匹配） | 由 skos:closeMatch 推导出的行业资产 CM-TariffRule，请求 semantic:write | `DENY_INFERENCE_ESCALATION` | `python -m pytest -q tests/test_access_control.py::test_mapping_does_not_escalate_authorization` |
| 继承不继承授权 | 沿 rdfs:subClassOf / owl:equivalentClass 推导出核心类 SemanticRule 作为候选资产 | `DENY_INFERENCE_ESCALATION` | `python -m pytest -q tests/test_access_control.py::test_inheritance_does_not_escalate_authorization` |
| 回退不恢复撤销 | 模型回退到 0.1.0，且旧版本快照携带已撤销的授权 | `DENY_REVOKED` | `python -m pytest -q tests/test_access_control.py::test_revocation_survives_model_rollback` |

## 4. 版本比对与回滚归档

- `evidence/version_diff.json`：新增 15 条、删除 15 条三元组
- 回滚演练：回退到 0.1.0，归档 `evidence/archive/pre_rollback_to_0.1.0.ttl`；复活企图阻断 1 次，实际权限复活=False
- Breaking change 检测：`NO_BREAKING`（详见 evidence/breaking_change_report.json）

## 5. 结论与人工确认位

工程侧闭环已完成：失败可复现、修正可定位、复验可判定、版本可回滚且权限不复活。

**需人工**：承担单位/场景边界/双方签字（N-08 试点事件）；在凭证到位前不得写「已参与官方验证试点」。

## 6. 复现

```bash
python -m mvc pilot
python -m mvc report
```
