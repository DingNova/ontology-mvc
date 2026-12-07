# Package-A｜CESI 标准岗（30 分钟技术面顺序）

> 证据等级：E0（自测/模拟，非认证、非送审材料）
> 公开链接或DOI：待 Zenodo DOI（N-01）
> 复现命令：`make report`
> 对应判据条款：GB/T 1.1—2020；GB/T 48000.3—2026 5.3/8.2；《语义描述和互操作要求》6.3 c)/8.6 a)/9.2

> 一句话定位：**「我做的是标准条款的可验证性——把定性判据变成可复跑的测试，并给出条款样章与验证依据。」**

## 交付摆放顺序

1. **A1 标准草案样章** `drafts/A1_标准草案样章.md` —— 先证明懂体例与可判定条款（应/宜/可）
2. **A2 编制说明·试验验证节** `drafts/A2_编制说明.md` —— 证明知道依据从哪来（用真实 CI/SHACL/CQ 数据）
3. **CI/SHACL/推理一致性 + CQ 报告** `evidence/shacl_report.json`、`evidence/consistency_report.json`、`evidence/cq_report.json` —— 当前 CQ 20/20，SHACL conforms=True，语义冲突 0，门禁 `PASS`
4. **A3 意见处理表** `drafts/A3_征求意见汇总处理表.md` —— 证明懂「未采纳必须给理由」
5. **A4 查重与体系缺口** `drafts/A4_标准查重与体系缺口表.md` —— 证明有体系观
6. **证据台账一页** `evidence/EVIDENCE.md` —— E0/E1 为主，诚实标注

## 共用底座（与 Package-B 同一份原始数据）

- 唯一工件源：`ontology/*.ttl`、`shapes/shacl.ttl`、`tests/competency_questions.json`、`conformance/matrix_spec.json`
- 验证试点（含失败—修正轨迹）：`verification/VERIFICATION.md`
- 不变式反例集：`verification/invariant_counterexamples.md`
- 一键复现：`make verify` / `python -m mvc report`

## 边界

- 模拟件必须标注「模拟/自测」：A2、A3 为按法定要素自写的练习件，不是送审材料，不能写成「已提交/已采纳」。
- 不碰证书与参编表述：CAICT 相关能力要求属牵头编制+专项测试/贯标，未见国标或行标编号；「本体智能体能力要求」证书依据为企业标准 Q/KXYCS122-2026。
