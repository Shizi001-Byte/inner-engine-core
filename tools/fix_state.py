#!/usr/bin/env python3
"""
九转引擎状态修复脚本
修复：1.四象卡死老阳 2.B/C模型被禁用 3.cog权重过低
"""
import json
import shutil
import os
from datetime import datetime

STATE_FILE = "/sandboxdata/workspace/file/engine_v7_2/data/engine_state.json"

def main():
    # 1. 备份
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{STATE_FILE}.bak_{timestamp}"
    shutil.copy2(STATE_FILE, backup)
    print(f"[1/4] 已备份: {backup}")

    # 2. 读取状态
    with open(STATE_FILE, 'r') as f:
        state = json.load(f)

    # 3. 修复四象锁定
    if 'sixiang_target' in state:
        old_target = state['sixiang_target']
        del state['sixiang_target']
        print(f"[2/4] 清除sixiang_target: {old_target} -> (自动转换)")
    else:
        print("[2/4] sixiang_target不存在，跳过")

    # 4. 启用B/C模型
    for eng in ['engine_b', 'engine_c']:
        if eng in state:
            old = state[eng].get('enabled', False)
            state[eng]['enabled'] = True
            state[eng]['_hard_cut'] = False
            print(f"[3/4] {eng}: enabled {old} -> True")
        else:
            print(f"[3/4] {eng}不存在，跳过")

    # 5. 调整cog权重
    if 'task_weights' in state:
        old_cog = state['task_weights'].get('cog', 0.5)
        state['task_weights']['cog'] = 2.0
        print(f"[4/4] cog权重: {old_cog} -> 2.0")
    else:
        print("[4/4] task_weights不存在，跳过")

    # 6. 写回
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

    print("\n=== 修复完成 ===")
    print(f"当前四象: {state.get('sixiang_state', 'N/A')}")
    print(f"engine_a enabled: {state.get('engine_a',{}).get('enabled')}")
    print(f"engine_b enabled: {state.get('engine_b',{}).get('enabled')}")
    print(f"engine_c enabled: {state.get('engine_c',{}).get('enabled')}")
    print(f"cog权重: {state.get('task_weights',{}).get('cog')}")

if __name__ == '__main__':
    main()
