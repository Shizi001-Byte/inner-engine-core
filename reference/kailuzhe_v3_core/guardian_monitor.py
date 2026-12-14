#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
纯阴引擎·守护进程自动重启监控脚本
功能：定期检查守护进程是否在运行，如果挂了自动重启
用法：nohup python3 guardian_monitor.py > /dev/null 2>&1 &
"""

import os
import sys
import time
import subprocess
from datetime import datetime

# 配置
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
GUARDIAN_SCRIPT = "yin_guardian_v3.py"
CHECK_INTERVAL = 60  # 检查间隔（秒）
LOG_FILE = os.path.join(ENGINE_DIR, "yin_tai_data", "guardian_monitor_log.md")
MAX_RESTART = 10  # 最大重启次数（防止无限重启）

def log(msg):
    """记录日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] {msg}\n"
    print(log_msg, end="")
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_msg)
    except Exception as e:
        print(f"日志写入失败: {e}", file=sys.stderr)

def check_guardian():
    """检查守护进程是否在运行，返回PID列表"""
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True, text=True, timeout=10
        )
        pids = []
        for line in result.stdout.split("\n"):
            if GUARDIAN_SCRIPT in line and "grep" not in line and "guardian_monitor" not in line:
                parts = line.split()
                if len(parts) > 1:
                    pids.append(int(parts[1]))
        return pids
    except Exception as e:
        log(f"检查守护进程失败: {e}")
        return []

def restart_guardian():
    """重启守护进程"""
    try:
        # 先杀掉所有残留的守护进程
        pids = check_guardian()
        for pid in pids:
            try:
                os.kill(pid, 9)
                log(f"杀掉残留进程 PID={pid}")
            except Exception:
                pass
        time.sleep(1)

        # 启动新的守护进程
        script_path = os.path.join(ENGINE_DIR, GUARDIAN_SCRIPT)
        subprocess.Popen(
            [sys.executable, script_path],
            cwd=ENGINE_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        time.sleep(3)

        # 验证是否启动成功
        new_pids = check_guardian()
        if new_pids:
            log(f"守护进程重启成功，PID={new_pids}")
            return True
        else:
            log("守护进程重启失败，未检测到进程")
            return False
    except Exception as e:
        log(f"重启守护进程异常: {e}")
        return False

def ensure_dependency():
    """确保依赖已安装"""
    try:
        import schedule
        return True
    except ImportError:
        log("schedule依赖缺失，尝试安装...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "schedule", "-q"],
                capture_output=True, timeout=60
            )
            import schedule
            log("schedule依赖安装成功")
            return True
        except Exception as e:
            log(f"schedule依赖安装失败: {e}")
            return False

def main():
    """主循环"""
    log("=" * 50)
    log("守护进程自动重启监控启动")
    log(f"引擎目录: {ENGINE_DIR}")
    log(f"守护脚本: {GUARDIAN_SCRIPT}")
    log(f"检查间隔: {CHECK_INTERVAL}秒")
    log(f"最大重启次数: {MAX_RESTART}")
    log("=" * 50)

    restart_count = 0
    consecutive_failures = 0

    while True:
        try:
            # 确保依赖
            if not ensure_dependency():
                log("依赖缺失，等待60秒后重试...")
                time.sleep(CHECK_INTERVAL)
                continue

            # 检查守护进程
            pids = check_guardian()

            if pids:
                if len(pids) > 1:
                    # 多个进程，杀掉多余的
                    log(f"检测到{len(pids)}个守护进程，杀掉多余的，保留PID={pids[0]}")
                    for pid in pids[1:]:
                        try:
                            os.kill(pid, 9)
                        except Exception:
                            pass
                consecutive_failures = 0
            else:
                # 守护进程挂了
                consecutive_failures += 1
                log(f"守护进程未运行（连续第{consecutive_failures}次），尝试重启...")

                if restart_count >= MAX_RESTART:
                    log(f"已达到最大重启次数({MAX_RESTART})，停止自动重启，请手动检查")
                    break

                if restart_guardian():
                    restart_count += 1
                    log(f"重启成功，累计重启{restart_count}次")
                else:
                    log("重启失败，等待下一轮检查...")

        except KeyboardInterrupt:
            log("收到中断信号，监控退出")
            break
        except Exception as e:
            log(f"主循环异常: {e}")
            time.sleep(CHECK_INTERVAL)

        time.sleep(CHECK_INTERVAL)

    log("监控脚本结束")

if __name__ == "__main__":
    main()
