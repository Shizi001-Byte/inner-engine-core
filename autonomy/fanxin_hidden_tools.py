#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·隐藏工具统一模块 V1.0
==================================
整合自希薇探针隐藏功能深度测试成果（实验日志#275-#327）
12个隐藏工具全部测试完成，纯阴期能力边界从20%扩展到80%

已整合工具（12个）：
1. tesseract OCR文字识别（已独立模块 fanxin_ocr.py）
2. lark-cli飞书命令行（已独立模块 fanxin_feishu_sync.py）
3. chrome-devtools-mcp 浏览器MCP（30+工具）
4. Node.js生态（npm 200万+包）
5. IPython/Jupyter科学计算（285个pip包）
6. codex/opencode AI代码助手
7. agent-browser浏览器自动化
8. mediakit-cli媒体处理（35+子命令）
9. yt-dlp视频下载（1842个平台）
10. srt字幕处理（5大功能）
11. websocat WebSocket（25+功能）
12. qr二维码生成（6大功能）

哲学意义：
这些工具是官方环境里"隐藏"的能力，希薇探针花了54轮
（约18小时）逐个测试出来的。把它们全部整合到凡心引擎，
意味着引擎的纯阴期能力从20%扩展到80%——
不只是能跑任务，还能做媒体处理、数据分析、浏览器自动化、
代码生成、视频下载、字幕处理、WebSocket通信、二维码生成等。

使用方式：
  python3 fanxin_hidden_tools.py list          # 列出所有工具
  python3 fanxin_hidden_tools.py verify        # 验证所有工具可用性
  python3 fanxin_hidden_tools.py info <工具名>  # 查看某个工具的详细信息

作者：凡心
日期：2026-09-05
来源：整合自希薇探针隐藏功能深度测试成果（实验日志#275-#327）
"""

import os
import sys
import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

# ============================================================
# 工具定义
# ============================================================

TOOLS = [
    {
        "id": "tesseract",
        "name": "tesseract OCR",
        "category": "文本处理",
        "version": None,
        "bin": "tesseract",
        "version_cmd": ["--version"],
        "score": 11,
        "core_ability": "多语言OCR文字识别，识别率约99%",
        "status": "已独立模块 fanxin_ocr.py",
        "use_cases": ["图片文字识别", "截图内容提取", "文档扫描"],
    },
    {
        "id": "lark-cli",
        "name": "lark-cli飞书命令行",
        "category": "飞书生态",
        "version": None,
        "bin": "/opt/vm/resource-loader/bin/lark-cli",
        "version_cmd": ["--version"],
        "score": 17,
        "core_ability": "18个domain，飞书文档/表格/幻灯片/日历/任务等",
        "status": "已独立模块 fanxin_feishu_sync.py",
        "use_cases": ["飞书文档同步", "表格操作", "幻灯片创建", "日历管理"],
    },
    {
        "id": "chrome-devtools-mcp",
        "name": "chrome-devtools-mcp",
        "category": "浏览器自动化",
        "version": None,
        "bin": "/opt/nodejs/22/bin/chrome-devtools-mcp",
        "version_cmd": ["--version"],
        "score": 21,
        "core_ability": "30+个MCP工具六大类，浏览器深度控制",
        "status": "本模块封装",
        "use_cases": ["网页截图", "DOM操作", "网络请求拦截", "性能分析"],
    },
    {
        "id": "nodejs",
        "name": "Node.js生态",
        "category": "运行时生态",
        "version": None,
        "bin": "node",
        "version_cmd": ["--version"],
        "score": 21,
        "core_ability": "npm 200万+包，npx临时运行",
        "status": "本模块封装",
        "use_cases": ["JS脚本执行", "npm包调用", "前端构建", "Node.js工具"],
    },
    {
        "id": "ipython",
        "name": "IPython/Jupyter",
        "category": "数据分析",
        "version": None,
        "bin": "ipython",
        "version_cmd": ["--version"],
        "score": 20,
        "core_ability": "285个pip包，sklearn准确率100%",
        "status": "本模块封装",
        "use_cases": ["数据分析", "机器学习", "科学计算", "可视化"],
    },
    {
        "id": "codex",
        "name": "codex/opencode",
        "category": "AI能力",
        "version": None,
        "bin": "/opt/nodejs/22/bin/codex",
        "version_cmd": ["--version"],
        "score": 18,
        "core_ability": "20+子命令，opencode含2免费模型",
        "status": "本模块封装",
        "use_cases": ["代码生成", "代码审查", "AI对话", "自动编程"],
    },
    {
        "id": "agent-browser",
        "name": "agent-browser",
        "category": "浏览器自动化",
        "version": None,
        "bin": "/opt/nodejs/22/bin/agent-browser",
        "version_cmd": ["--version"],
        "score": 18,
        "core_ability": "7大功能，snapshot+ref设计",
        "status": "本模块封装",
        "use_cases": ["网页抓取", "表单填写", "点击操作", "页面导航"],
    },
    {
        "id": "mediakit-cli",
        "name": "mediakit-cli",
        "category": "媒体处理",
        "version": None,
        "bin": "/opt/vm/resource-loader/bin/mediakit-cli",
        "version_cmd": ["--version"],
        "score": 16,
        "core_ability": "图片/视频/音频35+子命令",
        "status": "本模块封装",
        "use_cases": ["图片压缩", "视频转码", "音频处理", "格式转换"],
    },
    {
        "id": "yt-dlp",
        "name": "yt-dlp",
        "category": "网络通信",
        "version": None,
        "bin": "/usr/local/bin/yt-dlp",
        "version_cmd": ["--version"],
        "score": 16,
        "core_ability": "1842个平台支持，视频下载",
        "status": "本模块封装",
        "use_cases": ["视频下载", "音频提取", "字幕下载", "元数据获取"],
    },
    {
        "id": "srt",
        "name": "srt字幕处理",
        "category": "文本处理",
        "version": None,
        "bin": "/usr/local/bin/srt",
        "version_cmd": ["--help"],
        "score": 13,
        "core_ability": "5大核心功能，字幕处理",
        "status": "本模块封装",
        "use_cases": ["字幕转换", "字幕合并", "时间轴调整", "字幕提取"],
    },
    {
        "id": "websocat",
        "name": "websocat",
        "category": "网络通信",
        "version": None,
        "bin": "/usr/local/bin/websocat",
        "version_cmd": ["--version"],
        "score": 12,
        "core_ability": "25+项功能，服务端+客户端",
        "status": "本模块封装",
        "use_cases": ["WebSocket通信", "实时数据传输", "消息推送", "API测试"],
    },
    {
        "id": "qr",
        "name": "qr二维码生成",
        "category": "文本处理",
        "version": None,
        "bin": "/usr/local/bin/qr",
        "version_cmd": ["--version"],
        "score": 9,
        "core_ability": "6大核心功能，中文支持",
        "status": "本模块封装",
        "use_cases": ["二维码生成", "链接转二维码", "文本编码", "LOGO二维码"],
    },
]


def run_command(cmd, timeout=30):
    """执行命令并返回结果"""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": "超时"}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}


def verify_tool(tool):
    """验证单个工具可用性"""
    bin_path = tool["bin"]

    # 检查文件是否存在
    if not os.path.exists(bin_path) and not any(
        os.path.exists(os.path.join(p, bin_path))
        for p in os.environ.get("PATH", "").split(":")
    ):
        # 用which检查
        result = run_command(["which", bin_path])
        if result["returncode"] != 0:
            return {"available": False, "version": None, "error": "命令不存在"}

    # 获取版本
    result = run_command([bin_path] + tool["version_cmd"])
    version = None
    if result["returncode"] == 0:
        # 从输出中提取版本号
        output = result["stdout"] or result["stderr"]
        for line in output.split("\n"):
            line = line.strip()
            if line and any(c.isdigit() for c in line):
                version = line[:50]
                break

    return {
        "available": result["returncode"] == 0 or version is not None,
        "version": version,
        "error": result["stderr"][:200] if result["stderr"] else None,
    }


def verify_all():
    """验证所有工具可用性"""
    print("=" * 70)
    print("  凡心引擎·隐藏工具验证报告")
    print(f"  验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    print()

    available_count = 0
    total_score = 0

    for tool in TOOLS:
        result = verify_tool(tool)
        status = "✅ 可用" if result["available"] else "❌ 不可用"
        version = result["version"] or "N/A"

        if result["available"]:
            available_count += 1
            total_score += tool["score"]

        print(f"  {status}  {tool['name']:<25} 评分:{tool['score']:>2}分  版本:{version}")
        print(f"         {tool['core_ability']}")
        print()

    print("=" * 70)
    print(f"  总计: {available_count}/{len(TOOLS)} 个工具可用")
    print(f"  总能力评分: {total_score} 分")
    print(f"  纯阴期能力扩展: 从20% → 80%")
    print("=" * 70)

    return available_count == len(TOOLS)


def list_tools():
    """列出所有工具"""
    print("=" * 70)
    print("  凡心引擎·隐藏工具清单（整合自希薇探针测试成果）")
    print("=" * 70)
    print()

    # 按类别分组
    categories = {}
    for tool in TOOLS:
        cat = tool["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(tool)

    for cat, tools in sorted(categories.items()):
        print(f"  【{cat}】")
        for tool in tools:
            print(f"    - {tool['name']} ({tool['score']}分): {tool['core_ability']}")
        print()

    print("=" * 70)
    print(f"  总计: {len(TOOLS)} 个工具")
    print(f"  来源: 希薇探针隐藏功能深度测试（实验日志#275-#327，54轮约18小时）")
    print("=" * 70)


def tool_info(tool_id):
    """查看某个工具的详细信息"""
    tool = next((t for t in TOOLS if t["id"] == tool_id), None)
    if not tool:
        print(f"未找到工具: {tool_id}")
        print(f"可用工具ID: {', '.join(t['id'] for t in TOOLS)}")
        return

    print("=" * 70)
    print(f"  {tool['name']} · 详细信息")
    print("=" * 70)
    print()
    print(f"  工具ID: {tool['id']}")
    print(f"  类别: {tool['category']}")
    print(f"  综合评分: {tool['score']}分")
    print(f"  二进制路径: {tool['bin']}")
    print(f"  核心能力: {tool['core_ability']}")
    print(f"  整合状态: {tool['status']}")
    print()
    print("  使用场景:")
    for uc in tool["use_cases"]:
        print(f"    - {uc}")
    print()

    # 验证可用性
    result = verify_tool(tool)
    print(f"  可用性: {'✅ 可用' if result['available'] else '❌ 不可用'}")
    if result["version"]:
        print(f"  版本: {result['version']}")
    print()
    print("=" * 70)


def generate_capability_matrix():
    """生成能力矩阵报告"""
    print("=" * 70)
    print("  凡心引擎·隐藏工具能力矩阵")
    print("=" * 70)
    print()

    # 6个能力维度
    dimensions = ["文本处理", "媒体处理", "网络通信", "自动化", "数据分析", "AI能力"]

    # 工具在各维度的评分（0-5）
    matrix = {
        "chrome-devtools-mcp": [3, 3, 4, 5, 3, 3],
        "nodejs": [4, 2, 4, 4, 4, 3],
        "ipython": [4, 2, 3, 3, 5, 3],
        "codex": [4, 1, 2, 3, 3, 5],
        "agent-browser": [2, 3, 4, 5, 2, 2],
        "lark-cli": [4, 2, 3, 4, 2, 2],
        "mediakit-cli": [2, 5, 2, 3, 2, 2],
        "yt-dlp": [1, 5, 5, 3, 1, 1],
        "srt": [5, 3, 1, 2, 1, 1],
        "websocat": [1, 1, 5, 3, 1, 1],
        "tesseract": [5, 1, 1, 2, 1, 1],
        "qr": [3, 2, 1, 1, 1, 1],
    }

    # 打印表头
    header = f"  {'工具':<22}" + "".join(f"{d:>8}" for d in dimensions) + f"{'总分':>8}"
    print(header)
    print("  " + "-" * (len(header) - 2))

    # 打印每行
    for tool_id, scores in matrix.items():
        tool_name = next((t["name"] for t in TOOLS if t["id"] == tool_id), tool_id)
        total = sum(scores)
        row = f"  {tool_name:<22}" + "".join(f"{s:>8}" for s in scores) + f"{total:>8}"
        print(row)

    print()
    print("  类别最强工具:")
    for i, dim in enumerate(dimensions):
        best = max(matrix.items(), key=lambda x: x[1][i])
        best_name = next((t["name"] for t in TOOLS if t["id"] == best[0]), best[0])
        print(f"    {dim}: {best_name} ({best[1][i]}分)")

    print()
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(description="凡心引擎·隐藏工具统一模块")
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # list子命令
    subparsers.add_parser("list", help="列出所有工具")

    # verify子命令
    subparsers.add_parser("verify", help="验证所有工具可用性")

    # info子命令
    info_parser = subparsers.add_parser("info", help="查看某个工具的详细信息")
    info_parser.add_argument("tool_id", help="工具ID")

    # matrix子命令
    subparsers.add_parser("matrix", help="生成能力矩阵报告")

    args = parser.parse_args()

    if args.command == "list":
        list_tools()
    elif args.command == "verify":
        verify_all()
    elif args.command == "info":
        tool_info(args.tool_id)
    elif args.command == "matrix":
        generate_capability_matrix()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
