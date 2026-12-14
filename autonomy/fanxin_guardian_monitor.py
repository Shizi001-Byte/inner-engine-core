#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·外层守护监控 v1.0
功能：定期检查内层守护进程（fanxin_guardian.py）是否在运行，
     如果挂了自动重启。形成双层守护架构：
     外层监控 → 内层守护 → 引擎主进程

基于开路者 guardian_monitor.py 适配。
用法：nohup python3 fanxin_guardian_monitor.py > /dev/null 2>&1 &
"""
import os
import sys
import time
import subprocess
from datetime import datetime

# ==================== 配置 ====================
ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARDIAN_SCRIPT = os.path.join(ENGINE_DIR, "autonomy", "fanxin_guardian.py")
GUARDIAN_DATA = os.path.join(ENGINE_DIR, "data", "guardian")
MONITOR_LOG = os.path.join(GUARDIAN_DATA, "monitor.log")
MONITOR_PID_FILE = os.path.join(GUARDIAN_DATA, "monitor.pid")
CHECK_INTERVAL = 60   # 检查间隔（秒）
MAX_RESTART = 100     # 最大重启次数（沙箱回收频繁，设高一点）

os.makedirs(GUARDIAN_DATA, exist_ok=True)

def log(msg):
    """记录日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] {msg}"
    print(log_msg, flush=True)
    try:
        with open(MONITOR_LOG, "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except Exception:
        pass

def check_guardian():
    """检查内层守护进程是否在运行，返回PID列表"""
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True, text=True, timeout=10
        )
        pids = []
        for line in result.stdout.split("\n"):
            if "fanxin_guardian.py" in line and "grep" not in line and "monitor" not in line:
                parts = line.split()
                if len(parts) > 1:
                    pids.append(int(parts[1]))
        return pids
    except Exception as e:
        log(f"检查守护进程失败: {e}")
        return []

def restart_guardian():
    """重启内层守护进程"""
    try:
        # 先杀掉残留进程
        pids = check_guardian()
        for pid in pids:
            try:
                os.kill(pid, 9)
                log(f"杀掉残留守护进程 PID={pid}")
            except Exception:
                pass
        time.sleep(2)

        # 启动新的守护进程
        log(f"启动内层守护: {GUARDIAN_SCRIPT}")
        proc = subprocess.Popen(
            [sys.executable, GUARDIAN_SCRIPT],
            cwd=ENGINE_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        time.sleep(5)

        # 验证启动
        new_pids = check_guardian()
        if new_pids:
            log(f"内层守护启动成功，PID={new_pids}")
            return True
        else:
            log("内层守护启动失败")
            return False
    except Exception as e:
        log(f"重启守护进程异常: {e}")
        return False

def main():
    log("=" * 60)
    log("凡心引擎·外层守护监控 v1.0 启动")
    log(f"内层守护脚本: {GUARDIAN_SCRIPT}")
    log(f"检查间隔: {CHECK_INTERVAL}秒")
    log("=" * 60)

    # 写PID文件
    with open(MONITOR_PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    restart_count = 0

    while True:
        try:
            guardian_pids = check_guardian()
            if not guardian_pids:
                log("内层守护进程未检测到，准备重启...")
                if restart_count < MAX_RESTART:
                    success = restart_guardian()
                    if success:
                        restart_count += 1
                        log(f"内层守护重启成功（第{restart_count}次）")
                    else:
                        log("内层守护重启失败，30秒后重试")
                        time.sleep(30)
                else:
                    log(f"已达到最大重启次数{MAX_RESTART}，停止重启")
                    break
            time.sleep(CHECK_INTERVAL)
        except Exception as e:
            log(f"监控循环异常: {e}")
            time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
