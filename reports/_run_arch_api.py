import json, os, urllib.request

BASE = "/sandboxdata/workspace/file/engine_v7_2"
scan = json.load(open(BASE + "/reports/self_arch_scan_20261102.json"))
KEY = os.environ.get("ARK_API_KEY", "")  # 密钥走环境变量，不入仓
URL = "https://ark.cn-beijing.volces.com/api/plan/v3/chat/completions"

lead = (
    "你是九转玄功引擎执行端架构师。基于下列真实扫描事实，直接输出结论性报告，"
    "禁止长篇内心推理，禁止编造数字。中文、条目化，1200-1600字，分四节：\n"
    "一、分层架构现状（代码层/四象调度层/数据记忆层/守护容灾层/内核演化层，每层2-3句）\n"
    "二、短板与风险：每条按「事实依据→问题→P0/P1/P2」列，覆盖：429限流20、失败30、废稿6、"
    "内核复杂度0/多样性0/未涌现、L1坑42、主引擎单文件4811行、认知池文件数与state计数口径差、当前四象shaoyin\n"
    "三、改进优先级：P0立即/P1近期/P2可缓；显式标注「日预算、路由表、select排序=核心三不改，不得动」\n"
    "四、3条最务实、可在下一次阴期本地完成的建议。\n事实：\n"
)
prompt = lead + json.dumps(scan, ensure_ascii=False)

payload = json.dumps({
    "model": "ark-code-latest",
    "messages": [{"role": "user", "content": prompt}],
    "max_tokens": 8000,
    "temperature": 0.3,
}).encode()
req = urllib.request.Request(URL, data=payload, headers={
    "Content-Type": "application/json",
    "Authorization": "Bearer " + KEY,
}, method="POST")

content = finish = reasoning = ""
usage = {}
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read().decode())
    m = d["choices"][0]
    finish = m.get("finish_reason", "")
    content = m["message"].get("content") or ""
    reasoning = m["message"].get("reasoning_content") or ""
    usage = d.get("usage", {})
except Exception as e:
    print("HTTP ERR", repr(e))

print("finish=", finish, "| content_chars=", len(content),
      "| reasoning_chars=", len(reasoning), "| usage=", usage)

if content.strip():
    out = BASE + "/reports/self_arch_analysis_20261102.md"
    header = ("# 引擎内部架构自检报告（API分析）\n"
              "> 2026-11-02 · 源数据 reports/self_arch_scan_20261102.json · "
              "只读分析，未改核心配置 · finish=%s\n\n" % finish)
    open(out, "w").write(header + content)
    print("SAVED:", out)
    print("=====正文=====")
    print(content)
else:
    print("正文为空，reasoning前600字：")
    print(reasoning[:600])
