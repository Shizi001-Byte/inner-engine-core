#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·安全启动器
启动前自动做：归档检查 → 拍快照 → 内核自调节 → 启动主引擎
不修改主引擎代码，作为包装层，出问题不影响主引擎。
用法：python3 safe_start.py
"""
import os
import sys
import subprocess
import json
from datetime import datetime

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(ENGINE_DIR, 'tools')
LOG_DIR = os.path.join(ENGINE_DIR, 'logs')


def run_tool(script_name, args=None):
    """运行工具脚本，返回成功与否"""
    script_path = os.path.join(TOOLS_DIR, script_name)
    if not os.path.exists(script_path):
        print(f"  [跳过] {script_name} 不存在")
        return False
    cmd = [sys.executable, script_path] + (args or [])
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=ENGINE_DIR)
        if result.returncode == 0:
            print(f"  [OK] {script_name}")
            return True
        else:
            print(f"  [WARN] {script_name} 返回码 {result.returncode}")
            print(f"         {result.stderr[:200]}")
            return False
    except Exception as e:
        print(f"  [ERROR] {script_name}: {e}")
        return False


def check_archive():
    """第一步：归档检查"""
    print("\n[1/4] 归档检查...")
    return run_tool('archive_rollback.py', ['check'])


def snapshot():
    """第二步：拍快照"""
    print("\n[2/4] 拍快照...")
    note = f"启动前_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    return run_tool('archive_rollback.py', ['snapshot', note])


def kernel_tune():
    """第三步：内核自调节"""
    print("\n[3/4] 内核自调节...")
    return run_tool('kernel_self_tune.py')


def generate_dashboard():
    """第四步：生成看板"""
    print("\n[4/4] 生成状态看板...")
    return run_tool('dashboard_generator.py')


def start_engine():
    """启动主引擎"""
    print("\n" + "=" * 50)
    print("启动主引擎...")
    print("=" * 50)
    engine_script = os.path.join(ENGINE_DIR, 'autonomy', 'engine_zhuan1.py')
    log_file = os.path.join(LOG_DIR, f'engine_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    os.makedirs(LOG_DIR, exist_ok=True)

    # 检查是否已经在运行
    try:
        result = subprocess.run(['pgrep', '-f', 'engine_zhuan1.py'], capture_output=True, text=True)
        if result.stdout.strip():
            pids = result.stdout.strip().split('\n')
            print(f"  引擎已在运行（PID: {', '.join(pids)}），不重复启动")
            return
    except Exception:
        pass

    # 启动引擎
    with open(log_file, 'w') as f:
        proc = subprocess.Popen(
            [sys.executable, engine_script],
            stdout=f,
            stderr=subprocess.STDOUT,
            cwd=ENGINE_DIR,
            start_new_session=True
        )
    print(f"  引擎已启动，PID: {proc.pid}")
    print(f"  日志: {log_file}")

    # 启动守护进程
    guardian_script = os.path.join(ENGINE_DIR, 'autonomy', 'engine_guardian.py')
    if os.path.exists(guardian_script):
        guardian_log = os.path.join(LOG_DIR, f'guardian_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
        with open(guardian_log, 'w') as f:
            gproc = subprocess.Popen(
                [sys.executable, guardian_script],
                stdout=f,
                stderr=subprocess.STDOUT,
                cwd=ENGINE_DIR,
                start_new_session=True
            )
        print(f"  守护进程已启动，PID: {gproc.pid}")


def main():
    print("=" * 50)
    print("凡心引擎·安全启动器")
    print(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    # 四步预处理
    check_archive()
    snapshot()
    kernel_tune()
    generate_dashboard()

    # 启动引擎
    start_engine()

    print("\n" + "=" * 50)
    print("安全启动完成")
    print("=" * 50)


if __name__ == '__main__':
    main()
