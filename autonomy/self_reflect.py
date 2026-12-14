#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
self_reflect.py —— 自进化闭环·环1：差异审计（自省）
对比相邻两个状态快照，算出"这轮到底变了什么"，产出结构化自我体检报告。
纯本地、零 API、只读快照，不碰引擎主循环。
产物: data/self_reflect/reflect_{ts}.json
"""
import json, os, glob, time, sys

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP_DIR = os.path.join(ENGINE_DIR, "data", "guardian", "snapshots")
OUT_DIR = os.path.join(ENGINE_DIR, "data", "self_reflect")

DIFF_FIELDS = [
    "zhuan_count", "total_completed", "tasks_failed", "waste_count",
    "cognition_count", "self_heal_count", "reasoning_tokens_total",
]

def latest_snapshots(n=3):
    files = sorted(glob.glob(os.path.join(SNAP_DIR, "engine_state_*.json")),
                   key=os.path.getmtime, reverse=True)
    snaps = []
    for f in files[:n]:
        try:
            with open(f) as fh:
                snaps.append((f, json.load(fh)))
        except Exception:
            continue
    return snaps

def diff(prev, cur):
    out = {}
    for k in DIFF_FIELDS:
        a = prev.get(k, 0) or 0
        b = cur.get(k, 0) or 0
        out[k] = {"prev": a, "cur": b, "delta": b - a}
    # 额度
    for key in ("engine_a", "engine_b", "engine_c"):
        pa, ca = prev.get(key, {}), cur.get(key, {})
        out[key] = {
            "tokens_delta": (ca.get("tokens_used", 0) or 0) - (pa.get("tokens_used", 0) or 0),
            "requests_delta": (ca.get("requests", 0) or 0) - (pa.get("requests", 0) or 0),
            "failures": ca.get("failures", 0),
        }
    return out

def verdict(d, span_sec):
    lines = []
    comp = d.get("total_completed", {})
    cog = d.get("cognition_count", {})
    fail = d.get("tasks_failed", {})
    waste = d.get("waste_count", {})
    heal = d.get("self_heal_count", {})
    reason = d.get("reasoning_tokens_total", {})

    span_min = max(1, span_sec / 60)
    comp_rate = comp["delta"] / span_min if span_min else 0
    cog_rate = cog["delta"] / span_min if span_min else 0
    fail_rate = (fail["delta"] / comp["delta"] * 100) if comp["delta"] else 0
    reason_rate = (reason["delta"] / 1024 / span_min) if span_min else 0  # KiB/min

    lines.append(f"间隔 {span_min:.0f} 分钟，完成 {comp['delta']} 任务（{comp_rate:.2f}/min），"
                 f"失败 {fail['delta']}（{fail_rate:.1f}%），认知净增 {cog['delta']} 条（{cog_rate:.2f}/min），"
                 f"废稿/判废 +{waste['delta']}，自愈 +{heal['delta']} 次，推理消耗 {reason_rate:.1f} KiB/min")
    if fail_rate > 10:
        lines.append("⚠️ 失败率偏高：超过 10%，需查失败集中原因")
    if cog_rate < 0.005 and comp["delta"] > 0:
        lines.append("⚠️ 认知增速过低：任务在跑但认知没进池，可能蒸馏未回收")
    if heal["delta"] > 0:
        lines.append("✅ 有自愈行为：引擎自己在处理异常")
    if waste["delta"] > 0:
        lines.append("✅ 潜流在归档：被丢弃的候选有存档，可复盘")
    return lines

def main():
    snaps = latest_snapshots(3)
    if len(snaps) < 2:
        print("快照不足，跳过")
        return 1
    _, prev = snaps[1]
    _, cur = snaps[0]
    t0 = os.path.getmtime(snaps[1][0])
    t1 = os.path.getmtime(snaps[0][0])
    span_sec = max(1, t1 - t0)

    d = diff(prev, cur)
    v = verdict(d, span_sec)
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "snapshot_span_sec": span_sec,
        "prev_snapshot": os.path.basename(snaps[1][0]),
        "cur_snapshot": os.path.basename(snaps[0][0]),
        "diff": d,
        "verdict": v,
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"reflect_{time.strftime('%Y%m%d_%H%M%S')}.json")
    with open(out, "w") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print("\n".join(v))
    print("已写入:", out)
    return 0

if __name__ == "__main__":
    sys.exit(main())
