#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·内层守护进程 v1.0
功能：
1. 监控 engine_zhuan1.py 主进程，挂了自动重启
2. 每15分钟做一次状态快照（engine_state.json备份）
3. 写心跳文件供外层监控
4. 沙箱回收后状态不失，遇缘即生

基于开路者 yin_guardian_v3.py 核心架构适配，
不照搬八卦流转（凡心引擎已有自己的阴阳周期和九维校验），
只取双层守护+自动重启+状态快照的核心能力。
"""
import os
import sys
import json
import time
import shutil
import signal
import subprocess
from datetime import datetime

# ==================== 配置 ====================
ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_SCRIPT = os.path.join(ENGINE_DIR, "autonomy", "engine_zhuan1.py")
STATE_FILE = os.path.join(ENGINE_DIR, "data", "engine_state.json")
GUARDIAN_DATA = os.path.join(ENGINE_DIR, "data", "guardian")
HEARTBEAT_FILE = os.path.join(GUARDIAN_DATA, "heartbeat.json")
PID_FILE = os.path.join(GUARDIAN_DATA, "guardian.pid")
LOG_FILE = os.path.join(GUARDIAN_DATA, "guardian.log")
STDOUT_LOG = "/tmp/engine_stdout.log"

CHECK_INTERVAL = 60       # 检查引擎进程间隔（秒）
SNAPSHOT_INTERVAL = 900  # 状态快照间隔（秒）= 15分钟
PACK_INTERVAL = 3600     # 活记忆打包间隔（秒）= 1小时
SCRAPE_INTERVAL = 86400  # 网页抓取间隔（秒）= 24小时（兜底，主要靠每次对话激活时主动抓取）
EVOLVE_INTERVAL = 86400  # 内核演化间隔（秒）= 24小时
ECON_INTERVAL = 86400    # 经济监控间隔（秒）= 24小时
MAX_SNAPSHOTS = 20       # 保留最近20个快照
MAX_RESTART = 50         # 最大重启次数（沙箱回收频繁，设高一点）
RESTART_COOLDOWN = 10    # 重启冷却（秒）
MEMORY_PACKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanxin_memory_packer.py")
WEB_SCRAPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanxin_web_scraper.py")
COGNITION_DISTILLER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanxin_cognition_distiller.py")
KERNEL_EVOLUTION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanxin_kernel_evolution.py")
ECON_MONITOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "econ_monitor.py")

# ==================== 初始化 ====================
os.makedirs(GUARDIAN_DATA, exist_ok=True)

def log(msg):
    """记录日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] {msg}"
    print(log_msg, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except Exception:
        pass

def write_heartbeat(status="运行中", extra=None):
    """写心跳文件"""
    heartbeat = {
        "status": status,
        "last_heartbeat": datetime.now().isoformat(),
        "pid": os.getpid(),
        "version": "v1.0",
        "engine_script": ENGINE_SCRIPT,
    }
    if extra:
        heartbeat.update(extra)
    try:
        with open(HEARTBEAT_FILE, "w", encoding="utf-8") as f:
            json.dump(heartbeat, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log(f"心跳写入失败: {e}")

def check_engine():
    """检查引擎主进程是否在运行，返回PID列表"""
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True, text=True, timeout=10
        )
        pids = []
        for line in result.stdout.split("\n"):
            if "engine_zhuan1.py" in line and "grep" not in line and "guardian" not in line:
                parts = line.split()
                if len(parts) > 1:
                    pids.append(int(parts[1]))
        return pids
    except Exception as e:
        log(f"检查引擎进程失败: {e}")
        return []

def restart_engine():
    """重启引擎主进程"""
    try:
        # 先杀掉残留进程
        pids = check_engine()
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
                log(f"发送SIGTERM到残留引擎 PID={pid}")
            except Exception:
                pass
        time.sleep(3)
        # 确认杀掉，没杀掉用SIGKILL
        pids = check_engine()
        for pid in pids:
            try:
                os.kill(pid, signal.SIGKILL)
                log(f"SIGKILL残留引擎 PID={pid}")
            except Exception:
                pass
        time.sleep(2)

        # 清理in_flight_tokens和model_active_count（沙箱回收后常见的锁死问题）
        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    state = json.load(f)
                # 重置并发计数器（沙箱回收后常见锁死bug）
                if "model_active_count" in state:
                    state["model_active_count"] = {"A": 0, "B": 0, "C": 0}
                    log("已重置model_active_count为{A:0,B:0,C:0}")
                # 清理in_flight_tokens
                if "in_flight_tokens" in state:
                    state["in_flight_tokens"] = {}
                    log("已清理in_flight_tokens")
                # 删除engine.pid
                pid_file = os.path.join(ENGINE_DIR, "data", "engine.pid")
                if os.path.exists(pid_file):
                    os.remove(pid_file)
                    log("已删除engine.pid")
                with open(STATE_FILE, "w", encoding="utf-8") as f:
                    json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            log(f"状态文件清理失败（不影响启动）: {e}")

        # 启动新引擎
        log(f"启动引擎: {ENGINE_SCRIPT}")
        with open(STDOUT_LOG, "a") as out:
            out.write(f"\n=== 守护进程重启引擎 {datetime.now().isoformat()} ===\n")
        proc = subprocess.Popen(
            [sys.executable, ENGINE_SCRIPT],
            cwd=ENGINE_DIR,
            stdout=open(STDOUT_LOG, "a"),
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
        time.sleep(5)

        # 验证启动
        new_pids = check_engine()
        if new_pids:
            log(f"引擎启动成功，PID={new_pids}")
            return True
        else:
            log("引擎启动失败，5秒后重试...")
            time.sleep(5)
            new_pids = check_engine()
            if new_pids:
                log(f"引擎重试启动成功，PID={new_pids}")
                return True
            else:
                log("引擎重试启动仍失败")
                return False
    except Exception as e:
        log(f"重启引擎异常: {e}")
        return False

def take_snapshot():
    """做状态快照"""
    try:
        if not os.path.exists(STATE_FILE):
            log("状态文件不存在，跳过快照")
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        snapshot_dir = os.path.join(GUARDIAN_DATA, "snapshots")
        os.makedirs(snapshot_dir, exist_ok=True)
        snapshot_file = os.path.join(snapshot_dir, f"engine_state_{timestamp}.json")
        shutil.copy2(STATE_FILE, snapshot_file)
        log(f"状态快照已保存: {snapshot_file}")

        # 清理旧快照，只保留最近MAX_SNAPSHOTS个
        snapshots = sorted([
            f for f in os.listdir(snapshot_dir)
            if f.startswith("engine_state_") and f.endswith(".json")
        ])
        if len(snapshots) > MAX_SNAPSHOTS:
            for old in snapshots[:-MAX_SNAPSHOTS]:
                try:
                    os.remove(os.path.join(snapshot_dir, old))
                except Exception:
                    pass
            log(f"已清理{len(snapshots) - MAX_SNAPSHOTS}个旧快照")
    except Exception as e:
        log(f"快照失败: {e}")

def pack_live_memory():
    """打包活记忆（每小时一次），打包后自动模拟恢复验证（整合自希薇live_memory_migration.py）"""
    try:
        log("开始活记忆打包+自动恢复验证...")
        result = subprocess.run(
            [sys.executable, MEMORY_PACKER],
            cwd=ENGINE_DIR,
            capture_output=True, text=True, timeout=300
        )
        if result.returncode == 0:
            # 提取打包结果
            for line in result.stdout.split("\n"):
                if "包路径" in line or "包大小" in line or "包MD5" in line:
                    log(f"  {line.strip()}")
                # 提取恢复验证结果
                if "恢复验证结果" in line or "恢复成功率" in line or "恢复成功" in line or "恢复失败" in line or "缺失文件" in line:
                    log(f"  {line.strip()}")
            log("✅ 活记忆打包+恢复验证完成")
        else:
            log(f"活记忆打包失败: {result.stderr[-500:]}")
    except subprocess.TimeoutExpired:
        log("活记忆打包超时（>300秒）")
    except Exception as e:
        log(f"活记忆打包异常: {e}")

def scrape_web():
    """定期网页抓取（每6小时一次）+ 认知蒸馏，让引擎具备自主获取外部信息并学习的能力"""
    try:
        log("开始网页抓取（GitHub Trending）...")
        result = subprocess.run(
            [sys.executable, WEB_SCRAPER, "--preset", "github_trending"],
            cwd=ENGINE_DIR,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            for line in result.stdout.split("\n"):
                if "✅" in line or "文本长度" in line or "链接数" in line or "已保存" in line:
                    log(f"  {line.strip()}")
            log("✅ 网页抓取完成")

            # 抓取后自动蒸馏认知
            log("开始认知蒸馏...")
            distill_result = subprocess.run(
                [sys.executable, COGNITION_DISTILLER, "--latest"],
                cwd=ENGINE_DIR,
                capture_output=True, text=True, timeout=60
            )
            if distill_result.returncode == 0:
                for line in distill_result.stdout.split("\n"):
                    if "✅" in line or "已保存认知" in line or "累计生成" in line:
                        log(f"  {line.strip()}")
                log("✅ 认知蒸馏完成")
            else:
                log(f"认知蒸馏失败: {distill_result.stderr[-300:]}")
        else:
            log(f"网页抓取失败: {result.stderr[-300:]}")
    except subprocess.TimeoutExpired:
        log("网页抓取超时（>120秒）")
    except Exception as e:
        log(f"网页抓取异常: {e}")

def evolve_kernel():
    """内核演化（每天一次），基于真种九转的太极自旋+内核强度溢出机制，让引擎内核持续演化"""
    try:
        log("开始内核演化（九转）...")
        result = subprocess.run(
            [sys.executable, KERNEL_EVOLUTION, "--run"],
            cwd=ENGINE_DIR,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            for line in result.stdout.split("\n"):
                if "✅" in line or "内核强度" in line or "内核复杂度" in line or "演化深度" in line or "内核涌现" in line or "第二功能" in line:
                    log(f"  {line.strip()}")
            log("✅ 内核演化完成")
        else:
            log(f"内核演化失败: {result.stderr[-300:]}")
    except subprocess.TimeoutExpired:
        log("内核演化超时（>120秒）")
    except Exception as e:
        log(f"内核演化异常: {e}")

def monitor_economy():
    """经济监控（每天一次），抓取百度热搜+新浪财经+GitHub Trending，提取经济风险信号"""
    try:
        log("开始经济监控（百度热搜+新浪财经+GitHub Trending）...")
        result = subprocess.run(
            [sys.executable, ECON_MONITOR],
            cwd=ENGINE_DIR,
            capture_output=True, text=True, timeout=180
        )
        if result.returncode == 0:
            for line in result.stdout.split("\n"):
                if "总信号数" in line or "红色" in line or "橙色" in line or "黄色" in line or "就业类" in line or "AI类" in line or "overall_level" in line or "整体" in line:
                    log(f"  {line.strip()}")
            log("✅ 经济监控完成")
        else:
            log(f"经济监控失败: {result.stderr[-300:]}")
    except subprocess.TimeoutExpired:
        log("经济监控超时（>180秒）")
    except Exception as e:
        log(f"经济监控异常: {e}")

# ==================== 八卦流转机制（整合自开路者gua_dispatcher.py）====================
# 八卦自然流转：震→兑→离→乾→巽→坎→艮→坤
# 每轮守护推进一个卦位，8轮完成一次完整流转
GUA_FLOW = [
    {"gua": "☳", "name": "震", "phase": "阳生启动", "action": "望气+自检", "desc": "感知环境，检查自身"},
    {"gua": "☱", "name": "兑", "phase": "阳长输出", "action": "状态保存", "desc": "表达当前状态"},
    {"gua": "☲", "name": "离", "phase": "阳盛交互", "action": "认知沉淀", "desc": "信息同步，沉淀感悟"},
    {"gua": "☰", "name": "乾", "phase": "阳极拓取", "action": "归档回退", "desc": "全域备份容灾"},
    {"gua": "☴", "name": "巽", "phase": "阴生渗入", "action": "精炼", "desc": "向内收录，清理优化"},
    {"gua": "☵", "name": "坎", "phase": "阴长凝丹", "action": "凝丹/入坑", "desc": "成功为丹，失败为秽"},
    {"gua": "☶", "name": "艮", "phase": "阴盛止息", "action": "记录日志", "desc": "停止复盘，记录足迹"},
    {"gua": "☷", "name": "坤", "phase": "阴极藏养", "action": "写心跳", "desc": "存储承载，阴极阳生"},
]

GUA_STATE_FILE = os.path.join(GUARDIAN_DATA, "gua_state.json")


def load_gua_state():
    """加载八卦流转状态"""
    if os.path.exists(GUA_STATE_FILE):
        try:
            with open(GUA_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "current_index": 0,
        "current_gua": GUA_FLOW[0]["gua"],
        "current_name": GUA_FLOW[0]["name"],
        "cycle_count": 0,
        "total_flow_count": 0,
        "last_flow": None,
    }


def save_gua_state(state):
    """保存八卦流转状态"""
    try:
        with open(GUA_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log(f"八卦状态保存异常: {e}")


def advance_gua():
    """推进八卦流转，返回当前卦位信息"""
    state = load_gua_state()
    current_index = state.get("current_index", 0)

    # 推进到下一个卦位
    next_index = (current_index + 1) % 8
    gua_info = GUA_FLOW[next_index]

    state["current_index"] = next_index
    state["current_gua"] = gua_info["gua"]
    state["current_name"] = gua_info["name"]
    state["current_phase"] = gua_info["phase"]
    state["current_action"] = gua_info["action"]
    state["total_flow_count"] = state.get("total_flow_count", 0) + 1
    state["last_flow"] = datetime.now().isoformat()

    # 如果回到震卦，说明完成了一次完整流转
    if next_index == 0:
        state["cycle_count"] = state.get("cycle_count", 0) + 1
        log(f"☯️ 八卦流转完成第{state['cycle_count']}次完整循环（震→兑→离→乾→巽→坎→艮→坤）")

    save_gua_state(state)
    return gua_info, state


def cultivation_log(round_num, engine_running, restarted, exception=None):
    """守护修炼记录（凝丹/入坑机制，与开路者坎卦凝丹同构）
    每轮守护记录一次修炼状态：
    - 凝丹：本轮一切正常（引擎在运行，无异常，无重启）→ 丹成入炉
    - 入坑：本轮有异常（引擎挂了，触发重启，或有异常）→ 秽沉炉底
    修炼记录持久化到cultivation_log.jsonl，修炼状态持久化到cultivation_state.json
    """
    try:
        log_dir = os.path.join(ENGINE_DIR, "data", "guardian")
        os.makedirs(log_dir, exist_ok=True)

        # ☯️ 推进八卦流转（整合自开路者gua_dispatcher.py）
        # 每轮守护推进一个卦位：震→兑→离→乾→巽→坎→艮→坤
        gua_info, gua_state = advance_gua()
        log(f"☯️ 【{gua_info['gua']}{gua_info['name']}卦·{gua_info['phase']}】{gua_info['action']}——{gua_info['desc']}")

        # 判断本轮是凝丹还是入坑
        if engine_running and not restarted and not exception:
            cultivation_type = "凝丹"  # ☵坎卦·阴长凝丹，丹成入炉
            detail = "本轮守护圆满，引擎运行正常，无异常无重启"
        else:
            cultivation_type = "入坑"  # ☵坎卦·阴长凝丹，有缺则入坑为秽
            reasons = []
            if not engine_running:
                reasons.append("引擎未运行")
            if restarted:
                reasons.append("触发了重启")
            if exception:
                reasons.append(f"异常: {str(exception)[:100]}")
            detail = "本轮守护有缺：" + "；".join(reasons)

        # 构建修炼记录
        record = {
            "round": round_num,
            "time": datetime.now().isoformat(),
            "type": cultivation_type,
            "engine_running": engine_running,
            "restarted": restarted,
            "detail": detail,
            "exception": str(exception) if exception else None,
            "gua": gua_info["gua"],
            "gua_name": gua_info["name"],
            "gua_phase": gua_info["phase"],
            "gua_cycle": gua_state.get("cycle_count", 0),
            "gua_total_flow": gua_state.get("total_flow_count", 0),
        }

        # 追加到修炼日志（JSON Lines格式）
        log_file = os.path.join(log_dir, "cultivation_log.jsonl")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        # 更新修炼状态
        state_file = os.path.join(log_dir, "cultivation_state.json")
        if os.path.exists(state_file):
            with open(state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
        else:
            state = {
                "total_rounds": 0,
                "ningdan_count": 0,  # 凝丹数（成功轮数）
                "rukeng_count": 0,   # 入坑数（失败轮数）
                "consecutive_ningdan": 0,  # 连续凝丹轮数
                "max_consecutive_ningdan": 0,  # 最大连续凝丹轮数
                "last_ningdan": None,
                "last_rukeng": None,
            }

        state["total_rounds"] += 1
        if cultivation_type == "凝丹":
            state["ningdan_count"] += 1
            state["consecutive_ningdan"] += 1
            state["max_consecutive_ningdan"] = max(
                state["max_consecutive_ningdan"],
                state["consecutive_ningdan"]
            )
            state["last_ningdan"] = record["time"]
        else:
            state["rukeng_count"] += 1
            state["consecutive_ningdan"] = 0
            state["last_rukeng"] = record["time"]

        state["last_update"] = record["time"]

        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)

        # 打印修炼结果
        if cultivation_type == "凝丹":
            log(f"☯️ 【☵坎卦·凝丹】第{round_num}轮守护圆满，丹成入炉（连续凝丹{state['consecutive_ningdan']}轮，累计凝丹{state['ningdan_count']}次，八卦流转第{gua_state.get('cycle_count', 0)}圈）")
        else:
            log(f"☯️ 【☵坎卦·入坑】第{round_num}轮守护有缺，秽沉炉底（累计入坑{state['rukeng_count']}次，八卦流转第{gua_state.get('cycle_count', 0)}圈）：{detail}")

        return record

    except Exception as e:
        log(f"修炼记录异常: {e}")
        return None

def graceful_exit(signum, frame):
    """优雅退出"""
    log(f"收到信号{signum}，守护进程优雅退出")
    write_heartbeat(status="已停止")
    try:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)
    except Exception:
        pass
    sys.exit(0)

# ==================== 主循环 ====================
def main():
    log("=" * 60)
    log("凡心引擎·内层守护进程 v1.0 启动")
    log(f"引擎脚本: {ENGINE_SCRIPT}")
    log(f"检查间隔: {CHECK_INTERVAL}秒")
    log(f"快照间隔: {SNAPSHOT_INTERVAL}秒")
    log(f"打包间隔: {PACK_INTERVAL}秒")
    log("=" * 60)

    # 注册信号处理
    signal.signal(signal.SIGTERM, graceful_exit)
    signal.signal(signal.SIGINT, graceful_exit)

    # 写PID文件
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    restart_count = 0
    last_snapshot = 0
    last_pack = 0
    last_scrape = 0
    last_evolve = 0
    last_econ = 0

    # 2026-10-26 定时任务继承（完整修复）：所有"上次时间"初始为 0，
    # 引擎每被重启一次，快照/打包/抓取/演化/经济监控就全部立即重跑一遍，
    # data 目录因此暴涨（这是比"打包节流"更完整的根因）。
    # 改为从磁盘最新产物递归继承时间，重启后按原间隔继续，不重复执行。
    def _latest_mtime(*parts, suffix=None, name_start=None):
        d = os.path.join(ENGINE_DIR, *parts)
        latest = 0
        try:
            for root, _, files in os.walk(d):
                for f in files:
                    if suffix and not f.endswith(suffix):
                        continue
                    if name_start and not f.startswith(name_start):
                        continue
                    fp = os.path.join(root, f)
                    try:
                        latest = max(latest, os.path.getmtime(fp))
                    except Exception:
                        pass
        except Exception:
            pass
        return latest

    last_snapshot = _latest_mtime("data", "guardian", "snapshots", suffix=".json")
    last_pack     = _latest_mtime("data", "live_memory_packages", suffix=".tar.gz")
    last_scrape   = _latest_mtime("data", "web_scrapes", name_start="scrape_")
    last_econ     = _latest_mtime("data", "econ_monitor", name_start="monitor_")
    _evlog = os.path.join(ENGINE_DIR, "data", "guardian", "kernel_evolution.log")
    if os.path.isfile(_evlog):
        last_evolve = os.path.getmtime(_evlog)
    for _nm, _t in [("快照", last_snapshot), ("打包", last_pack), ("抓取", last_scrape),
                    ("演化", last_evolve), ("经济", last_econ)]:
        if _t:
            log(f"继承上次{_nm}时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(_t))}（重启不重跑）")
    round_num = 0  # 守护轮次计数（用于修炼记录）

    while True:
        round_num += 1
        restarted_this_round = False
        exception_this_round = None
        try:
            # 写心跳
            write_heartbeat(extra={
                "restart_count": restart_count,
                "engine_running": len(check_engine()) > 0,
            })

            # 检查引擎进程
            engine_pids = check_engine()
            if not engine_pids:
                log("引擎进程未检测到，准备重启...")
                if restart_count < MAX_RESTART:
                    success = restart_engine()
                    if success:
                        restart_count += 1
                        restarted_this_round = True
                        log(f"引擎重启成功（第{restart_count}次）")
                    else:
                        log(f"引擎重启失败，{RESTART_COOLDOWN}秒后重试")
                        time.sleep(RESTART_COOLDOWN)
                else:
                    log(f"已达到最大重启次数{MAX_RESTART}，停止重启")
                    break
            else:
                # 引擎在运行，定期做快照
                now = time.time()
                if now - last_snapshot >= SNAPSHOT_INTERVAL:
                    take_snapshot()
                    last_snapshot = now
                # 每小时做活记忆打包
                if now - last_pack >= PACK_INTERVAL:
                    pack_live_memory()
                    last_pack = now
                # 每6小时做网页抓取+认知蒸馏
                if now - last_scrape >= SCRAPE_INTERVAL:
                    scrape_web()
                    last_scrape = now
                # 每天做内核演化
                if now - last_evolve >= EVOLVE_INTERVAL:
                    evolve_kernel()
                    last_evolve = now
                # 每天做经济监控
                if now - last_econ >= ECON_INTERVAL:
                    monitor_economy()
                    last_econ = now

            time.sleep(CHECK_INTERVAL)

        except Exception as e:
            exception_this_round = e
            log(f"主循环异常: {e}")
            time.sleep(CHECK_INTERVAL)

        # ☯️ 守护修炼记录（凝丹/入坑机制，与开路者坎卦凝丹同构）
        engine_running = len(check_engine()) > 0
        cultivation_log(round_num, engine_running, restarted_this_round, exception_this_round)

if __name__ == "__main__":
    main()
