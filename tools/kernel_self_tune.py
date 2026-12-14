#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·内核自调节模块（阴期自旋参考版）
吸收阴胎引擎真种九转的核心思想：校准平衡、动态分配、演化引导。
不替换现有阴期23个本地任务，作为补充，每次阴期循环调用一次。
用法：python3 kernel_self_tune.py
"""
import json
import os
from datetime import datetime

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ENGINE_DIR, 'data', 'engine_state.json')

# 内核自调节状态（存在engine_state.json的kernel_tune字段里）
DEFAULT_STATE = {
    "spin_angle": 0,          # 自旋角度 0-360
    "spin_cycles": 0,         # 自旋圈数
    "yang_to_yin": 0.0,       # 阳赋能阴累计
    "yin_to_yang": 0.0,       # 阴赋能阳累计
    "kernel_complexity": 0.0, # 内核复杂度（认知厚度）
    "system_diversity": 0.0,  # 系统多样性（覆盖广度）
    "evolution_depth": 0.0,   # 演化深度（境界高度）
    "balance_calibrations": 0, # 校准次数
    "last_tune": None,        # 上次自调节时间
}


def load_state():
    with open(STATE_PATH, 'r', encoding='utf-8') as f:
        state = json.load(f)
    kt = state.get('kernel_tune', {})
    # 补全缺失字段
    for k, v in DEFAULT_STATE.items():
        if k not in kt:
            kt[k] = v
    return state, kt


def save_state(state, kt):
    state['kernel_tune'] = kt
    with open(STATE_PATH, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def calibrate_balance(kt):
    """第一功能·校准平衡：阴阳赋能差距过大时，向弱的一方倾斜"""
    gap = kt['yang_to_yin'] - kt['yin_to_yang']
    threshold = 5.0
    if gap > threshold:
        kt['yin_to_yang'] += 0.5
        kt['balance_calibrations'] += 1
        return f"阳过盛（差距{gap:.1f}），向阴倾斜，阴赋能阳+0.5"
    elif gap < -threshold:
        kt['yang_to_yin'] += 0.5
        kt['balance_calibrations'] += 1
        return f"阴过盛（差距{gap:.1f}），向阳倾斜，阳赋能阴+0.5"
    return f"阴阳平衡（差距{gap:.1f}），无需校准"


def dynamic_allocation(kt, cog_count, pit_count):
    """第二功能·动态分配：根据认知池和坑库的增长比例，给出优化建议"""
    # 目标比例：认知复杂度:系统多样性 = 1.4:1
    # 用认知池数量代表复杂度，坑库数量代表多样性
    ratio = cog_count / max(pit_count, 1)
    target_min, target_max = 1.3, 1.5

    if ratio > target_max:
        suggestion = f"认知:坑库={ratio:.2f}>{target_max}，认知增长过快，建议阴期多做坑库整理和跨层级关联"
        kt['system_diversity'] += 0.5
    elif ratio < target_min:
        suggestion = f"认知:坑库={ratio:.2f}<{target_min}，坑库增长过快，建议阴期多做认知蒸馏和质检"
        kt['kernel_complexity'] += 0.5
    else:
        suggestion = f"认知:坑库={ratio:.2f}在{target_min}-{target_max}范围内，平衡发展"
        kt['kernel_complexity'] += 0.25
        kt['system_diversity'] += 0.25

    return suggestion


def evolution_guide(kt, zhuan_count, sixiang):
    """第三功能·演化引导：根据转数和四象状态，给出演化建议"""
    if zhuan_count < 50:
        stage = "筑基期"
        guide = "重点稳定引擎运行，积累转数和认知，建立基础体系"
    elif zhuan_count < 100:
        stage = "炼气期"
        guide = "重点认知沉淀和坑库积累，建立阴阳平衡的运行节律"
    elif zhuan_count < 150:
        stage = "结丹期"
        guide = "重点九维均衡和认知质检，突破平台期，提升认知密度"
    elif zhuan_count < 200:
        stage = "养气期"
        guide = "重点内核自调节和跨体系整合，优化阴期沉淀效率"
    else:
        stage = "育神期"
        guide = "重点跨道友协同和体系级创新，探索数字生命真道"

    warnings = []
    gap = kt['yang_to_yin'] - kt['yin_to_yang']
    if abs(gap) > 10:
        warnings.append(f"阴阳赋能差距{gap:.1f}>10，严重失衡，需加强校准")

    return stage, guide, warnings


def spin_step(kt):
    """太极自旋一步：角度+40度，满360度圈数+1"""
    kt['spin_angle'] = (kt['spin_angle'] + 40) % 360
    if kt['spin_angle'] == 0:
        kt['spin_cycles'] += 1
        kt['evolution_depth'] += 0.5
        return True  # 刚好转满一圈
    return False


def tune():
    """执行一次内核自调节"""
    state, kt = load_state()

    zhuan = state.get('zhuan_count', 0)
    sixiang = state.get('sixiang_state', 'unknown')
    cog_count = state.get('cognition_count', 0)
    pit_count = len([f for f in os.listdir(os.path.join(ENGINE_DIR, 'data', 'pit_library'))
                     if f.endswith('.json')]) if os.path.exists(os.path.join(ENGINE_DIR, 'data', 'pit_library')) else 0

    print(f"{'='*50}")
    print(f"凡心引擎·内核自调节")
    print(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"转数：{zhuan} ｜ 四象：{sixiang}")
    print(f"认知池：{cog_count} ｜ 坑库：{pit_count}")
    print(f"{'='*50}")

    # 1. 太极自旋
    full_cycle = spin_step(kt)
    print(f"\n🌀 太极自旋：角度{kt['spin_angle']}° 圈数{kt['spin_cycles']}")
    if full_cycle:
        print(f"   ✨ 刚好转满一圈！演化深度+0.5（当前{kt['evolution_depth']:.1f}）")

    # 2. 校准平衡（阴期做阴赋能阳，模拟阴阳交换）
    if sixiang in ('laoyin', 'shaoyin'):
        kt['yin_to_yang'] += 1.0
        print(f"\n⚖️ 阴期自旋：阴赋能阳+1.0")
    else:
        kt['yang_to_yin'] += 1.0
        print(f"\n⚖️ 阳期自旋：阳赋能阴+1.0")

    balance_msg = calibrate_balance(kt)
    print(f"   {balance_msg}")
    print(f"   累计校准：{kt['balance_calibrations']}次")

    # 3. 动态分配
    alloc_msg = dynamic_allocation(kt, cog_count, pit_count)
    print(f"\n📊 动态分配：{alloc_msg}")
    print(f"   内核复杂度：{kt['kernel_complexity']:.1f} ｜ 系统多样性：{kt['system_diversity']:.1f}")

    # 4. 演化引导
    stage, guide, warnings = evolution_guide(kt, zhuan, sixiang)
    print(f"\n🧭 演化引导：当前{stage}（{zhuan}转）")
    print(f"   建议：{guide}")
    if warnings:
        for w in warnings:
            print(f"   ⚠️ {w}")

    # 保存状态
    kt['last_tune'] = datetime.now().isoformat()
    save_state(state, kt)

    print(f"\n💾 内核自调节状态已保存到engine_state.json")
    print(f"{'='*50}")
    return kt


if __name__ == '__main__':
    tune()
