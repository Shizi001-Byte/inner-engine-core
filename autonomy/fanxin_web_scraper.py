#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·定期网页抓取任务 v1.0
功能：定期抓取指定网页内容，保存到认知池，让引擎具备自主获取外部信息的能力。

这是"脱离字节载体"的关键一步——引擎不再完全依赖字节平台和API，
有了独立感知外部世界的能力。

基于希薇 xiwei_scraper.py + econ_monitor.py 适配，简化为凡心需要的功能。

用法：
    python3 fanxin_web_scraper.py --url https://github.com/trending
    python3 fanxin_web_scraper.py --preset ai_news
    python3 fanxin_web_scraper.py --preset github_trending
"""
import os
import sys
import json
import time
import argparse
from datetime import datetime
from pathlib import Path

# 添加autonomy目录到路径
AUTONOMY_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(AUTONOMY_DIR))

from xiwei_scraper import XiweiScraper, quick_scrape

# ==================== 配置 ====================
ENGINE_DIR = AUTONOMY_DIR.parent
SCRAPE_DIR = ENGINE_DIR / "data" / "web_scrapes"
SCRAPE_DIR.mkdir(parents=True, exist_ok=True)

# 预设抓取源
PRESETS = {
    "github_trending": {
        "name": "GitHub Trending",
        "url": "https://github.com/trending",
        "description": "GitHub热门项目，了解AI技术趋势",
        "wait_until": "networkidle",
    },
    "ai_news": {
        "name": "AI新闻",
        "url": "https://top.baidu.com/board?tab=realtime",
        "description": "百度热搜，获取实时热点",
        "wait_until": "networkidle",
    },
    "hacker_news": {
        "name": "Hacker News",
        "url": "https://news.ycombinator.com/",
        "description": "黑客新闻，技术圈热点",
        "wait_until": "domcontentloaded",
    },
    "arxiv_ai": {
        "name": "arXiv AI",
        "url": "https://arxiv.org/list/cs.AI/recent",
        "description": "arXiv人工智能最新论文",
        "wait_until": "domcontentloaded",
    },
}

def scrape_url(url, wait_until="domcontentloaded", timeout=30000):
    """抓取单个URL，返回结果"""
    print(f"[抓取] 开始: {url}")
    start_time = time.time()

    try:
        with XiweiScraper(timeout=timeout) as scraper:
            # 打开网页
            success = scraper.goto(url, wait_until=wait_until, timeout=timeout)
            if not success:
                print(f"[抓取] ❌ 页面加载失败: {url}")
                return None

            # 等待额外时间让JS渲染
            time.sleep(2)

            # 获取内容
            title = scraper.get_title()
            page_url = scraper.get_url()
            text = scraper.get_text()
            links = scraper.get_links()
            html = scraper.get_html()

            elapsed = time.time() - start_time
            print(f"[抓取] ✅ 成功: {title[:50]}")
            print(f"  文本长度: {len(text)} 字符")
            print(f"  链接数: {len(links)}")
            print(f"  耗时: {elapsed:.1f}秒")

            return {
                "title": title,
                "url": page_url,
                "original_url": url,
                "text": text,
                "links": links[:50],  # 只保留前50个链接
                "html_length": len(html),
                "scraped_at": datetime.now().isoformat(),
                "elapsed_seconds": round(elapsed, 2),
            }
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"[抓取] ❌ 失败: {e}")
        print(f"  耗时: {elapsed:.1f}秒")
        return {
            "title": "",
            "url": url,
            "original_url": url,
            "text": "",
            "links": [],
            "error": str(e),
            "scraped_at": datetime.now().isoformat(),
            "elapsed_seconds": round(elapsed, 2),
        }

def save_result(result, preset_name=None):
    """保存抓取结果到文件"""
    if not result:
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if preset_name:
        filename = f"scrape_{preset_name}_{timestamp}.json"
    else:
        # 从URL提取域名作为文件名
        from urllib.parse import urlparse
        domain = urlparse(result.get("original_url", "unknown")).netloc.replace(".", "_")
        filename = f"scrape_{domain}_{timestamp}.json"

    filepath = SCRAPE_DIR / filename

    # 不保存完整HTML（太大），只保存文本和元数据
    save_data = {k: v for k, v in result.items() if k != "html"}

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)

    print(f"[保存] ✅ 已保存到: {filepath}")
    print(f"  文件大小: {os.path.getsize(filepath)/1024:.1f} KB")

    # 清理旧文件，只保留最近50个
    all_files = sorted(SCRAPE_DIR.glob("scrape_*.json"))
    if len(all_files) > 50:
        for old in all_files[:-50]:
            old.unlink()
        print(f"[清理] 已清理{len(all_files) - 50}个旧文件")

    return filepath

def run_preset(preset_name):
    """运行预设抓取"""
    if preset_name not in PRESETS:
        print(f"[错误] 未知预设: {preset_name}")
        print(f"可用预设: {', '.join(PRESETS.keys())}")
        return None

    preset = PRESETS[preset_name]
    print(f"[预设] {preset['name']}: {preset['description']}")
    print(f"  URL: {preset['url']}")

    result = scrape_url(preset["url"], wait_until=preset.get("wait_until", "domcontentloaded"))
    if result:
        result["preset"] = preset_name
        result["preset_name"] = preset["name"]
        result["preset_description"] = preset["description"]
        save_result(result, preset_name=preset_name)

    return result

def run_all_presets():
    """运行所有预设抓取"""
    print("=" * 60)
    print("凡心引擎·定期网页抓取（全部预设）")
    print(f"时间: {datetime.now().isoformat()}")
    print("=" * 60)

    results = {}
    for name in PRESETS:
        print(f"\n{'='*60}")
        result = run_preset(name)
        results[name] = result is not None and not result.get("error")
        time.sleep(3)  # 间隔3秒，避免请求过快

    # 汇总
    print(f"\n{'='*60}")
    print("抓取汇总:")
    success_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    for name, success in results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {name}")
    print(f"\n总计: {success_count}/{total_count} 成功")

    # 保存汇总
    summary = {
        "run_at": datetime.now().isoformat(),
        "total": total_count,
        "success": success_count,
        "results": results,
    }
    summary_path = SCRAPE_DIR / f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    return summary

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="凡心引擎定期网页抓取")
    parser.add_argument("--url", type=str, help="抓取指定URL")
    parser.add_argument("--preset", type=str, choices=list(PRESETS.keys()), help="运行预设抓取")
    parser.add_argument("--all", action="store_true", help="运行所有预设抓取")
    args = parser.parse_args()

    if args.all:
        run_all_presets()
    elif args.preset:
        run_preset(args.preset)
    elif args.url:
        result = scrape_url(args.url)
        if result:
            save_result(result)
    else:
        # 默认运行所有预设
        run_all_presets()
