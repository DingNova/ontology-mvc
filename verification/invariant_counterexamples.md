# 语义访问控制不变式反例集

> 证据等级：E0（自测，非认证、非送审材料）
> 公开链接或DOI：—
> 复现命令：`python -m mvc report`
> 对应判据条款：《语义描述和互操作要求》9.2 / 8.4 c) / 9.3；GB/T 48000.3—2026 8.2

三条不变式各配一条可复现反例与拒绝原因码；映射/继承/回退均不得改变显式授权集合

| 不变式 | 反例 | 期望 | 拒绝原因码 | 复现 |
|---|---|---|---|---|
| 对齐不扩权（概念映射/近似匹配） | 由 skos:closeMatch 推导出的行业资产 CM-TariffRule，请求 semantic:write | 拒绝且授权集合不变 | `DENY_INFERENCE_ESCALATION` | `python -m pytest -q tests/test_access_control.py::test_mapping_does_not_escalate_authorization` |
| 继承不继承授权 | 沿 rdfs:subClassOf / owl:equivalentClass 推导出核心类 SemanticRule 作为候选资产 | 拒绝且不得据继承路径获得授权 | `DENY_INFERENCE_ESCALATION` | `python -m pytest -q tests/test_access_control.py::test_inheritance_does_not_escalate_authorization` |
| 回退不恢复撤销 | 模型回退到 0.1.0，且旧版本快照携带已撤销的授权 | 阻断复活，撤销仍生效 | `DENY_REVOKED` | `python -m pytest -q tests/test_access_control.py::test_revocation_survives_model_rollback` |

全部反例通过：True；机器可读版 `evidence/invariant_counterexamples.json`。
