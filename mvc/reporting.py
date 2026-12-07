"""新交付生成器：一源两包（Package-A / Package-B）+ 证据台账 + 完成情况报告。

按一源两包交付规范：从「渠道覆盖型成果集」改为「岗位判据型成果集」。
唯一工件源在顶层 /ontology /shapes /tests /conformance；本模块只生成
面试摆放用的两包索引、证据台账、验证报告与完成情况报告。
"""
from __future__ import annotations

from pathlib import Path

from .onto import ROOT
from .util import now_iso, read_json, write_json, write_text

META_HEADER = (
    "> 证据等级：{level}\n"
    "> 公开链接或DOI：{link}\n"
    "> 复现命令：`{cmd}`\n"
    "> 对应判据条款：{criteria}\n"
)

HUMAN_ITEMS = [
    {
        "id": "N-01", "priority": "P0", "item": "Zenodo 版本 DOI 与 GitHub release 集成",
        "why": "E1 级证据需要第三方版本 DOI 与 release 记录，本地生成不了；两包共用同一 L0 DOI",
        "who": "本人（Zenodo / GitHub 账号）+ 单位科研管理岗",
        "level": "E1", "position": "两包共用",
        "how": [
            "在 Zenodo 建 deposit 并与 GitHub 仓库集成，创建首个 release 自动生成版本 DOI",
            "把 DOI 回填 `CITATION.cff`、`repro/README.md` 与 `evidence/evidence-manifest.json` 的 url_or_doi",
            "把 manifest 中对应条目的 claim_level 从 E0 升级为 E1，并保留 release 截图/回执",
            "两包索引与 REPORT.md 引用同一 DOI，禁止出现两个数字或两套事实",
        ],
        "output": "版本 DOI + release 记录 + 台账升级", "acceptance": "DOI 可解析、两包引用一致、manifest 级别与实际相符",
    },
    {
        "id": "N-02", "priority": "P0", "item": "IRI/PURL 可解析注册",
        "why": "当前 https://example.org/ 为演示占位，不符合「全局唯一标识/命名空间可解析」口径",
        "who": "单位域名管理员 / w3id.org 注册人",
        "level": "E1", "position": "两包共用",
        "how": [
            "注册持久前缀并把 `ontology/NAMESPACES.md` 的 IRI 前缀替换为可解析 PURL",
            "批量替换 ontology/*.ttl、shapes/shacl.ttl、tests/competency_questions.json、conformance/matrix_spec.json 的占位前缀",
            "同步更新 SHACL `SemanticAssetShape` 的 sh:pattern，重跑 `make verify` 全绿",
            "在台账登记 PURL 解析验证记录",
        ],
        "output": "可解析命名空间", "acceptance": "IRI 可访问、SHACL pattern 同步、verify 全绿",
    },
    {
        "id": "N-03", "priority": "P0", "item": "CITATION.cff 作者与 ORCID 回填",
        "why": "涉及真实身份信息，工程侧只能用占位符",
        "who": "本人",
        "level": "E1", "position": "两包共用",
        "how": ["填入真实姓名、ORCID、单位与 DOI", "核对 CITATION.cff 语法（cffconvert 或 Zenodo 解析）"],
        "output": "可引用的 CITATION.cff", "acceptance": "ORCID 可解析、与 Zenodo deposit 作者一致",
    },
    {
        "id": "N-04", "priority": "P0", "item": "A4 标准查重真实检索记录",
        "why": "全国标准信息公共服务平台检索记录与检索式需人工登录检索并留证，工程侧不得编造检索结果",
        "who": "本人 + 标准化归口岗",
        "level": "E0", "position": "Package-A",
        "how": [
            "按 `drafts/A4_标准查重与体系缺口表.md` 列出的检索式在平台逐条检索",
            "保存检索结果截图/导出与检索日期，回填「检索记录」栏",
            "核对与 GB/T 48000.3、GB/T 46686.1 及在研本体模型的边界说明",
        ],
        "output": "带检索日期与截图的查重记录", "acceptance": "每条检索式可复现、命中结果可追溯到平台页面",
    },
    {
        "id": "N-05", "priority": "P0", "item": "A1/A2/A3 模拟件对外使用前的体例与合规校核",
        "why": "模拟件不是送审材料；条款体例、应/宜/可用法、编制说明法定要素须由标准化岗确认",
        "who": "单位标准化归口岗 / 标准起草人",
        "level": "E0", "position": "Package-A",
        "how": [
            "按 GB/T 1.1—2020 校核 A1 的范围/规范性引用/术语和定义/技术要求/附录体例",
            "校核 A2 的编制背景与必要性、主要技术内容及确定依据、试验验证分析与综述报告、国内外比对四要素",
            "校核 A3 每条「未采纳」是否给出实质理由（不得写「待审查确定」）",
            "确认三件在所有对外材料中标注「模拟/自测，非送审、非认证」",
        ],
        "output": "体例校核意见 + 修订版模拟件", "acceptance": "无体例硬伤、无越级表述、理由栏全部实质化",
    },
    {
        "id": "N-06", "priority": "P1", "item": "B3 升级为第三方推理器 / Agent 框架比对",
        "why": "当前 B3 为本地两档推理器与两种运行时配置，非第三方框架；不得写成「跨框架评测」",
        "who": "本人（技术选型）+ 试点/实验室环境",
        "level": "E0", "position": "Package-B",
        "how": [
            "选定两个外部推理器（如 OWL RL 推理机、RDFox/HermiT 类）与两个 Agent 框架",
            "按 `benchmark/reproduce.py` 的接口接入，保留原始输出与耗时",
            "回填 `benchmark/benchmark_results.json` 并在报告中如实标注实现名称与版本",
        ],
        "output": "跨实现比对原始输出与结果表", "acceptance": "实现可指名、结果可一键复现、不夸大为本工程自研能力",
    },
    {
        "id": "N-07", "priority": "P1", "item": "B1 研究报告图表排版与政策建议口径",
        "why": "10–20 页成型稿、3–5 张图表排版与政策/产业建议口径需人工确认，工程侧只给数据与结构",
        "who": "本人 + 报告归口/导师级审阅人",
        "level": "E0", "position": "Package-B",
        "how": ["把 B1 的图表数据渲染成正式图件", "确认政策/产业建议不涉及未发生的评测/获证表述", "排版为 10–20 页并保留数据附录"],
        "output": "成型研究报告", "acceptance": "每个结论可追溯到 evidence 数据、建议口径无越级声称",
    },
    {
        "id": "N-08", "priority": "P1", "item": "标准事件触发的外部留痕（意见/案例/PR）",
        "why": "征求意见、案例征集、社区 PR 需实名/单位署名与官方通道，且应「以标准事件为触发」",
        "who": "本人 + 单位标准化归口 + 工作组对接人",
        "level": "E2/E3/E4", "position": "两包",
        "how": [
            "在征求意见发布时，按 `drafts/A3` 与 `08 模板`思路提交 2–3 条条款级意见并附测试数据，保存平台回执",
            "贯标/试点/评估征集时投 B4 案例卡或最小切片，保存提交记录",
            "社区开放 PR 时提「指标语义↔OWL 映射」或「动作治理」小 PR，保存合并记录",
            "仅在确实发生后，把对应条目按 E2/E3/E4 写入台账；无事件期只做仓库内迭代，不制造虚假留痕",
        ],
        "output": "回执/提交记录/PR 合并记录", "acceptance": "有可核验凭证才升级声称级别，否则维持 E0/E1",
    },
    {
        "id": "N-09", "priority": "P1", "item": "CI 在真实仓库运行并留存报告",
        "why": "本地已有 workflow 文件与 Makefile，但 GitHub Actions 运行结果需真实仓库触发",
        "who": "本人（GitHub 仓库管理员）",
        "level": "E1", "position": "两包共用",
        "how": ["把仓库推到 GitHub 并启用 Actions", "保存首次 CI 运行报告链接回填台账", "把徽章/链接写入 `repro/README.md` 与两包索引"],
        "output": "CI 运行报告链接", "acceptance": "workflow 全绿、链接可访问、与本地 verify 输出一致",
    },
    {
        "id": "N-10", "priority": "P2", "item": "量化业务指标实测回填",
        "why": "取数准确率、口径一致性、人工复核时长需在真实业务环境采样",
        "who": "试点单位业务方 + 数据岗",
        "level": "E0", "position": "Package-B",
        "how": ["按 `evidence/metrics.json` 采样口径准备样本与标准答案", "调用 apply_field_measurement 回填", "重跑 report 同步 B1/B4 引用"],
        "output": "带样本量与基线的实测指标", "acceptance": "三项 status=measured 且可追溯到原始采样记录",
    },
]

BOUNDARIES = [
    "模拟件必须标注「模拟/自测」：A2、A3 为按法定要素自写的练习件，不是送审材料，不能写成「已提交/已采纳」。",
    "不碰证书与参编表述：CAICT 相关能力要求属牵头编制+专项测试/贯标，未见国标或行标编号；"
    "「本体智能体能力要求」证书依据为企业标准 Q/KXYCS122-2026。",
    "不宣称存在国家统一本体库/官方顶层本体：官方口径为「通用级+行业级二级架构、RDF/OWL2 表达、"
    "语义映射对齐、基于语义的可信访问控制」，顶层本体仅是参与国际研制。",
    "不把自测说成认证、I-D 说成标准、意见说成采纳；E0/E1 是当前主力，必须诚实标注。",
]


def _load(root: Path) -> dict:
    ev = root / "evidence"

    def g(name):
        p = ev / name
        return read_json(p) if p.exists() and p.stat().st_size else {}

    d = {
        "stats": g("ontology_stats.json"), "cq": g("cq_report.json"),
        "shacl": g("shacl_report.json"), "cons": g("consistency_report.json"),
        "infer": g("inference_summary.json"), "align": g("alignment_evidence.json"),
        "acl": g("access_control_report.json"), "agent": g("agent_session.json"),
        "actions": g("agent_actions.json"), "wb": g("agent_writeback_shacl.json"),
        "matrix": g("conformance_matrix.json"), "gate": g("release_gate.json"),
        "gov": g("governance_report.json"), "metrics": g("metrics.json"),
        "pilot_f": g("pilot/failure_v0.1.json"), "pilot_s": g("pilot/success_v0.2.json"),
        "diff": g("version_diff.json"), "rollback": g("rollback_drill.json"),
        "breaking": g("breaking_change_report.json"),
        "invariants": g("invariant_counterexamples.json"),
    }
    bp = root / "benchmark" / "benchmark_results.json"
    d["benchmark"] = read_json(bp) if bp.exists() and bp.stat().st_size else {}
    return d


def evidence_manifest(d: dict, root: Path) -> dict:
    ev = root / "evidence"
    files = sorted(p for p in ev.rglob("*") if p.is_file()
                   and p.name not in ("EVIDENCE.md", "evidence-manifest.json"))
    entries = []
    for p in files:
        rel = p.relative_to(root).as_posix()
        entries.append({
            "id": rel,
            "date": now_iso()[:10],
            "type": p.suffix.lstrip("."),
            "url_or_doi": None,
            "role": "自测工件",
            "claim_level": "E0",
            "target_position": "两包共用",
            "criteria": "对应判据见 conformance/标准符合性对照表.md",
            "size_bytes": p.stat().st_size,
        })
    return {
        "generated_at": now_iso(),
        "claim_level_policy": "E0 自测映射为主；E1 需 Zenodo 版本 DOI 回填后方可升级；E2–E4 有多少写多少",
        "l0_doi": None,
        "l0_doi_status": "PENDING_ZENODO_RELEASE (N-01)",
        "level_scale": {
            "E5": "正式署名（起草人/参编单位名单）", "E4": "第三方采纳（须有处理表/汇总记录）",
            "E3": "组织级参与（WG 清单、CG 贡献、PR 合并）",
            "E2": "个人公开规范（I-D、Contributors Collection，非标准未评审）",
            "E1": "可复现工件（Zenodo 版本 DOI + release + CI 报告）",
            "E0": "自测映射（符合性对照表、模拟编制说明，非认证非送审）",
        },
        "entries": entries,
        "human_items": [{"id": h["id"], "item": h["item"], "level": h["level"],
                         "position": h["position"]} for h in HUMAN_ITEMS],
        "boundaries": BOUNDARIES,
    }


def generate_deliverables(root: Path | None = None) -> list[str]:
    root = Path(root) if root else ROOT
    d = _load(root)
    paths = []

    def put(rel, text):
        paths.append(str(write_text(root / rel, text)))

    put("packages/Package-A-CESI标准岗.md", render_package_a(d))
    put("packages/Package-B-CAICT科研岗.md", render_package_b(d))
    put("evidence/EVIDENCE.md", render_evidence_ledger(d, root))
    put("verification/VERIFICATION.md", render_verification(d))
    put("conformance/C段官方域名项号对位表.md", render_pairing_table(d))
    put("REPORT.md", render_report(d, root))

    manifest = evidence_manifest(d, root)
    write_json(root / "evidence" / "evidence-manifest.json", manifest)
    paths.append(str(root / "evidence" / "evidence-manifest.json"))
    write_text(root / "README.md", render_readme(d))
    return paths


def render_package_a(d: dict) -> str:
    cq, gate = d["cq"], d["gate"]
    return "\n".join([
        "# Package-A｜CESI 标准岗（30 分钟技术面顺序）", "",
        META_HEADER.format(level="E0（自测/模拟，非认证、非送审材料）", link="待 Zenodo DOI（N-01）",
                          cmd="make report", criteria="GB/T 1.1—2020；GB/T 48000.3—2026 5.3/8.2；"
                                                     "《语义描述和互操作要求》6.3 c)/8.6 a)/9.2") .rstrip(),
        "",
        "> 一句话定位：**「我做的是标准条款的可验证性——把定性判据变成可复跑的测试，并给出条款样章与验证依据。」**",
        "",
        "## 交付摆放顺序", "",
        "1. **A1 标准草案样章** `drafts/A1_标准草案样章.md` —— 先证明懂体例与可判定条款（应/宜/可）",
        "2. **A2 编制说明·试验验证节** `drafts/A2_编制说明.md` —— 证明知道依据从哪来（用真实 CI/SHACL/CQ 数据）",
        f"3. **CI/SHACL/推理一致性 + CQ 报告** `evidence/shacl_report.json`、`evidence/consistency_report.json`、"
        f"`evidence/cq_report.json` —— 当前 CQ {cq.get('passed')}/{cq.get('total')}，SHACL conforms={d['shacl'].get('conforms')}，"
        f"语义冲突 {d['cons'].get('semantic_conflict_count')}，门禁 `{gate.get('decision')}`",
        "4. **A3 意见处理表** `drafts/A3_征求意见汇总处理表.md` —— 证明懂「未采纳必须给理由」",
        "5. **A4 查重与体系缺口** `drafts/A4_标准查重与体系缺口表.md` —— 证明有体系观",
        "6. **证据台账一页** `evidence/EVIDENCE.md` —— E0/E1 为主，诚实标注",
        "",
        "## 共用底座（与 Package-B 同一份原始数据）", "",
        "- 唯一工件源：`ontology/*.ttl`、`shapes/shacl.ttl`、`tests/competency_questions.json`、"
        "`conformance/matrix_spec.json`",
        "- 验证试点（含失败—修正轨迹）：`verification/VERIFICATION.md`",
        "- 不变式反例集：`verification/invariant_counterexamples.md`",
        "- 一键复现：`make verify` / `python -m mvc report`",
        "",
        "## 边界", "",
    ] + [f"- {b}" for b in BOUNDARIES[:2]] + [""])


def render_package_b(d: dict) -> str:
    cq = d["cq"]
    return "\n".join([
        "# Package-B｜CAICT 科研岗", "",
        META_HEADER.format(level="E0（自测/模拟，非认证、非送审材料）", link="待 Zenodo DOI（N-01）",
                          cmd="make benchmark && make report",
                          criteria="《本体建模能力要求》5 域 20 项；《语义描述和互操作要求》8.6/3.10/7.5").rstrip(),
        "",
        "> 一句话定位：**「我做的是评估体系的供给侧——判据可执行化 + 跨实现一致性验证 + 可复制案例。」**",
        "",
        "## 交付摆放顺序", "",
        "1. **B1 研究报告** `reports/B1_研究报告.md` —— 先展示写作与结论能力",
        "2. **B2 评估体系设计稿** `reports/B2_评估体系设计稿.md` —— 能力域→能力项→指标→L1–L5 分级判据",
        "3. **B3 Benchmark 跨实现比对** `benchmark/benchmark_results.json` —— 技术硬证据",
        "4. **B4 案例卡** `reports/B4_案例卡.md` —— 可复制、可推广",
        "5. **参考实现 + DOI + 留痕台账** `ontology/`、`evidence/EVIDENCE.md` —— 支撑材料",
        "",
        f"当前底座数据：CQ {cq.get('passed')}/{cq.get('total')}，推理闭包 "
        f"{d['cons'].get('inference_closure_size')} 条，四维质量 "
        f"{d['gov'].get('four_dimension_quality',{}).get('overall_score')}。",
        "",
        "## 共用 L0 声明", "",
        "两包共用同一 L0 DOI（待 N-01 回填）与同一份原始数据，"
        "**绝不允许出现两套事实、两个数字**；任何数字均可回溯到 `evidence/` 下对应 JSON。",
        "",
        "## 边界", "",
    ] + [f"- {b}" for b in BOUNDARIES[2:]] + [""])


def render_evidence_ledger(d: dict, root: Path) -> str:
    m = evidence_manifest(d, root)
    lines = [
        "# EVIDENCE｜证据台账（人读）", "",
        f"> 生成时间：{now_iso()}　|　机读版：`evidence/evidence-manifest.json`",
        "",
        "## 证据分级（对外表述统一使用，禁止越级）", "",
        "| 等级 | 类型 | 允许表述 |", "|---|---|---|",
        "| E5 | 正式署名 | 仅当确实在起草人/参编单位名单中 |",
        "| E4 | 第三方采纳 | 须有处理表/汇总记录 |",
        "| E3 | 组织级参与 | 「参与者/贡献者」 |",
        "| E2 | 个人公开规范 | 「个人草案/贡献物（非标准、未评审）」 |",
        "| E1 | 可复现工件 | 「公开可复现参考实现」（需 Zenodo DOI + release + CI 报告） |",
        "| E0 | 自测映射 | **「自测/模拟，非认证、非送审材料」** |",
        "",
        f"当前主力为 E0/E1；**E1 尚未成立**（L0 DOI 状态：`{m['l0_doi_status']}`）。"
        "E2–E4 有多少写多少；任何「通过评测/获证/参编/被采纳」若未真实发生，一律不写。",
        "",
        "## 台账条目", "",
        "| 条目 | 日期 | 类型 | URL/DOI | 角色 | 声称级别 | 对应岗位 | 对应判据 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in m["entries"]:
        lines.append(f"| `{e['id']}` | {e['date']} | {e['type']} | {e['url_or_doi'] or '—'} | "
                     f"{e['role']} | {e['claim_level']} | {e['target_position']} | {e['criteria']} |")
    lines += [
        "",
        "## 待人工升级条目", "",
        "| 编号 | 事项 | 目标级别 | 对应岗位 |", "|---|---|---|---|",
    ]
    for h in m["human_items"]:
        lines.append(f"| {h['id']} | {h['item']} | {h['level']} | {h['position']} |")
    lines += [
        "",
        "## 执行留痕边界（对齐规划 3.4）", "",
        "- `evidence/agent_audit_log.jsonl` 是**内部 append-only 执行日志 + 顺序完整性自检**，"
        "不是可信时间戳/签名体系，详见 `evidence/audit_profile.md`；",
        "- 若涉及推理证据格式，应复用现有 Evidence/COSE/SCITT 类机制，本工程只定义字段 profile，"
        "**不自建哈希链/签名体系对外声称**；",
        "- 防断链与时间证据以 Zenodo release DOI、GitHub CI 报告、平台回执为准（N-01/N-08/N-09）。",
        "",
        "## 三条必须守住的边界", "",
    ]
    lines += [f"{i}. {b}" for i, b in enumerate(BOUNDARIES, 1)]
    lines.append("")
    return "\n".join(lines)


def render_verification(d: dict) -> str:
    f, s, diff, rb = d["pilot_f"], d["pilot_s"], d["diff"], d["rollback"]
    inv = d["invariants"]
    return "\n".join([
        "# 验证试点报告（研制—验证—反馈—优化闭环）", "",
        META_HEADER.format(level="E0（自测，非认证、非送审材料）", link="—", cmd="python -m mvc pilot",
                          criteria="《语义描述和互操作要求》6.3 c)/8.6 a)；GB/T 48000.3—2026 8.2").rstrip(),
        "",
        "## 1. 闭环时间线", "",
        "```text",
        "研制  v0.1.0 工件（含两处真实缺陷）",
        "  ↓ 验证  SHACL + CQ + ACL 自检 → failure_v0.1.json",
        "  ↓ 反馈  缺陷定位 + 修正项 F-01~F-03",
        "  ↓ 优化  v0.2.0（补约束 / 拆授权层 / 加回退阻断）",
        "  ↓ 复验  SHACL + CQ + 门禁 → success_v0.2.json",
        "  ↓ 治理  版本 diff + 回滚归档 + 权限不复活演练",
        "```",
        "",
        "## 2. 失败—修正轨迹（本报告的判据核心）", "",
        f"- 失败轮 v0.1.0：`{f.get('verdict')}`，SHACL conforms={f.get('shacl',{}).get('conforms')}，"
        f"违规 {f.get('shacl',{}).get('violation_count')} 条，CQ 通过率 {f.get('cq_pass_rate')}，"
        f"失败 ID {f.get('cq_failed_ids')}；检出「映射即授权」越权三元组",
        f"- 复验轮 v0.2.0：`{s.get('verdict')}`，CQ {s.get('cq_passed')}/{s.get('cq_total')}，"
        f"SHACL conforms={s.get('shacl',{}).get('conforms')}",
        "",
        "| 编号 | 失败 | 修正 | 代码位置 |", "|---|---|---|---|",
    ] + [f"| {c['id']} | {c['failure']} | {c['correction']} | `{c['code_ref']}` |"
         for c in s.get("corrections", [])] + [
        "",
        "## 3. 三条不变式反例集", "",
        "> 规划 2.1(5)：对齐不扩权、继承不继承授权、回退不恢复撤销，各配可复现反例与拒绝原因码。",
        "",
        "| 不变式 | 反例 | 拒绝原因码 | 复现 |", "|---|---|---|---|",
    ] + [f"| {x['invariant']} | {x['counterexample']} | `{x['reason_code']}` | `{x['reproduce']}` |"
         for x in inv.get("invariants", [])] + [
        "",
        "## 4. 版本比对与回滚归档", "",
        f"- `evidence/version_diff.json`：新增 {diff.get('added_count')} 条、删除 {diff.get('removed_count')} 条三元组",
        f"- 回滚演练：回退到 {rb.get('model_version_after')}，归档 `{rb.get('archive_file')}`；"
        f"复活企图阻断 {rb.get('resurrection_attempts_blocked')} 次，实际权限复活={rb.get('privilege_resurrection')}",
        f"- Breaking change 检测：`{d['breaking'].get('decision', 'N/A')}`（详见 evidence/breaking_change_report.json）",
        "",
        "## 5. 结论与人工确认位", "",
        "工程侧闭环已完成：失败可复现、修正可定位、复验可判定、版本可回滚且权限不复活。",
        "",
        "**需人工**：承担单位/场景边界/双方签字（N-08 试点事件）；在凭证到位前不得写「已参与官方验证试点」。",
        "",
        "## 6. 复现", "", "```bash", "python -m mvc pilot", "python -m mvc report", "```", "",
    ])


def render_pairing_table(d: dict) -> str:
    m = d["matrix"]
    c = [r for r in m.get("rows", []) if r["section"] == "C"]
    policy = m.get("item_number_policy", {})
    legacy = m.get("engineering_domains_legacy", [])
    lines = [
        "# C 段官方域名/项号对位表", "",
        META_HEADER.format(level="E0（自测映射）", link="—", cmd="python -m mvc report",
                          criteria="《本体建模能力要求》5 域 20 项；conformance/matrix_spec.json").rstrip(),
        "",
        "## 口径", "",
        f"- 正式文本 **未提供官方数字编号**（{policy.get('evidence','')}）；"
        f"项号采用 {policy.get('item_no_used','')}，不编造编号。",
        f"- 次级字段 `{', '.join(legacy)}` 仅内部对位使用，不是官方域名。",
        "",
        "## 5 域汇总", "",
        "| 官方域名 | 官方项数 | 工程行号 | xlsx 行范围 | 次级分组（仅内部） |", "|---|---|---|---|---|",
    ]
    for dom in m.get("engineering_domains", []):
        sub = [r for r in c if r["official_domain"] == dom]
        if not sub:
            continue
        lo = int(sub[0]["official_item_no"].split("B")[-1])
        hi = int(sub[-1]["official_item_no"].split("B")[-1])
        lines.append(f"| {dom} | {len(sub)} | {sub[0]['row_id']}–{sub[-1]['row_id']} | "
                     f"A{lo}:B{hi} | {', '.join(sorted({r['internal_group'] for r in sub}))} |")
    lines += ["", "## 20 项完整对位", "",
              "| 工程行号 | 官方域名 | 官方项号 | 官方能力项名 | 对位条款号 | 我方能力项 | 测试ID | 次级分组（仅内部） |",
              "|---|---|---|---|---|---|---|---|"]
    for r in c:
        clause = r["clause_no"].split("；对位 ")[-1]
        lines.append(f"| {r['row_id']} | {r['official_domain']} | `{r['official_item_no']}` | "
                     f"{r['official_item']} | `{clause}` | {r['our_capability_id']} {r['capability_label']} | "
                     f"{', '.join(r['test_ids'])} | {r['internal_group']} |")
    lines += ["", f"> 核验结论：{len(c)}/20 项、{len(set(r['official_domain'] for r in c))}/5 域、"
              f"{len(set(r['official_item_no'] for r in c))}/20 项号唯一、"
              f"{sum(1 for r in c if r['auto_status']=='satisfied')}/20 已满足。", ""]
    return "\n".join(lines)


def render_report(d: dict, root: Path) -> str:
    cq, gate, cons = d["cq"], d["gate"], d["cons"]
    m = d["matrix"]
    bench = d["benchmark"]
    return "\n".join([
        "# 完成情况报告与人工配合清单", "",
        f"> 生成时间：{now_iso()}　|　依据一源两包交付规范执行　|　本文件是**人工配合的权威清单**",
        "",
        "## 1. 一句话结论", "",
        "已把「渠道覆盖型成果集」改造为**一源两包**：唯一工件源在顶层 10 个目录，"
        "产出 Package-A（CESI 标准岗）与 Package-B（CAICT 科研岗），"
        "两包共用同一份原始数据。底座 6 项、标准岗 4 件、科研岗 4 件均已落盘；"
        f"仍差 **{len(HUMAN_ITEMS)} 项人工配合**（P0 {sum(1 for h in HUMAN_ITEMS if h['priority']=='P0')} 项），"
        "主要集中在第三方 DOI/IRI 注册、真实检索记录与体例校核——这些无法由工程侧代办或代声称。",
        "",
        "## 2. 完成情况（按新规划逐项）", "",
        "### 2.1 保留并升级的共用底座（6/6）", "",
        "| 项 | 位置 | 状态 |", "|---|---|---|",
        f"| 参考实现 OWL2/Turtle + JSON-LD + SHACL(0 error) + 推理一致性 | `ontology/`, `shapes/`, "
        f"`evidence/consistency_report.json` | 完成，SHACL conforms={d['shacl'].get('conforms')}，"
        f"违规 {d['shacl'].get('violation_count')} |",
        f"| CQ 测试集 ≥20 条，含正例/反例/失败分类，接 CI | `tests/competency_questions.json`, "
        f"`.github/workflows/verify.yml` | 完成，{cq.get('total')} 条 |",
        f"| 符合性对照表（CAICT 三套能力项 + CESI 评价指标 + 语义互操作） | `conformance/` | "
        f"完成，{m.get('total_rows')} 行/{m.get('counts',{}).get('satisfied')} 已满足 |",
        "| 验证试点报告含失败—修正轨迹 | `verification/VERIFICATION.md` | 完成，F-01~F-03 真实留档 |",
        f"| 语义访问控制三条不变式反例集 | `verification/invariant_counterexamples.*` | 完成，"
        f"{len(d['invariants'].get('invariants', []))} 条含拒绝原因码 |",
        f"| 治理证据（语义化版本/门禁/breaking change 检测/回滚记录） | `evidence/governance_report.json`, "
        f"`evidence/breaking_change_report.json` | 完成，门禁 `{gate.get('decision')}` |",
        "",
        "### 2.2 CESI 标准岗四件（4/4，均为模拟/自测）", "",
        "| 作品 | 位置 | 状态 |", "|---|---|---|",
        "| A1 标准草案样章（GB/T 1.1 体例，应/宜/可） | `drafts/A1_标准草案样章.md` | 完成 |",
        "| A2 编制说明（含试验验证分析与综述） | `drafts/A2_编制说明.md` | 完成 |",
        "| A3 征求意见汇总处理表（8–15 条，含未采纳理由） | `drafts/A3_征求意见汇总处理表.md` | 完成 |",
        "| A4 标准查重与体系缺口表 | `drafts/A4_标准查重与体系缺口表.md` | 结构完成，检索记录待人工 N-04 |",
        "",
        "### 2.3 CAICT 科研岗四件（4/4）", "",
        "| 作品 | 位置 | 状态 |", "|---|---|---|",
        "| B1 研究报告（问题—方法—数据—结论—建议，含图表） | `reports/B1_研究报告.md` | 完成 |",
        "| B2 评估体系设计稿（能力域→指标→L1–L5） | `reports/B2_评估体系设计稿.md` | 完成 |",
        f"| B3 Benchmark 跨实现比对 | `benchmark/` | 完成，{len(bench.get('reasoners', []))} 档推理器 × "
        f"{len(bench.get('runtimes', []))} 运行时（本地实现，见 N-06） |",
        "| B4 案例卡（1 页） | `reports/B4_案例卡.md` | 完成 |",
        "",
        "### 3.1 目录结构、3.2 分级、3.3 可复现、3.4 台账、4 两包", "",
        "- 目录：按交付规范建立 10 个顶层目录 + `packages/`；",
        "- 分级：E0–E5 落到 `evidence/EVIDENCE.md` 与 `evidence-manifest.json`，当前主力 E0，E1 待 DOI；",
        "- 可复现：`repro/requirements.lock` + `Makefile`（`make verify`）+ `repro/run.py` + "
        "`CITATION.cff`（ORCID 占位）；",
        "- 台账：人读/机读双份；哈希链降级为内部执行留痕并写 `evidence/audit_profile.md`；",
        "- 两包：`packages/Package-A-CESI标准岗.md`、`packages/Package-B-CAICT科研岗.md`（交付顺序 + 一句话定位 + 共用 L0 声明）。",
        "",
        "## 3. 验证证据", "",
        "| 指标 | 值 |", "|---|---|",
        f"| CQ | {cq.get('passed')}/{cq.get('total')}（通过率 {cq.get('pass_rate')}） |",
        f"| SHACL | conforms={d['shacl'].get('conforms')}，违规 {d['shacl'].get('violation_count')} |",
        f"| 推理 / 语义冲突 | 闭包 {cons.get('inference_closure_size')} 条，冲突 {cons.get('semantic_conflict_count')} |",
        f"| 对照表 | {m.get('counts',{}).get('satisfied')}/{m.get('total_rows')} 已满足 |",
        f"| 发布门禁 | {gate.get('decision')}（{len(gate.get('checks',[]))} 项检查，失败 {gate.get('failed_checks')}） |",
        f"| 四维质量 | {d['gov'].get('four_dimension_quality',{}).get('overall_score')} |",
        f"| 回归测试 | 见 `make verify` / `pytest -q` |",
        "",
        "## 4. 需人工配合（怎么配合）", "",
        "| 编号 | 事项 | 级别 | 对应岗位 | 为什么机器做不了 | 验收判据 |", "|---|---|---|---|---|---|",
    ] + [f"| {h['id']} | {h['item']} | `{h['priority']}` / {h['level']} | {h['position']} | "
         f"{h['why']} | {h['acceptance']} |" for h in HUMAN_ITEMS] + [
        "",
    ] + _render_human_details() + [
        "## 5. 三条必须守住的边界", "",
    ] + [f"{i}. {b}" for i, b in enumerate(BOUNDARIES, 1)] + [
        "",
        "## 6. 已知限制（未隐藏）", "",
        "- `https://example.org/` 仍为演示占位 IRI，命名空间尚不可解析（N-02）；",
        "- 无 Zenodo DOI、无真实 CI 运行报告、无第三方采纳/参编/证书（E1–E5 未成立）；",
        "- B3 为本地两档推理器与两种运行时配置，非第三方框架比对（N-06）；",
        "- A1–A4 为模拟/自测件，不是送审材料；A4 检索记录待人工补全；",
        "- 三项量化业务指标仍为 `pending-field-measurement`（N-10）；",
        "- B 框架正式文本为征求意见稿，报批后条款号可能变动。",
        "",
        "## 7. 复现", "", "```bash", "make verify", "make benchmark", "make report", "```", "",
    ])


def _render_human_details() -> list[str]:
    out = []
    for h in HUMAN_ITEMS:
        out += [f"### {h['id']} · {h['item']}　`{h['priority']}`", "",
                f"- **为什么机器做不了**：{h['why']}",
                f"- **谁来做**：{h['who']}",
                "- **怎么配合**："]
        out += [f"  {i}. {s}" for i, s in enumerate(h["how"], 1)]
        out += [f"- **产出物**：{h['output']}", f"- **验收判据**：{h['acceptance']}", ""]
    return out


def render_readme(d: dict) -> str:
    return "\n".join([
        "# MVC · 一源两包（One Source, Two Packages）", "",
        "按一源两包交付规范组织：唯一工件源 → Package-A（CESI 标准岗）/ Package-B（CAICT 科研岗）。",
        "",
        "## 快速开始", "",
        "```bash",
        "make verify      # 形式化验证：SHACL / CQ / 推理 / 冲突 / 双导出",
        "make benchmark   # 跨实现比对",
        "make report      # 重建两包索引、证据台账、完成情况报告",
        "```",
        "",
        "## 目录（规划 3.1）", "",
        "| 路径 | 内容 |", "|---|---|",
        "| `ontology/` | OWL2/Turtle + JSON-LD + 命名空间文档（唯一工件源 TBox/ABox） |",
        "| `shapes/` | SHACL 约束库 |",
        "| `tests/` | CQ 题库（正例/反例/失败分类）+ pytest 回归 |",
        "| `conformance/` | 符合性对照表（机读 JSON + 人读 MD） |",
        "| `verification/` | 验证试点报告（含失败—修正轨迹）+ 不变式反例集 |",
        "| `benchmark/` | 跨实现比对结果 + 复现脚本 + 原始输出 |",
        "| `drafts/` | A1 标准样章 / A2 编制说明 / A3 意见处理表 / A4 查重比对 |",
        "| `reports/` | B1 研究报告 / B2 评估体系 / B4 案例卡 |",
        "| `repro/` | 依赖锁、一键运行入口、CITATION.cff |",
        "| `evidence/` | EVIDENCE.md + evidence-manifest.json（证据台账） |",
        "| `packages/` | 两包交付索引 |",
        "| `mvc/` | 构建引擎（读取上述唯一工件源） |",
        "",
        "## 入口", "",
        "1. `REPORT.md` —— 完成情况与人工配合清单；",
        "2. `packages/Package-A-CESI标准岗.md` / `packages/Package-B-CAICT科研岗.md`；",
        "3. `evidence/EVIDENCE.md` —— 证据分级台账（E0 为主，禁止越级声称）。",
        "",
        "> 两包共用同一 L0 DOI（待回填）与同一份原始数据，不得出现两套事实、两个数字。",
        "",
    ])
