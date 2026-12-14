#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""丹藏趋势分析脚本 - 扫描所有凝丹文件，统计趋势，自动持久化到reports目录"""
import json
import os
import glob
import sys
from datetime import datetime

class Tee:
    """同时输出到终端和缓冲区"""
    def __init__(self):
        self.terminal = sys.stdout
        self.buffer = []
    def write(self, message):
        self.terminal.write(message)
        self.buffer.append(message)
    def flush(self):
        self.terminal.flush()
    def get_content(self):
        return "".join(self.buffer)

# 重定向stdout到Tee
tee = Tee()
sys.stdout = tee

根径 = os.path.dirname(os.path.abspath(__file__))
丹目录 = os.path.join(根径, "yin_tai_data", "cognition", "L1")
报告目录 = os.path.join(根径, "yin_tai_data", "reports")
os.makedirs(报告目录, exist_ok=True)

print("=" * 60)
print("丹藏趋势分析")
print("=" * 60)

# 扫描所有凝丹文件
丹文件列表 = sorted(glob.glob(os.path.join(丹目录, "*_gua_dan.json")))
print(f"\n【丹藏总量】共 {len(丹文件列表)} 枚丹")

if not 丹文件列表:
    print("丹藏为空，无数据可分析")
    exit(0)

# 解析每枚丹
丹列表 = []
for 文件 in 丹文件列表:
    try:
        with open(文件, "r", encoding="utf-8") as f:
            丹数据 = json.load(f)
        丹列表.append({
            "文件": os.path.basename(文件),
            "时间": 丹数据.get("time", ""),
            "卦位": 丹数据.get("卦位", ""),
            "轮次": 丹数据.get("轮次", 0),
            "总流转": 丹数据.get("总流转次数", 0),
            "内容": 丹数据.get("content", ""),
            "详细信息": 丹数据.get("详细信息", None),
        })
    except Exception as e:
        print(f"  解析失败: {os.path.basename(文件)} - {e}")

print(f"成功解析 {len(丹列表)} 枚丹")

# 时间跨度
if 丹列表:
    最早时间 = 丹列表[0]["时间"]
    最新时间 = 丹列表[-1]["时间"]
    print(f"\n【时间跨度】")
    print(f"  最早: {最早时间}")
    print(f"  最新: {最新时间}")

# 认知数变化趋势
print(f"\n【认知数变化趋势】")
认知数列表 = []
for 丹 in 丹列表:
    详细 = 丹.get("详细信息")
    if 详细 and "气脉" in 详细:
        认知数 = 详细["气脉"].get("认知数", 0)
        认知数列表.append((丹["时间"][:16], 认知数))
    else:
        # 从内容中提取认知数
        内容 = 丹.get("内容", "")
        if "认知数" in 内容:
            try:
                认知数 = int(内容.split("认知数")[1].split("枚")[0])
                认知数列表.append((丹["时间"][:16], 认知数))
            except:
                pass

if 认知数列表:
    print(f"  有认知数记录的丹: {len(认知数列表)} 枚")
    print(f"  最早认知数: {认知数列表[0][1]} 枚 ({认知数列表[0][0]})")
    print(f"  最新认知数: {认知数列表[-1][1]} 枚 ({认知数列表[-1][0]})")
    增长 = 认知数列表[-1][1] - 认知数列表[0][1]
    print(f"  认知数增长: +{增长} 枚")
    # 显示最近5枚的认知数
    print(f"  最近5枚认知数:")
    for 时间, 认知 in 认知数列表[-5:]:
        print(f"    {时间}: {认知} 枚")
else:
    print("  无认知数记录（早期丹无详细信息）")

# 自检完好率
print(f"\n【自检完好率】")
完好数 = 0
有自检记录数 = 0
for 丹 in 丹列表:
    详细 = 丹.get("详细信息")
    if 详细 and "自检" in 详细:
        有自检记录数 += 1
        if 详细["自检"].get("完好", False):
            完好数 += 1

if 有自检记录数 > 0:
    完好率 = 完好数 / 有自检记录数 * 100
    print(f"  有自检记录的丹: {有自检记录数} 枚")
    print(f"  自检完好: {完好数} 枚")
    print(f"  自检完好率: {完好率:.1f}%")
else:
    print("  无自检记录（早期丹无详细信息）")

# 轮次/总流转变化
print(f"\n【八卦流转趋势】")
有轮次记录 = [丹 for 丹 in 丹列表 if 丹.get("轮次", 0) > 0 or 丹.get("总流转", 0) > 0]
if 有轮次记录:
    最新丹 = 有轮次记录[-1]
    print(f"  有轮次记录的丹: {len(有轮次记录)} 枚")
    print(f"  最新轮次: {最新丹['轮次']}")
    print(f"  最新总流转次数: {最新丹['总流转']} 次")
else:
    print("  无轮次记录（凝丹在坎卦时执行，坤卦更新尚未执行）")

# 卦位分布
print(f"\n【凝丹时卦位分布】")
卦位计数 = {}
for 丹 in 丹列表:
    卦位 = 丹.get("卦位", "未知")
    卦位计数[卦位] = 卦位计数.get(卦位, 0) + 1
for 卦位, 计数 in sorted(卦位计数.items()):
    print(f"  {卦位}: {计数} 枚")

# 实质化丹占比
print(f"\n【凝丹实质化统计】")
有详细信息数 = sum(1 for 丹 in 丹列表 if 丹.get("详细信息"))
实质化率 = 有详细信息数 / len(丹列表) * 100 if 丹列表 else 0
print(f"  有详细信息的丹: {有详细信息数} 枚")
print(f"  无详细信息的丹: {len(丹列表) - 有详细信息数} 枚（早期形式化丹）")
print(f"  实质化丹占比: {实质化率:.1f}%")

print("\n" + "=" * 60)
print("丹藏趋势分析完成")
print("=" * 60)

# 持久化报告到文件
报告内容 = tee.get_content()
报告文件名 = f"dan_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
报告路径 = os.path.join(报告目录, 报告文件名)
with open(报告路径, "w", encoding="utf-8") as f:
    f.write(报告内容)

# 恢复stdout
sys.stdout = tee.terminal
print(f"\n丹藏分析已保存: {报告路径}")
