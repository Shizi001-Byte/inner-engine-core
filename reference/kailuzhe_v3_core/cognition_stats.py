#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""认知库统计与分类脚本 - 扫描所有认知文件，统计分布和趋势，自动持久化到reports目录"""
import json
import os
import glob
import sys
from datetime import datetime
from collections import Counter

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
认知根目录 = os.path.join(根径, "yin_tai_data", "cognition")
报告目录 = os.path.join(根径, "yin_tai_data", "reports")
os.makedirs(报告目录, exist_ok=True)

print("=" * 60)
print("认知库统计与分类")
print("=" * 60)

# 扫描所有认知文件
认知列表 = []
for 层级 in ["L1", "L2", "L3"]:
    层级目录 = os.path.join(认知根目录, 层级)
    if not os.path.exists(层级目录):
        continue
    for 文件 in glob.glob(os.path.join(层级目录, "*.json")):
        try:
            with open(文件, "r", encoding="utf-8") as f:
                数据 = json.load(f)
            文件名 = os.path.basename(文件)
            # 判断来源
            来源 = "unknown"
            if "gua_dan" in 文件名:
                来源 = "凝丹(gua_dan)"
            elif "guard" in 文件名:
                来源 = "守护(guard)"
            elif "gua_" in 文件名:
                来源 = "八卦(gua)"
            elif 数据.get("source"):
                来源 = 数据.get("source")
            else:
                来源 = "通用(general)"
            
            认知列表.append({
                "文件": 文件名,
                "层级": 层级,
                "来源": 来源,
                "时间": 数据.get("time", 数据.get("timestamp", "")),
                "标题": 数据.get("title", 数据.get("content", ""))[:50],
                "数据": 数据,
            })
        except Exception as e:
            print(f"  解析失败: {os.path.basename(文件)} - {e}")

print(f"\n【认知总量】共 {len(认知列表)} 条认知")

# 层级分布
print(f"\n【层级分布】")
层级计数 = Counter(认知["层级"] for 认知 in 认知列表)
for 层级 in ["L1", "L2", "L3"]:
    计数 = 层级计数.get(层级, 0)
    占比 = 计数 / len(认知列表) * 100 if 认知列表 else 0
    print(f"  {层级}: {计数} 条 ({占比:.1f}%)")

# 来源分布
print(f"\n【来源分布】")
来源计数 = Counter(认知["来源"] for 认知 in 认知列表)
for 来源, 计数 in 来源计数.most_common():
    占比 = 计数 / len(认知列表) * 100 if 认知列表 else 0
    print(f"  {来源}: {计数} 条 ({占比:.1f}%)")

# 时间分布
print(f"\n【时间分布】")
有时间的认知 = [认知 for 认知 in 认知列表 if 认知["时间"]]
if 有时间的认知:
    有时间的认知.sort(key=lambda x: x["时间"])
    最早 = 有时间的认知[0]["时间"][:16]
    最新 = 有时间的认知[-1]["时间"][:16]
    print(f"  最早: {最早}")
    print(f"  最新: {最新}")
    
    # 按小时统计
    print(f"\n  按小时分布（最近10条）:")
    小时计数 = Counter(认知["时间"][:13] for 认知 in 有时间的认知)
    for 小时, 计数 in sorted(小时计数.items())[-10:]:
        print(f"    {小时}: {计数} 条")

# L2/L3认知列表（深度认知）
print(f"\n【深度认知列表（L2/L3）】")
深度认知 = [认知 for 认知 in 认知列表 if 认知["层级"] in ["L2", "L3"]]
深度认知.sort(key=lambda x: x["时间"], reverse=True)
for i, 认知 in enumerate(深度认知[:15], 1):
    时间 = 认知["时间"][:16] if 认知["时间"] else "未知"
    print(f"  {i}. [{认知['层级']}] {时间} - {认知['标题'][:40]}")
if len(深度认知) > 15:
    print(f"  ... 还有 {len(深度认知) - 15} 条深度认知")

# 最新5条认知
print(f"\n【最新5条认知】")
认知列表.sort(key=lambda x: x["时间"], reverse=True)
for i, 认知 in enumerate(认知列表[:5], 1):
    时间 = 认知["时间"][:16] if 认知["时间"] else "未知"
    print(f"  {i}. [{认知['层级']}/{认知['来源']}] {时间} - {认知['标题'][:40]}")

# 认知增长趋势
print(f"\n【认知增长趋势】")
if len(有时间的认知) >= 2:
    总跨度小时 = 0
    try:
        最早时间 = datetime.fromisoformat(有时间的认知[0]["时间"])
        最新时间 = datetime.fromisoformat(有时间的认知[-1]["时间"])
        总跨度小时 = (最新时间 - 最早时间).total_seconds() / 3600
    except:
        pass
    if 总跨度小时 > 0:
        平均每小时 = len(有时间的认知) / 总跨度小时
        print(f"  总跨度: {总跨度小时:.1f} 小时")
        print(f"  平均增速: {平均每小时:.1f} 条/小时")
        print(f"  日均增速: {平均每小时 * 24:.0f} 条/天")

print("\n" + "=" * 60)
print("认知库统计与分类完成")
print("=" * 60)

# 持久化报告到文件
报告内容 = tee.get_content()
报告文件名 = f"cognition_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
报告路径 = os.path.join(报告目录, 报告文件名)
with open(报告路径, "w", encoding="utf-8") as f:
    f.write(报告内容)

# 恢复stdout
sys.stdout = tee.terminal
print(f"\n认知库统计已保存: {报告路径}")
