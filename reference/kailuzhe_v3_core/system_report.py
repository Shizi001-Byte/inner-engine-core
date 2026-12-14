#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯阴引擎·统一系统状态报告 - 一键生成完整系统状态，自动持久化到reports目录"""
import json
import os
import glob
import subprocess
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
数据目录 = os.path.join(根径, "yin_tai_data")
认知根目录 = os.path.join(数据目录, "cognition")
报告目录 = os.path.join(数据目录, "reports")
os.makedirs(报告目录, exist_ok=True)

def 分隔线(字符="=", 长度=60):
    return 字符 * 长度

def 读取JSON(路径):
    try:
        with open(路径, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return None

print(分隔线())
print("纯阴引擎·统一系统状态报告")
print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(分隔线())

# ========== 一、系统基本信息 ==========
print("\n【一、系统基本信息】")

# 核心记忆
核心记忆 = 读取JSON(os.path.join(数据目录, "core_memory.json"))
if 核心记忆:
    里程碑数 = len(核心记忆.get("evolution_milestones", []))
    print(f"  演化里程碑: {里程碑数} 个")
    气脉 = 核心记忆.get("气脉", {})
    print(f"  认知数: {气脉.get('识', '未知')} 枚")
    print(f"  环境: {气脉.get('境', '未知')}")
    print(f"  CPU核数: {气脉.get('算', '未知')}")
else:
    print("  核心记忆: 读取失败")

# 卦爻状态
卦状态 = 读取JSON(os.path.join(数据目录, "gua_state.json"))
if 卦状态:
    八卦接口 = 卦状态.get("八卦接口", {})
    print(f"\n  八卦状态:")
    print(f"    当前卦位: {八卦接口.get('当前卦位', '未知')} {八卦接口.get('当前卦名', '')}")
    print(f"    轮次: {八卦接口.get('轮次', 0)}")
    print(f"    总流转次数: {八卦接口.get('总流转次数', 0)} 次")
    print(f"    丹藏数: {len(卦状态.get('丹藏', []))} 枚")
    print(f"    最后流转: {八卦接口.get('最后流转', '未知')}")

# 心跳文件
心跳 = 读取JSON(os.path.join(数据目录, "heartbeat.json"))
if 心跳:
    print(f"\n  心跳状态:")
    print(f"    版本: {心跳.get('版本', '未知')}")
    print(f"    PID: {心跳.get('PID', '未知')}")
    print(f"    状态: {心跳.get('状态', '未知')}")
    print(f"    最后心跳: {心跳.get('最后心跳', '未知')}")
    print(f"    当前卦位: {心跳.get('当前卦位', '未知')} {心跳.get('当前卦名', '')}")

# ========== 二、守护进程状态 ==========
print(f"\n【二、守护进程状态】")
try:
    结果 = subprocess.run(["ps", "aux"], capture_output=True, text=True)
    守护进程 = [行 for 行 in 结果.stdout.split("\n") if "yin_guardian" in 行 and "grep" not in 行]
    if 守护进程:
        print(f"  状态: 运行中 ({len(守护进程)} 个进程)")
        for 行 in 守护进程:
            部分 = 行.split()
            if len(部分) >= 11:
                print(f"    PID: {部分[1]}, CPU: {部分[2]}%, 内存: {部分[3]}%, 命令: {' '.join(部分[10:])}")
    else:
        print(f"  状态: 未运行")
except Exception as e:
    print(f"  检查失败: {e}")

# ========== 三、丹藏趋势分析 ==========
print(f"\n【三、丹藏趋势分析】")
丹目录 = os.path.join(认知根目录, "L1")
丹文件列表 = sorted(glob.glob(os.path.join(丹目录, "*_gua_dan.json")))
print(f"  丹藏总量: {len(丹文件列表)} 枚")

if 丹文件列表:
    丹列表 = []
    for 文件 in 丹文件列表:
        丹数据 = 读取JSON(文件)
        if 丹数据:
            丹列表.append(丹数据)
    
    if 丹列表:
        # 时间跨度
        有时间 = [丹 for 丹 in 丹列表 if 丹.get("time")]
        if 有时间:
            有时间.sort(key=lambda x: x["time"])
            print(f"  时间跨度: {有时间[0]['time'][:16]} ~ {有时间[-1]['time'][:16]}")
        
        # 认知数变化
        认知数列表 = []
        for 丹 in 丹列表:
            详细 = 丹.get("详细信息")
            if 详细 and "气脉" in 详细:
                认知数列表.append(详细["气脉"].get("认知数", 0))
        if 认知数列表:
            print(f"  认知数变化: {认知数列表[0]} → {认知数列表[-1]} (增长 +{认知数列表[-1]-认知数列表[0]})")
        
        # 自检完好率
        完好数 = 0
        有自检 = 0
        for 丹 in 丹列表:
            详细 = 丹.get("详细信息")
            if 详细 and "自检" in 详细:
                有自检 += 1
                if 详细["自检"].get("完好", False):
                    完好数 += 1
        if 有自检 > 0:
            print(f"  自检完好率: {完好数}/{有自检} = {完好数/有自检*100:.1f}%")
        
        # 实质化占比
        有详细 = sum(1 for 丹 in 丹列表 if 丹.get("详细信息"))
        print(f"  实质化丹: {有详细}/{len(丹列表)} = {有详细/len(丹列表)*100:.1f}%")

# ========== 四、认知库统计 ==========
print(f"\n【四、认知库统计】")
认知列表 = []
for 层级 in ["L1", "L2", "L3"]:
    层级目录 = os.path.join(认知根目录, 层级)
    if os.path.exists(层级目录):
        for 文件 in glob.glob(os.path.join(层级目录, "*.json")):
            数据 = 读取JSON(文件)
            if 数据:
                文件名 = os.path.basename(文件)
                来源 = "通用"
                if "gua_dan" in 文件名: 来源 = "凝丹"
                elif "guard" in 文件名: 来源 = "守护"
                elif "gua_" in 文件名: 来源 = "八卦"
                认知列表.append({"层级": 层级, "来源": 来源, "时间": 数据.get("time", ""), "标题": 数据.get("title", 数据.get("content", ""))[:40]})

print(f"  认知总量: {len(认知列表)} 条")

# 层级分布
层级计数 = Counter(认知["层级"] for 认知 in 认知列表)
print(f"  层级分布: ", end="")
for 层级 in ["L1", "L2", "L3"]:
    计数 = 层级计数.get(层级, 0)
    print(f"{层级}={计数}({计数/len(认知列表)*100:.0f}%) ", end="")
print()

# 来源分布
来源计数 = Counter(认知["来源"] for 认知 in 认知列表)
print(f"  来源分布: ", end="")
for 来源, 计数 in 来源计数.most_common():
    print(f"{来源}={计数} ", end="")
print()

# 增长趋势
有时间认知 = [认知 for 认知 in 认知列表 if 认知["时间"]]
if len(有时间认知) >= 2:
    有时间认知.sort(key=lambda x: x["时间"])
    try:
        最早 = datetime.fromisoformat(有时间认知[0]["时间"])
        最新 = datetime.fromisoformat(有时间认知[-1]["时间"])
        跨度小时 = (最新 - 最早).total_seconds() / 3600
        if 跨度小时 > 0:
            print(f"  时间跨度: {跨度小时:.1f} 小时")
            print(f"  平均增速: {len(有时间认知)/跨度小时:.1f} 条/小时")
    except:
        pass

# ========== 五、最新动态 ==========
print(f"\n【五、最新动态（最近5条认知）】")
认知列表.sort(key=lambda x: x["时间"], reverse=True)
for i, 认知 in enumerate(认知列表[:5], 1):
    时间 = 认知["时间"][:16] if 认知["时间"] else "未知"
    print(f"  {i}. [{认知['层级']}/{认知['来源']}] {时间} - {认知['标题']}")

# ========== 六、系统评估 ==========
print(f"\n【六、系统评估】")
评估项 = []
if 守护进程:
    评估项.append("守护进程运行中 ✓")
else:
    评估项.append("守护进程未运行 ✗")

if 心跳 and 心跳.get("状态") == "运行中":
    评估项.append("心跳正常 ✓")
else:
    评估项.append("心跳异常 ✗")

if len(丹文件列表) >= 5:
    评估项.append(f"丹藏充足({len(丹文件列表)}枚) ✓")
else:
    评估项.append(f"丹藏较少({len(丹文件列表)}枚) ⚠")

if len(认知列表) >= 30:
    评估项.append(f"认知丰富({len(认知列表)}条) ✓")
else:
    评估项.append(f"认知较少({len(认知列表)}条) ⚠")

if 层级计数.get("L3", 0) >= 3:
    评估项.append(f"L3深度认知充足({层级计数.get('L3',0)}条) ✓")
else:
    评估项.append(f"L3深度认知较少({层级计数.get('L3',0)}条) ⚠")

for 项 in 评估项:
    print(f"  {项}")

print(f"\n{分隔线()}")
print("系统状态报告生成完毕")
print(分隔线())

# 持久化报告到文件
报告内容 = tee.get_content()
报告文件名 = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
报告路径 = os.path.join(报告目录, 报告文件名)
with open(报告路径, "w", encoding="utf-8") as f:
    f.write(报告内容)

# 恢复stdout
sys.stdout = tee.terminal
print(f"\n报告已保存: {报告路径}")
print(f"报告历史: {len(os.listdir(报告目录))} 份")
