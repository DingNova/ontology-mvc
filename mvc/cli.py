"""统一入口：python -m mvc <verify|pilot|report|deliver>"""
from __future__ import annotations

import argparse
import sys

from .onto import ROOT
from .validation import VerificationPipeline


def _echo(title: str, rows: list[str]) -> None:
    print(f"\n=== {title} ===")
    for r in rows:
        print("  " + r)


def cmd_verify(_args) -> int:
    r = VerificationPipeline().run()
    cq, cons = r["cq"], r["consistency"]
    _echo("验证流水线", [
        f"OWL 类 {r['stats']['owl_classes']} / 对象属性 {r['stats']['object_properties']} / 数据属性 {r['stats']['datatype_properties']}",
        f"SHACL conforms={r['shacl_conforms']} 违规={len(r['violations'])}",
        f"CQ {cq['passed']}/{cq['total']} 通过率={cq['pass_rate']}",
        f"推理闭包={r['closure'].inferred_count} 条，语义冲突={len(r['closure'].conflicts)}",
        f"总体一致={cons['overall_consistent']}",
        "证据已写入 evidence/",
    ])
    return 0 if cons["overall_consistent"] else 1


def cmd_benchmark(_args) -> int:
    from .benchmark import run as run_benchmark
    r = run_benchmark()
    _echo("B3 Benchmark 跨实现比对", [
        f"CQ 集 {r['cq_set']}",
        *[f"{x['name']}: {x['passed']}/{x['total']} 准确率={x['accuracy']} 耗时={x['elapsed_ms']}ms"
          for x in r['reasoners']],
        f"一致性率={r['consistency_rate']}，运行时 {len(r['runtimes'])} 档",
        "结果已写入 benchmark/",
    ])
    return 0


def cmd_pilot(_args) -> int:
    from .governance.pilot import run_pilot, rollback_drill
    from .onto import OntologyStore
    store = OntologyStore()
    p = run_pilot(store, ROOT)
    rb = rollback_drill(store, ROOT)
    _echo("验证试点闭环", [
        f"v0.1.0 失败轮: {p['failure']['verdict']}，缺陷 {p['failure']['failure_count']} 处，"
        f"CQ 通过率 {p['failure']['cq_pass_rate']}",
        f"v0.2.0 复验轮: {p['success']['verdict']}，CQ 通过率 {p['success']['cq_pass_rate']}",
        f"版本 diff: +{p['diff']['added_count']} / -{p['diff']['removed_count']} 三元组",
        f"回退演练阻断复活次数={rb['resurrection_attempts_blocked']}",
    ])
    return 0


def _full_chain() -> dict:
    from .alignment.aligner import AlignmentEngine
    from .agent.agent import OntologyAgent
    from .governance.pipeline import run as run_governance
    from .reporting import generate_deliverables

    vp = VerificationPipeline()
    v = vp.run()
    a = AlignmentEngine(vp.store).produce_evidence()
    ag = OntologyAgent(vp.store).run_session()
    g = run_governance(ROOT, vp.store)   # 内部按依赖顺序生成对照表与门禁
    docs = generate_deliverables(ROOT)
    return {"verification": v, "alignment": a, "agent": ag,
            "matrix": g["matrix"], "governance": g, "docs": docs}


def cmd_report(_args) -> int:
    r = _full_chain()
    gate = r["governance"]["gate"]
    _echo("全链路成果集生成", [
        f"CQ {r['verification']['cq']['passed']}/{r['verification']['cq']['total']}，"
        f"SHACL {r['verification']['shacl_conforms']}",
        f"对齐/权限规则全通过={r['alignment']['all_rules_passed']}",
        f"智能体动作={r['agent']['discovered_actions']}，审计链有效={r['agent']['audit_chain']['chain_valid']}",
        f"对照表 {r['matrix']['counts']['satisfied']}/{r['matrix']['total_rows']} 已满足，"
        f"条款已核验 {sum(1 for x in r['matrix']['rows'] if x.get('clause_verified'))} 行，"
        f"人工核验台账 {len(r['matrix']['human_rows'])} 项",
        f"发布门禁={gate['decision']}，质量总分={r['governance']['quality']['overall_score']}",
        f"交付文档 {len(r['docs'])} 份 -> packages/ evidence/ verification/ conformance/",
    ])
    return 0 if gate["decision"] == "PASS" else 1


def cmd_deliver(_args) -> int:
    rc = cmd_report(_args)
    from .util import read_json
    gate = read_json(ROOT / "evidence" / "release_gate.json")
    _echo("交付自检", [
        f"门禁 {gate['decision']}，未通过检查 {gate['failed_checks']}",
        f"人工核验台账 {len(gate['human_review_pending'])} 项（H-01、H-02 已完成，仍待配合 6 项；"
        "详见 REPORT.md）",
        "REPORT.md 是人工配合的权威清单，请勿跳过第 4 节。",
    ])
    return rc


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m mvc", description="MVC 最小可验证闭环")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify", help="形式化验证：SHACL/CQ/推理/冲突与双导出")
    sub.add_parser("pilot", help="验证试点：失败—修正闭环与回滚演练")
    sub.add_parser("benchmark", help="B3 跨实现比对")
    sub.add_parser("report", help="全链路生成成果集与证据")
    sub.add_parser("deliver", help="全链路生成 + 交付自检")
    args = parser.parse_args(argv)
    return {"verify": cmd_verify, "pilot": cmd_pilot, "benchmark": cmd_benchmark,
            "report": cmd_report, "deliver": cmd_deliver}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
