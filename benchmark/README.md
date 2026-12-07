# B3 Benchmark｜跨实现比对

> 证据等级：E0（自测，非认证、非送审材料）
> 公开链接或DOI：—
> 复现命令：`python -m mvc benchmark`（或 `make benchmark`）
> 对应判据条款：《语义描述和互操作要求》8.6；B2 评估体系分级判据

工程内两档推理器 × 两种运行时配置，非第三方框架；升级路径见 REPORT.md N-06

## 两档推理器（同一 20 条 CQ 集）

| 推理器 | 闭包三元组 | CQ 通过 | 准确率 | 耗时(ms) |
|---|---|---|---|---|
| RDFS-Transitive | 626 | 20/20 | 1.0 | 372.97 |
| MVC-Full | 634 | 20/20 | 1.0 | 361.28 |

一致性率：1.0（20/20 条结论一致）

## 失败分类

- 无失败用例

## 两种运行时

| 运行时 | 阶段 | 步数 | 查询行 | 写回三元组 | 耗时(ms) |
|---|---|---|---|---|---|
| QueryOnly | DISCOVER→QUERY | 2 | 20 | 0 | 11.13 |
| Full | QUERY→REASON→ACT | 6 | 20 | 11 | 252.84 |

原始输出：`benchmark/raw/`；机器可读结果：`benchmark/benchmark_results.json`。
