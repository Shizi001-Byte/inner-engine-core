import json, glob, urllib.request, os

BASE = "/sandboxdata/workspace/file/engine_v7_2"
KEY = os.environ.get("ARK_API_KEY", "")  # 密钥走环境变量，不入仓
URL = "https://ark.cn-beijing.volces.com/api/plan/v3/chat/completions"

# 1) 本地压缩素材：不整段喂，每条取关键字段+正文/推理前段
items = []
for f in sorted(glob.glob(BASE + "/data/subconscious/*.json")):
    x = json.load(open(f))
    items.append({
        "task_id": x.get("task_id"),
        "type": x.get("task_type"),
        "reason": x.get("reason"),
        "finish": x.get("finish_reason"),
        "reasoning_tokens": x.get("reasoning_tokens"),
        "total_tokens": x.get("total_tokens"),
        "body_head": (x.get("content") or "")[:800],
        "reason_head": (x.get("reasoning_content") or "")[:350],
    })

facts = {
    "潜流条数": len(items),
    "判废原因分布": {},
    "素材": items,
}
for it in items:
    facts["判废原因分布"][it["reason"]] = facts["判废原因分布"].get(it["reason"], 0) + 1

lead = (
    "你是凡心引擎的复盘者，对应《138号信·被丢弃的990种可能（潜意识/潜流体系）》。下面是本地只读提取的6条“未采纳候选”(data/subconscious)真实素材。"
    "禁止编造数字，只能基于素材。直接结论先行、条目化，分四节，1100-1600字：\n"
    "一、主题聚类：把6条按主题归并成几类，指出哪几个主题/坑点反复跨条出现（这就是138信说的‘反复出现却未被采纳的执念’），每条标注出现次数。\n"
    "二、判废阈值复核：现规则=reasoning_tokens/total>0.60且正文<2000字即归档为潜流；但这6条finish全是stop、正文多在1000-2000字、reason占比0.61-0.72。请判断现有规则是否把‘推理偏重但正文有效’的内容误杀了；并给出三类分流建议(quality_waste质量差 / length_cut预算截断空稿 / heavy_reasoning有效但偏推理)的区分标准，呼应‘判废前先做调用健康性预检’。\n"
    "三、138四步路线完成度：第0步废稿→潜流归档、第1步多候选采样n>1、第2步阴期聚类复盘、第3步潜流回流主意识；逐条给‘已做/未做/证据/缺口’，并指出闭环目前断在哪一环。\n"
    "四、阴期本地零API可落地清单：列出3-5条不改动日预算/路由表/select排序(核心三不改)的下一步动作，按优先级，每条写清输入、产出文件、验收标准。\n"
    "事实素材：\n"
)
prompt = lead + json.dumps(facts, ensure_ascii=False)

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

content = finish = usage = ""
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read().decode())
    m = d["choices"][0]
    finish = m.get("finish_reason", "")
    content = m["message"].get("content") or ""
    usage = d.get("usage", {})
except Exception as e:
    print("HTTP ERR", repr(e))

print("finish=", finish, "content_chars=", len(content), "usage=", usage)
if content.strip():
    out = BASE + "/reports/subconscious_review_20261102.md"
    header = ("# 潜流（潜意识池）复盘报告 · 对应138号信\n"
              "> 2026-11-02 · 源 data/subconscious 6条 · 只读分析 · 核心三不改未触碰 · finish=%s\n\n" % finish)
    open(out, "w").write(header + content)
    print("SAVED:", out)
    print("=====正文=====")
    print(content)
else:
    print("正文为空，不得入库")
