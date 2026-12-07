> 证据等级：E0（自测工件，非认证、非送审材料）
> 公开链接或DOI：—（IRI 可解析注册待人工 N-02）
> 复现命令：`make verify`
> 对应判据条款：GB/T 48000.3—2026 5.4.2 / 5.4.3 / 9.2；《语义描述和互操作要求》5.2 / 6.1 f)

# 命名空间与 IRI 规范（唯一工件源）

## 结构原则

核心本体不动、行业用独立命名空间扩展（GB/T 48000.3—2026 9.2；《语义描述和互操作要求》5.2 的通用级+行业级二级架构）。

| 前缀 | 命名空间 IRI | 层级 | 文件 |
|---|---|---|---|
| `mvc` | `https://example.org/onto/mvc-core#` | 通用级核心 | `core.ttl` |
| `std` | `https://example.org/onto/std-digital#` | 行业级（标准数字化） | `industry_std.ttl` |
| `ep` | `https://example.org/onto/electric-power#` | 行业级（电力/能源） | `industry_ep.ttl` |
| `d` | `https://example.org/data/mvc#` | ABox 实例 | `instances.ttl` |

**当前状态（如实标注）**：`https://example.org/` 为演示占位前缀，**尚不可解析**，不满足 5.4.3「全球唯一 IRI」与 6.1 f)「可解析至对应语义对象及其版本」的完整口径。正式分发前须由人工完成 N-02（注册 w3id.org 或单位域名前缀、批量替换、同步 SHACL `sh:pattern`、复跑 `make verify`）。

## 唯一工件源

- TBox：`core.ttl`（33 个 OWL 类、14 对象属性、12 数据属性、公理 A-01~A-08）
- ABox：`instances.ttl`（能力项、证据、CQ 实例、动作注册表、授权）
- 双导出：`evidence/core.jsonld`（JSON-LD，带 @context）、`evidence/core_snapshot.ttl`
- 约束库：`shapes/shacl.ttl`（10 个 NodeShape）
- 机读题库：`tests/competency_questions.json`（20 条 CQ）

## IRI 规则

1. 实体类型、属性与实例均使用全局唯一 IRI，`IRI = 命名空间 + 本地标识符`（5.4.3）；
2. `mvc:iriTemplate` 由 SHACL `SemanticAssetShape` 强制：唯一（`minCount 1 / maxCount 1`）、`xsd:string`、符合命名空间 `sh:pattern`；
3. 行业扩展类必须 `rdfs:subClassOf` 一个通用级核心类（`alignment` 规则 R1），且扩展文件不得声明核心命名空间的类/属性（R2）；
4. 权限标签与显式授权以 `mvc:grantedPermission` / `mvc:authorizedFor` 声明，不由命名空间推导。

## 复现

```bash
make verify      # 校验 SHACL / CQ / 推理一致性 / 冲突，生成双导出
```
