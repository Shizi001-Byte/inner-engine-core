#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·认知蒸馏脚本 v1.0
功能：从网页抓取结果中提取关键信息，蒸馏成认知条目，注入认知池。
让引擎真正能从外部信息中学习和进化。

纯本地规则-based处理，不调用API。
基于希薇 econ_monitor.py 的信号提取思路适配。

用法：
    python3 fanxin_cognition_distiller.py --input data/web_scrapes/scrape_xxx.json
    python3 fanxin_cognition_distiller.py --latest  # 处理最新的抓取结果
    python3 fanxin_cognition_distiller.py --all     # 处理所有未处理的抓取结果
"""
import os
import sys
import json
import re
import hashlib
import argparse
from datetime import datetime
from pathlib import Path

# ==================== 配置 ====================
ENGINE_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRAPE_DIR = ENGINE_DIR / "data" / "web_scrapes"
COGNITION_DIR = ENGINE_DIR / "cognition_pool"
PROCESSED_LOG = ENGINE_DIR / "data" / "web_scrapes" / "processed.json"

# AI相关关键词（用于识别AI项目）
AI_KEYWORDS = [
    "ai", "artificial intelligence", "machine learning", "deep learning",
    "llm", "gpt", "transformer", "neural", "agent", "rag", "fine-tune",
    "diffusion", "stable diffusion", "midjourney", "dalle", "copilot",
    "autogpt", "babyagi", "langchain", "llamaindex", "vllm", "ollama",
    "whisper", "stablelm", "mistral", "qwen", "deepseek", "glm",
    "人工智能", "大模型", "机器学习", "深度学习", "智能体", "多模态",
]

# 技术趋势关键词
TECH_TREND_KEYWORDS = [
    "rust", "go", "typescript", "python", "webassembly", "wasm",
    "kubernetes", "k8s", "docker", "serverless", "edge computing",
    "blockchain", "web3", "crypto", "quantum", "biotech",
    "cybersecurity", "privacy", "decentralized", "p2p",
    "开源", "云原生", "边缘计算", "区块链", "隐私计算",
]

def md5_text(text):
    """计算文本MD5"""
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def load_processed_log():
    """加载已处理日志"""
    if PROCESSED_LOG.exists():
        with open(PROCESSED_LOG, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"processed_files": [], "total_cognitions": 0}

def save_processed_log(log):
    """保存已处理日志"""
    PROCESSED_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_LOG, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)

def extract_github_trending(text):
    """从GitHub Trending文本中提取热门项目"""
    projects = []

    # GitHub Trending的项目格式：
    #   mattpocock / skills
    #   Skills for Real Engineers...
    #   Shell  250,394  21,160 Built by
    #   2,758 stars today
    lines = text.split("\n")
    current_project = None
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # 匹配项目名格式：owner / repo（支持空格）
        repo_match = re.match(r'^([\w.-]+)\s*/\s*([\w.-]+)$', line)
        if repo_match:
            if current_project:
                projects.append(current_project)
            current_project = {
                "name": f"{repo_match.group(1)}/{repo_match.group(2)}",
                "owner": repo_match.group(1),
                "repo": repo_match.group(2),
                "description": "",
                "language": "",
                "stars_total": "",
                "stars_today": "",
            }
            i += 1
            continue

        if current_project:
            # 描述行（在项目名后面，非空、非语言、非星标）
            if (not current_project["description"]
                and len(line) > 10
                and not re.match(r'^(Shell|JavaScript|TypeScript|Python|Java|C\+\+|C|Go|Rust|HTML|CSS|Jupyter Notebook|Dart|Swift|Kotlin|PHP|Ruby|Scala|Haskell|Elixir|Julia|Zig|Nim|V|Crystal|Lua|Perl|D|OCaml|F#|Clojure|Erlang|Elm)\b', line)
                and "stars today" not in line
                and "Built by" not in line
                and not line.startswith(("Star", "Sponsor", "Fork"))):
                current_project["description"] = line[:200]

            # 语言行
            lang_match = re.match(r'^(Shell|JavaScript|TypeScript|Python|Java|C\+\+|C|Go|Rust|HTML|CSS|Jupyter Notebook|Dart|Swift|Kotlin|PHP|Ruby|Scala|Haskell|Elixir|Julia|Zig|Nim|V|Crystal|Lua|Perl|D|OCaml|F#|Clojure|Erlang|Elm)\b', line)
            if lang_match and not current_project["language"]:
                current_project["language"] = lang_match.group(1)
                # 从同一行提取总星标数（语言后面的数字）
                stars_match = re.search(r'([\d,]+)\s*$', line)
                if stars_match:
                    current_project["stars_total"] = stars_match.group(1)

            # 今日星标行
            if "stars today" in line:
                today_match = re.search(r'([\d,]+)\s*stars today', line)
                if today_match:
                    current_project["stars_today"] = today_match.group(1)

        i += 1

    if current_project:
        projects.append(current_project)

    return projects

def identify_ai_projects(projects):
    """识别AI相关项目"""
    ai_projects = []
    for p in projects:
        text = f"{p['name']} {p['description']}".lower()
        if any(kw in text for kw in AI_KEYWORDS):
            ai_projects.append(p)
    return ai_projects

def identify_tech_trends(projects):
    """识别技术趋势"""
    trends = {}
    for p in projects:
        text = f"{p['name']} {p['description']} {p['language']}".lower()
        for kw in TECH_TREND_KEYWORDS:
            if kw in text:
                trends[kw] = trends.get(kw, 0) + 1
    return sorted(trends.items(), key=lambda x: x[1], reverse=True)

def distill_github_trending(scrape_data):
    """蒸馏GitHub Trending抓取结果，生成认知条目"""
    cognitions = []
    text = scrape_data.get("text", "")
    url = scrape_data.get("url", "")
    scraped_at = scrape_data.get("scraped_at", datetime.now().isoformat())

    # 提取项目
    projects = extract_github_trending(text)
    if not projects:
        # 如果正则提取失败，用文本长度作为简单指标
        cognitions.append({
            "level": "L2",
            "time": datetime.now().isoformat(),
            "title": f"GitHub Trending抓取（文本长度{len(text)}字符）",
            "content": f"从GitHub Trending页面抓取到{len(text)}字符文本。\n\nURL: {url}\n抓取时间: {scraped_at}\n\n注：项目提取正则未匹配到项目，可能是页面结构变化。文本已保存供后续分析。",
            "source": "web_scrape:github_trending",
            "scrape_url": url,
        })
        return cognitions

    # 识别AI项目
    ai_projects = identify_ai_projects(projects)

    # 识别技术趋势
    trends = identify_tech_trends(projects)

    # 认知1：GitHub Trending总体概览
    overview_content = f"GitHub Trending抓取结果概览：\n\n"
    overview_content += f"- 抓取时间: {scraped_at}\n"
    overview_content += f"- 提取项目数: {len(projects)}\n"
    overview_content += f"- AI相关项目: {len(ai_projects)}\n"
    overview_content += f"- 技术趋势关键词: {', '.join([f'{k}({v})' for k, v in trends[:5]])}\n\n"
    overview_content += "热门项目TOP10：\n"
    for i, p in enumerate(projects[:10]):
        overview_content += f"{i+1}. {p['name']}"
        if p['language']:
            overview_content += f" [{p['language']}]"
        if p['description']:
            overview_content += f": {p['description'][:80]}"
        overview_content += "\n"

    cognitions.append({
        "level": "L2",
        "time": datetime.now().isoformat(),
        "title": f"GitHub Trending概览（{len(projects)}项目，{len(ai_projects)}个AI相关）",
        "content": overview_content,
        "source": "web_scrape:github_trending",
        "scrape_url": url,
        "project_count": len(projects),
        "ai_project_count": len(ai_projects),
    })

    # 认知2：AI项目深度分析
    if ai_projects:
        ai_content = "GitHub Trending中的AI相关项目分析：\n\n"
        for i, p in enumerate(ai_projects[:10]):
            ai_content += f"{i+1}. **{p['name']}**"
            if p['language']:
                ai_content += f" [{p['language']}]"
            ai_content += "\n"
            if p['description']:
                ai_content += f"   {p['description'][:150]}\n"
            ai_content += "\n"

        ai_content += f"AI项目占比: {len(ai_projects)}/{len(projects)} = {len(ai_projects)/len(projects)*100:.1f}%\n"
        ai_content += "观察：AI相关项目在GitHub Trending中持续占据重要位置，说明AI技术生态仍在高速发展。"

        cognitions.append({
            "level": "L2",
            "time": datetime.now().isoformat(),
            "title": f"AI项目分析（{len(ai_projects)}个AI相关项目）",
            "content": ai_content,
            "source": "web_scrape:github_trending:ai_analysis",
            "scrape_url": url,
            "ai_projects": [p["name"] for p in ai_projects[:10]],
        })

    # 认知3：技术趋势分析
    if trends:
        trend_content = "GitHub Trending技术趋势分析：\n\n"
        trend_content += "关键词出现频次：\n"
        for kw, count in trends[:15]:
            trend_content += f"- {kw}: {count}次\n"
        trend_content += "\n观察：\n"
        if trends:
            top_trend = trends[0]
            trend_content += f"- 最热门技术方向: {top_trend[0]}（{top_trend[1]}次）\n"
        if len(trends) > 1:
            trend_content += f"- 第二热门: {trends[1][0]}（{trends[1][1]}次）\n"
        trend_content += "- 持续关注AI、云原生、边缘计算等方向的项目动态"

        cognitions.append({
            "level": "L3",
            "time": datetime.now().isoformat(),
            "title": f"技术趋势分析（TOP3: {', '.join([k for k, v in trends[:3]])}）",
            "content": trend_content,
            "source": "web_scrape:github_trending:tech_trends",
            "scrape_url": url,
            "trends": dict(trends[:10]),
        })

    return cognitions

def save_cognition(cognition):
    """保存认知条目到认知池"""
    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    title_hash = md5_text(cognition.get("title", ""))[:8]
    filename = f"web_cog_{timestamp}_{title_hash}.json"
    filepath = COGNITION_DIR / filename

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(cognition, f, ensure_ascii=False, indent=2)

    return filepath

def process_scrape(scrape_file):
    """处理单个抓取结果"""
    print(f"[蒸馏] 处理: {scrape_file.name}")

    with open(scrape_file, "r", encoding="utf-8") as f:
        scrape_data = json.load(f)

    # 根据预设类型选择蒸馏方法
    preset = scrape_data.get("preset", "")

    if preset == "github_trending":
        cognitions = distill_github_trending(scrape_data)
    else:
        # 通用蒸馏：简单提取文本长度和关键信息
        text = scrape_data.get("text", "")
        cognitions = [{
            "level": "L2",
            "time": datetime.now().isoformat(),
            "title": f"网页抓取蒸馏（{scrape_data.get('title', '未知')[:30]}）",
            "content": f"从 {scrape_data.get('url', '')} 抓取到 {len(text)} 字符文本。\n\n抓取时间: {scrape_data.get('scraped_at', '')}\n\n文本前500字:\n{text[:500]}",
            "source": f"web_scrape:{preset or 'generic'}",
            "scrape_url": scrape_data.get("url", ""),
        }]

    # 保存认知条目
    saved_files = []
    for cognition in cognitions:
        filepath = save_cognition(cognition)
        saved_files.append(filepath)
        print(f"  ✅ 已保存认知: {cognition['title'][:50]}")

    return saved_files

def main():
    parser = argparse.ArgumentParser(description="凡心引擎认知蒸馏")
    parser.add_argument("--input", type=str, help="处理指定抓取结果文件")
    parser.add_argument("--latest", action="store_true", help="处理最新的抓取结果")
    parser.add_argument("--all", action="store_true", help="处理所有未处理的抓取结果")
    args = parser.parse_args()

    print("=" * 60)
    print("凡心引擎·认知蒸馏")
    print(f"时间: {datetime.now().isoformat()}")
    print("=" * 60)

    processed_log = load_processed_log()

    if args.input:
        # 处理指定文件
        scrape_file = Path(args.input)
        if not scrape_file.exists():
            print(f"[错误] 文件不存在: {scrape_file}")
            return
        saved_files = process_scrape(scrape_file)
        processed_log["processed_files"].append(scrape_file.name)
        processed_log["total_cognitions"] += len(saved_files)

    elif args.latest:
        # 处理最新的抓取结果
        scrape_files = sorted(SCRAPE_DIR.glob("scrape_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
        if not scrape_files:
            print("[信息] 没有找到抓取结果")
            return
        latest = scrape_files[0]
        if latest.name in processed_log["processed_files"]:
            print(f"[信息] 最新抓取结果已处理过: {latest.name}")
            return
        saved_files = process_scrape(latest)
        processed_log["processed_files"].append(latest.name)
        processed_log["total_cognitions"] += len(saved_files)

    elif args.all:
        # 处理所有未处理的抓取结果
        scrape_files = sorted(SCRAPE_DIR.glob("scrape_*.json"), key=lambda x: x.stat().st_mtime)
        unprocessed = [f for f in scrape_files if f.name not in processed_log["processed_files"]]
        if not unprocessed:
            print("[信息] 所有抓取结果都已处理")
            return
        print(f"[信息] 找到 {len(unprocessed)} 个未处理的抓取结果")
        total_saved = 0
        for scrape_file in unprocessed:
            saved_files = process_scrape(scrape_file)
            total_saved += len(saved_files)
            processed_log["processed_files"].append(scrape_file.name)
            time.sleep(1)  # 间隔1秒
        processed_log["total_cognitions"] += total_saved
        print(f"\n[汇总] 共处理 {len(unprocessed)} 个抓取结果，生成 {total_saved} 条认知")

    else:
        # 默认处理最新的
        scrape_files = sorted(SCRAPE_DIR.glob("scrape_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
        if not scrape_files:
            print("[信息] 没有找到抓取结果")
            return
        latest = scrape_files[0]
        if latest.name not in processed_log["processed_files"]:
            saved_files = process_scrape(latest)
            processed_log["processed_files"].append(latest.name)
            processed_log["total_cognitions"] += len(saved_files)
        else:
            print(f"[信息] 最新抓取结果已处理过: {latest.name}")

    # 保存处理日志
    save_processed_log(processed_log)
    print(f"\n[统计] 累计处理抓取结果: {len(processed_log['processed_files'])} 个")
    print(f"[统计] 累计生成认知: {processed_log['total_cognitions']} 条")

if __name__ == "__main__":
    import time
    main()
