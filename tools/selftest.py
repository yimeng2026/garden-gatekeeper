"""对抗自测：全过用例必须通过；全拦用例必须被拦截。CI 跑本文件。"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from gatekeeper.checks import run  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = run(json.load(open(os.path.join(HERE, "examples\\pass_example", "config.json"), encoding="utf-8")))
f = run(json.load(open(os.path.join(HERE, "examples\\fail_example", "config.json"), encoding="utf-8")))
assert p["verdict"] == "通过", p
assert f["verdict"] == "未通过", f
print("examples\\pass_example ->", p["verdict"], "| examples\\fail_example ->", f["verdict"])
print("selftest OK")
