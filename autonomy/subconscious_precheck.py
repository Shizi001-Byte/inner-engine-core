"""
subconscious_precheck.py — 145号信「审阅者预检」+ 142号信开关3「潜流聚类」落地工具
纯标准库、零云端API、只读 data/subconscious/，可独立运行，也可被主引擎 import。

设计原则（fanxin-engine-ops 三不改）：
  - 不读/不改 DAILY_BUDGET、TASK_MODEL_ROUTING、select_engine 排序；
  - 不修改调度与并发；只做「调用健康预检 + 废因三分流 + 潜流主题聚类」的只读与落盘；
  - 空壳（无 finish、无 reasoning 正文）不被当成有效潜流，只计数到 manifest。

三类废因（145号信承诺）：
  length_cut       finish_reason != stop（预算/超时截断，是配额问题不是产出质量）
  no_reasoning    finish=stop 但 reasoning_content 为空（老空壳，调用异常待补，不归档空文）
  content_waste   调用健康、推理在，但正文确实单薄质量差（可复盘归档）
外加有效候选标签（本轮复盘结论）：
  heavy_reasoning 调用健康 + 正文有结构有结论，偏推理但有效，进回流候选池。

用法：
  python3 subconscious_precheck.py classify      # 对存量潜流做三类预检，写 manifest
  python3 subconscious_precheck.py cluster       # 主题聚类，写高频执念快照
  python3 subconscious_precheck.py both          # 先 classify 再 cluster
"""
import os, json, glob, re, sys, datetime, collections

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SDIR = os.path.join(BASE, "data", "subconscious")


def classify(result: dict) -> dict:
    """对单条调用结果做审阅者预检，返回健康结论。只读输入，不抛异常。"""
    finish = (result.get("finish_reason") or "").strip()
    rc = result.get("reasoning_content") or ""
    body = result.get("content") or ""
    rc_len, body_len = len(rc), len(body)
    structured = bool(re.search(r"##|结论先行|一、|###|\|", body, re.M))
    # 1) 调用是否健康
    if finish and finish != "stop":
        kind = "length_cut"
    elif rc_len == 0:
        kind = "no_reasoning"
    elif finish == "stop" and body_len >= 1000 and structured:
        kind = "heavy_reasoning"
    elif finish == "stop" and body_len >= 1000 and not structured:
        kind = "needs_review"
    elif body_len < 600:
        kind = "content_waste"
    else:
        kind = "healthy_uncertain"
    return {
        "kind": kind,
        "finish": finish or None,
        "reasoning_chars": rc_len,
        "body_chars": body_len,
        "structured": structured,
    }


def _load_all():
    rows = []
    for f in sorted(glob.glob(os.path.join(SDIR, "sub_*.json"))):
        try:
            x = json.load(open(f, encoding="utf-8"))
            x["_file"] = os.path.basename(f)
            rows.append(x)
        except Exception as e:
            print("坏文件跳过:", f, e)
    return rows


def cmd_classify():
    os.makedirs(SDIR, exist_ok=True)
    rows = _load_all()
    out, cnt = [], collections.Counter()
    for x in rows:
        c = classify(x)
        c["task_id"] = x.get("task_id")
        c["file"] = x["_file"]
        c["legacy_reason"] = x.get("reason")
        cnt[c["kind"]] += 1
        out.append(c)
    today = datetime.datetime.now().strftime("%Y%m%d")
    manifest = {
        "date": today,
        "rule_source": "145号信审阅者预检；三类废因 length_cut/no_reasoning/content_waste + heavy_reasoning有效候选",
        "counts": dict(cnt),
        "items": out,
    }
    mp = os.path.join(SDIR, "health_manifest_latest.json")
    json.dump(manifest, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("预检分类:", dict(cnt))
    print("manifest ->", mp)
    for c in out:
        print(f" - {c['kind']:16s} finish={str(c['finish']):6s} body={c['body_chars']:5d} rc={c['reasoning_chars']:5d} {c['task_id']}")
    return manifest


THEMES = {
    "坑库放大10倍压力推演": ["放大10倍", "坑库放大", "新现象", "设计边界"],
    "超时/timeout/熔断压迫": ["timeout", "超时", "熔断", "压迫"],
    "因果链断裂/失败原因未知": ["因果", "未知", "黑匣子", "遮蔽"],
    "锁/并发/重试正反馈": ["lock", "锁", "重试", "并发"],
    "备份-恢复/灾备演练失效": ["备份", "恢复", "灾备", "容灾"],
    "阈值脱钩/白灯假死/观测失真": ["阈值", "白灯", "幻影", "监控", "定义"],
}


def cmd_cluster():
    rows = _load_all()
    topic = {k: [] for k in THEMES}
    for x in rows:
        blob = (x.get("content") or "") + " " + (x.get("reasoning_content") or "")
        for k, kws in THEMES.items():
            if any(w in blob for w in kws):
                topic[k].append(x.get("task_id", ""))
    rank = sorted(topic.items(), key=lambda kv: -len(kv[1]))
    today = datetime.datetime.now().strftime("%Y%m%d")
    lines = ["# 潜流主题聚类快照（阴期本地零API，可复跑）",
             f"> 生成：{today} · 数据源 data/subconscious/sub_*.json · 关键词命中、可追溯到task_id，粗筛非定论", ""]
    lines.append("| 排名 | 反复出现的执念主题 | 命中条数 | task尾号 |")
    lines.append("|---|---|---|---|")
    for i, (k, v) in enumerate(rank, 1):
        tails = ", ".join(t.rsplit("_", 1)[-1] for t in v)
        lines.append(f"| {i} | {k} | {len(v)} | {tails} |")
    md = os.path.join(SDIR, "cluster_snapshot_"+today+".md")
    json_out = os.path.join(SDIR, "cluster_snapshot_"+today+".json")
    json.dump({"date": today, "ranked": [{"theme": k, "hits": len(v), "task_ids": v} for k, v in rank]},
              open(json_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(md, "w", encoding="utf-8").write("\n".join(lines))
    print("聚类 ->", md)
    for k, v in rank:
        print(f"  [{len(v)}] {k}")
    return rank


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "both"
    if mode in ("classify", "both"):
        cmd_classify()
    if mode in ("cluster", "both"):
        cmd_cluster()
