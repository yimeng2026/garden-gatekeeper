"""对抗自测：全过用例必须通过；全拦用例必须被拦截。CI 跑本文件。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from gatekeeper.checks import run  # noqa: E402


def load(name):
    p = os.path.join(HERE, "examples", name, "config.json")
    return json.load(open(p, encoding="utf-8"))


p = run(load("pass_example"))
f = run(load("fail_example"))
assert p["verdict"] == "通过", p
assert f["verdict"] == "未通过", f
print("pass_example ->", p["verdict"], "| fail_example ->", f["verdict"])
print("selftest OK")
