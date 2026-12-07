# MVC · 一源两包（One Source, Two Packages）

按一源两包交付规范组织：唯一工件源 → Package-A（CESI 标准岗）/ Package-B（CAICT 科研岗）。

## 快速开始

```bash
make verify      # 形式化验证：SHACL / CQ / 推理 / 冲突 / 双导出
make benchmark   # 跨实现比对
make report      # 重建两包索引、证据台账、完成情况报告
```

## 目录（规划 3.1）

| 路径 | 内容 |
|---|---|
| `ontology/` | OWL2/Turtle + JSON-LD + 命名空间文档（唯一工件源 TBox/ABox） |
| `shapes/` | SHACL 约束库 |
| `tests/` | CQ 题库（正例/反例/失败分类）+ pytest 回归 |
| `conformance/` | 符合性对照表（机读 JSON + 人读 MD） |
| `verification/` | 验证试点报告（含失败—修正轨迹）+ 不变式反例集 |
| `benchmark/` | 跨实现比对结果 + 复现脚本 + 原始输出 |
| `drafts/` | A1 标准样章 / A2 编制说明 / A3 意见处理表 / A4 查重比对 |
| `reports/` | B1 研究报告 / B2 评估体系 / B4 案例卡 |
| `repro/` | 依赖锁、一键运行入口、CITATION.cff |
| `evidence/` | EVIDENCE.md + evidence-manifest.json（证据台账） |
| `packages/` | 两包交付索引 |
| `mvc/` | 构建引擎（读取上述唯一工件源） |

## 入口

1. `REPORT.md` —— 完成情况与人工配合清单；
2. `packages/Package-A-CESI标准岗.md` / `packages/Package-B-CAICT科研岗.md`；
3. `evidence/EVIDENCE.md` —— 证据分级台账（E0 为主，禁止越级声称）。

> 两包共用同一 L0 DOI（待回填）与同一份原始数据，不得出现两套事实、两个数字。
