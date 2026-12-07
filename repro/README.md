> 证据等级：E1 待成立（需 Zenodo DOI + CI 报告，N-01/N-09）
> 公开链接或DOI：—（待回填）
> 复现命令：`make verify`（或 `python repro/run.py all`）
> 对应判据条款：一源两包交付规范3.3 可复现三件套

# 可复现三件套

## 1 固定环境

`requirements.lock` 锁定 rdflib 7.6.0 / pyshacl 0.40.2 / pytest 9.2.0（Python 3.13）。

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r repro/requirements.lock   # Windows
# 或 .venv/bin/python -m pip install -r repro/requirements.lock       # Linux/macOS
```

## 2 一键入口

| 命令 | 作用 |
|---|---|
| `make verify` | 形式化验证 + pytest 回归，输出 `evidence/` 全部机器可读 JSON |
| `make benchmark` | B3 跨实现比对，输出 `benchmark/benchmark_results.json` + `raw/` |
| `make report` | 重建两包索引、证据台账、验证报告与 `REPORT.md` |
| `make deliver` | 全链路 + 交付自检 |
| `python repro/run.py all` | 等价组合入口（含 pytest；Windows 无 make 时用它） |

> 无 `make` 的环境可用 `python repro/run.py all`（含 pytest），与 CI 的 `make verify` 等价。

## 3 机器可读报告

| 报告 | 文件 |
|---|---|
| SHACL 结果 | `evidence/shacl_report.json` |
| 推理一致性 / 冲突 | `evidence/consistency_report.json`、`inference_trace.jsonl` |
| CQ 通过率 | `evidence/cq_report.json` |
| Benchmark 比对 | `benchmark/benchmark_results.json` |
| 发布门禁 | `evidence/release_gate.json` |
| 证据台账（机读） | `evidence/evidence-manifest.json` |

## 4 引用与时间戳

- `CITATION.cff`（含 ORCID 占位，需人工 N-03 回填）；
- Zenodo 版本 DOI 与 GitHub release 集成待 N-01；IRI/PURL 可解析注册待 N-02；
- CI 报告链接待 N-09 回填本文件与 `evidence/EVIDENCE.md`。

> 在上述三项完成前，本工程证据级别为 **E0（自测）**，不得表述为「公开可复现参考实现（E1）」。
