> 证据等级：E0（自测工件，非认证、非送审材料）
> 公开链接或DOI：—
> 复现命令：`make verify`
> 对应判据条款：GB/T 48000.3—2026 5.3 / 8.2；《语义描述和互操作要求》8.2 / 6.3 c)

# SHACL 约束库

`shacl.ttl` 含 **10 个 NodeShape**，由 `pyshacl 0.40.2` 以 `inference=none` 校验，结果落 `evidence/shacl_report.json` 与 `evidence/shacl_report.ttl`。

| Shape | 约束要点 | 对应公理 |
|---|---|---|
| `SemanticAssetShape` | `iriTemplate` 唯一、xsd:string、符合命名空间 pattern | A-03 / A-07 |
| `ConceptModelShape` | `definedIn` 指向 Namespace、`sourceId` 唯一 | A-05 |
| `NamespaceShape` | `namespaceIRI` 唯一 | A-02 |
| `IndustryExtensionShape` | 必须 `extends` 一个 Namespace（二级架构 R1） | A-02 |
| `CapabilityItemShape` | 至少 1 份 `evidencedBy` 符合性证据（不过关不发布） | A-06 |
| `ConformanceEvidenceShape` | `verificationStatus` 枚举、`mapsToCapability` 至少 1 | A-06 |
| `AgentActionShape` | governedBy / loggedIn / requiredPermission / auditRequired / consumes 五要素 | A-07 |
| `AlignmentRelationShape` | alignmentType 枚举、derivedFrom 至少 1 | A-05 / R3 |
| `InferenceResultShape` | derivedFrom 至少 1 | A-08 |
| `RevocationRecordShape` | issuedAt 必填 | R5 |

**实测**：conforms=true，违规 0（`evidence/shacl_report.json`）。写回后的图也通过复验（`evidence/agent_writeback_shacl.json`）。

> 注意：`SemanticAssetShape` 的 `sh:pattern` 绑定当前占位前缀，人工完成 N-02 注册持久 IRI 后须同步更新，否则校验口径与工件不一致。
