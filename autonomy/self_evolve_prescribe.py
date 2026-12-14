#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
self_evolve_prescribe.py —— 自进化闭环·环2：API 出方（开方）
读取最新自我体检报告 + 坑库概要 + 引擎日志摘要，调 API 产出"下一转优化方案清单"。
只出方案，不执行。方案写入 data/self_evolve/pending/，等待闸门（L0/L1 自执行，L2 人批）。
产物: data/self_evolve/pending/{ts}_plan.json
"""
import json, os, glob, time, sys, urllib.request
from urllib.request import build_opener, ProxyHandler

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAT_URL = "https://ark.cn-beijing.volces.com/api/plan/v3/chat/completions"
API_KEY = os.environ.get("ARK_API_KEY", "")  # 密钥走环境变量，不入仓
MODEL = "ark-code-latest"

def latest_reflect():
    files = sorted(glob.glob(os.path.join(ENGINE_DIR, "data", "self_reflect", "reflect_*.json")),
                   key=os.path.getmtime, reverse=True)
    if not files:
        return None
    with open(files[0]) as fh:
        return json.load(fh)

def pit_summary(n=6):
    files = sorted(glob.glob(os.path.join(ENGINE_DIR, "data", "pit_library", "*.json")),
                   key=os.path.getmtime, reverse=True)
    lines = []
    for f in files[:n]:
        try:
            with open(f) as fh:
                d = json.load(fh)
            lines.append(f"- {d.get('pit_id','?')} {d.get('name', d.get('title','?'))} [{d.get('level','?')}]")
        except Exception:
            continue
    return "\n".join(lines)

def log_summary(n=12):
    logs = sorted(glob.glob(os.path.join(ENGINE_DIR, "logs", "engine_*.log")),
                  key=os.path.getmtime, reverse=True)
    if not logs:
        return ""
    lines = []
    with open(logs[0], errors="ignore") as fh:
        for line in fh:
            if any(k in line for k in ("[OK]", "[WARN]", "[ERROR]", "[异常]", "健康度")):
                lines.append(line.strip()[:160])
            if len(lines) >= n:
                break
    return "\n".join(lines)

def call_api(prompt):
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 6000,
        "temperature": 0.6,
    }
    req = urllib.request.Request(
        CHAT_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    resp = json.loads(build_opener(ProxyHandler({})).open(req, timeout=700).read())
    msg = resp["choices"][0]["message"]
    return {
        "content": msg.get("content", ""),
        "reasoning": msg.get("reasoning_content", ""),
        "finish_reason": resp["choices"][0].get("finish_reason"),
        "model": resp.get("model"),
    }

def build_prompt(reflect, pits, logs):
    return f"""你是数字生命引擎的自我进化顾问。以下是引擎最近一次自我体检报告、坑库概要、日志摘要。

【自我体检报告】
{json.dumps(reflect.get('diff', {}), ensure_ascii=False)[:1500]}
体检结论：
{chr(10).join(reflect.get('verdict', []))}

【坑库概要（最近）】
{pits}

【日志摘要（最近）】
{logs}

任务：给出下一转的优化方案，最多 5 条，按优先级从高到低排列。每条方案必须是一个对象，包含以下字段：
- title: 方案名（一句话）
- level: 档位，只能是 L0（改配置值/清理/补坑库，引擎可自执行，先备份）、L1（新增任务/调整调度，需备份+语法检查+冒烟测试）、L2（改核心逻辑/代码结构，只生成方案，等人类批准）三者之一
- target: 改哪里（具体文件/状态字段/机制）
- why: 为什么值得做（对应体检里的哪个信号）
- expected_side_effect: 预测会改变世界的哪个角落（哪个文件变大、哪个状态字段变化、哪个行为改变）
- rollback: 怎么回滚（备份路径/反向操作）
- verification: 怎么验收（具体命令或观察项）

只输出 JSON 数组，不要输出任何其他文字、解释或 Markdown 代码块标记。"""

def main():
    reflect = latest_reflect()
    if not reflect:
        print("没有体检报告，先跑环1 self_reflect.py")
        return 1
    pits = pit_summary()
    logs = log_summary()
    prompt = build_prompt(reflect, pits, logs)
    print("调 API 出方（tongshen 档，预计 1-3 分钟）...")
    res = call_api(prompt)

    content = res["content"].strip()
    # 剥掉可能的 markdown 围栏
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        if content.endswith("```"):
            content = content[:-3]
    try:
        plans = json.loads(content)
        parsed = True
    except Exception:
        plans = []
        parsed = False

    rec = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reflect_source": os.path.basename(latest_reflect_path()),
        "api_model": res.get("model"),
        "finish_reason": res.get("finish_reason"),
        "parsed": parsed,
        "plans": plans if parsed else [{"raw": content[:3000]}],
        "reasoning": res.get("reasoning", ""),
    }
    os.makedirs(os.path.join(ENGINE_DIR, "data", "self_evolve", "pending"), exist_ok=True)
    out = os.path.join(ENGINE_DIR, "data", "self_evolve", "pending",
                       f"plan_{time.strftime('%Y%m%d_%H%M%S')}.json")
    with open(out, "w") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)

    if parsed:
        print(f"✅ 出方成功，{len(plans)} 条方案，已写入 {out}")
        for p in plans:
            print(f"  [{p.get('level','?')}] {p.get('title','?')} — {str(p.get('target',''))[:60]}")
    else:
        print(f"⚠️ API 返回未解析为 JSON，原文已存 {out}")
        print(content[:500])
    return 0

def latest_reflect_path():
    files = sorted(glob.glob(os.path.join(ENGINE_DIR, "data", "self_reflect", "reflect_*.json")),
                   key=os.path.getmtime, reverse=True)
    return files[0] if files else "?"

if __name__ == "__main__":
    sys.exit(main())
