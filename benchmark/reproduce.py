# -*- coding: utf-8 -*-
"""B3 一键复现：从工作区任意位置运行即可重建 benchmark 结果。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mvc.benchmark import run  # noqa: E402

if __name__ == "__main__":
    r = run()
    print("B3 复现完成")
    print("CQ 集:", r["cq_set"])
    for x in r["reasoners"]:
        print(f"  {x['name']}: {x['passed']}/{x['total']} 准确率={x['accuracy']} "
              f"闭包={x['closure_triples']} 耗时={x['elapsed_ms']}ms")
    print("一致性率:", r["consistency_rate"])
    print("结果: benchmark/benchmark_results.json, benchmark/raw/")
