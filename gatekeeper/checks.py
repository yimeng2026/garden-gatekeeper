# -*- coding: utf-8 -*-
"""五维可执行检查。每条检查返回 (ok, detail)；任一失败即整体未通过。

设计原则（源自 PFE 与 G0 纪律）：
  - 检查必须是硬断言：缺字段/弱断言 = 未通过，而不是跳过；
  - 不信任退出码，只看断言结果；
  - 输出五态 JSON，可直接写入 G0 台账。
"""
import hashlib
import json
import math


def _require(cfg, key, dim):
    if key not in cfg:
        return False, "%s: 缺少必填字段 %r（弱断言视为无效）" % (dim, key)
    return True, cfg[key]


def check_reproducibility(cfg):
    """可复现性：固定种子 + 声明输出哈希且可复算（若产物存在）。"""
    ok1, seed = _require(cfg, "seed", "可复现性")
    if not ok1 or not isinstance(seed, int):
        return False, "可复现性: seed 必须是整数（固定随机种子）"
    ok2, h = _require(cfg, "output_sha256", "可复现性")
    if not ok2 or not (isinstance(h, str) and len(h) == 64):
        return False, "可复现性: output_sha256 必须是 64-hex"
    artifact = cfg.get("output_artifact")
    if artifact:
        try:
            digest = hashlib.sha256(open(artifact, "rb").read()).hexdigest()
            if digest != h:
                return False, "可复现性: 产物哈希不符（%s ≠ %s）" % (digest[:12], h[:12])
        except OSError as e:
            return False, "可复现性: 产物不可读 %s" % e
    return True, "seed=%d, sha256 声明/复算通过" % seed


def check_correctness(cfg):
    """正确性：守恒量/已知解/极限情形，逐条给出期望与容差并在 results 中核对。"""
    res = cfg.get("results", {})
    cons = cfg.get("conserved_quantities", [])
    if not cons:
        return False, "正确性: 未声明任何守恒量/已知解（弱断言无效）"
    for c in cons:
        name, expect, tol = c.get("name"), c.get("expected"), c.get("tolerance")
        if name is None or expect is None or tol is None:
            return False, "正确性: 守恒量声明缺 name/expected/tolerance"
        if name not in res:
            return False, "正确性: 结果缺少守恒量 %r 的实测值" % name
        got = res[name]
        if not isinstance(got, (int, float)) or not isinstance(expect, (int, float)) \
                or not isinstance(tol, (int, float)) or tol <= 0:
            return False, "正确性: %r 的 expected/tolerance/实测值必须是正数" % name
        if math.isclose(got, expect, rel_tol=0, abs_tol=tol):
            continue
        return False, "正确性: %r 实测 %r 超出容差 %r（期望 %r）" % (name, got, tol, expect)
    return True, "全部 %d 条守恒量在容差内" % len(cons)


def check_convergence(cfg):
    """收敛性：残差扫描 ≥3 点且末值 ≤ 声明阈值，且无上升发散趋势。"""
    sweep = cfg.get("residual_sweep", [])
    thr = cfg.get("residual_threshold")
    if not isinstance(sweep, list) or len(sweep) < 3:
        return False, "收敛性: residual_sweep 需 ≥3 点（网格/样本敏感性）"
    if thr is None:
        return False, "收敛性: 缺 residual_threshold"
    last = sweep[-1]
    if not isinstance(last, (int, float)) or last > thr:
        return False, "收敛性: 末点残差 %r > 阈值 %r" % (last, thr)
    first, mid = sweep[0], sweep[len(sweep) // 2]
    if last > mid > first:
        return False, "收敛性: 残差呈发散趋势 %r" % (sweep,)
    return True, "残差扫描 %r 收敛至 %r ≤ %r" % (sweep[:3] + ["…"], last, thr)


def check_applicability(cfg):
    """实用性：适用域 + 失败条件必须显式声明（不许留空）。"""
    domain = cfg.get("applicability_domain")
    fails = cfg.get("failure_conditions")
    if not domain or not isinstance(domain, str) or len(domain) < 8:
        return False, "实用性: 适用域声明缺失或过短"
    if not isinstance(fails, list) or len(fails) < 1 or any(not f for f in fails):
        return False, "实用性: 失败条件清单缺失（PFE：必须声明在哪里会失效）"
    return True, "适用域=%s；失败条件 %d 条" % (domain[:40], len(fails))


def check_comparability(cfg):
    """对比性：同口径参考 + 训练/留出分离。"""
    ref = cfg.get("baseline_reference")
    split = cfg.get("holdout_ratio")
    if not ref:
        return False, "对比性: 缺同口径基线参考"
    if not isinstance(split, (int, float)) or not (0 < split < 1):
        return False, "对比性: holdout_ratio 必须在 (0,1)"
    return True, "基线=%s, holdout=%.2f" % (ref, split)


DIMS = [
    ("可复现性", check_reproducibility),
    ("正确性", check_correctness),
    ("收敛性", check_convergence),
    ("实用性", check_applicability),
    ("对比性", check_comparability),
]


def run(cfg):
    """执行五维检查，返回五态判定 JSON（dict）。任一维失败 => 未通过。"""
    details = []
    ok_all = True
    for name, fn in DIMS:
        ok, detail = fn(cfg)
        details.append({"dimension": name, "ok": ok, "detail": detail})
        ok_all = ok_all and ok
    verdict = "通过" if ok_all else "未通过"
    return {"verdict": verdict, "schema": "gatekeeper/v0",
            "dimensions": details,
            "note": "退出码无意义；以本 JSON 的 dimensions 为准"}


if __name__ == "__main__":
    import sys
    print(json.dumps(run(json.load(open(sys.argv[1], encoding="utf-8"))),
                     ensure_ascii=False, indent=1))
