# -*- coding: utf-8 -*-
"""一键运行入口：等价于 make verify / benchmark / report 的组合。"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mvc.cli import main

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "deliver"
    if cmd == "all":
        for c in ("verify", "benchmark", "report"):
            rc = main([c])
            if rc:
                raise SystemExit(rc)
        # 与 Makefile 的 verify 目标等价：补跑回归测试
        rc = subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
        raise SystemExit(rc)
    raise SystemExit(main([cmd]))
