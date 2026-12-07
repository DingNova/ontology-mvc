> 证据等级：E0（内部执行留痕，非可信时间戳/签名体系）
> 公开链接或DOI：—
> 复现命令：`python -m mvc report`
> 对应判据条款：一源两包交付规范3.4；《语义描述和互操作要求》9.4 c)

# 执行留痕字段 profile 与边界声明

## 现状

`evidence/agent_audit_log.jsonl` 与 `evidence/agent_trace.jsonl` 是本工程**内部 append-only 执行日志**：

- 每条记录带 `ts / session_id / step / phase / prev_hash / hash`，用于**顺序完整性自检**（`AuditLog.verify_chain()`）；
- 作用：证明智能体「查询—推理—动作」三段的执行顺序与写回留痕，支撑 9.4 c)「语义资产的访问应记录日志，支撑审计与溯源」的自测举证。

## 明确不作为以下用途

1. **不是可信时间戳**：无第三方时间戳机构（TSA）签发；
2. **不是签名/防篡改体系**：本地哈希链可被重算，不能对外部评审者证明「日志未被替换」；
3. **不作为 E1 及以上证据**：时间证据以 Zenodo release DOI、GitHub CI 报告、平台回执为准；
4. **不自建哈希链/签名体系对外声称**：规划 3.4 明确「若涉及推理证据格式，复用现有 Evidence/COSE/SCITT 类机制，只定义字段 profile」。

## 字段 profile（供后续对接现有机制）

| 字段 | 含义 | 建议对接方向 |
|---|---|---|
| `ts` | 本地事件时间（CST，ISO 8601） | 第三方可信时间戳 |
| `session_id` / `step` / `phase` | 会话与阶段标识 | Evidence 信封的 subject / activity |
| `action_iri` / `permission_decision` | 一等公民动作与拒绝理由码 | 语义化审计字段 |
| `audit_hash` / `prev_hash` | 顺序完整性自检（内部） | COSE/SCITT 签封或透明日志 |
| `trace_ref` | 关联推理链路记录 | 可追溯引用 |

> 结论：本工程只定义字段 profile，不把内部哈希链升级为对外可信证据；升级路径见 `REPORT.md` 的 N-01、N-08、N-09。
