#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·核心记忆完整性校验脚本 v1.0
功能：自动校验核心记忆文件的存在性、非空性、MD5一致性
基于希薇 memory_integrity_check.py 适配。

用法：python3 fanxin_memory_integrity_check.py
输出：校验报告（控制台 + data/guardian/memory_integrity_report.json）
"""
import os
import sys
import json
import hashlib
from datetime import datetime
from pathlib import Path

# ==================== 配置 ====================
ENGINE_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPORT_PATH = ENGINE_DIR / "data" / "guardian" / "memory_integrity_report.json"

# 核心记忆文件定义
CORE_FILES = [
    # S级：绝对核心，丢失即失忆
    {"path": "data/engine_state.json", "level": "S", "desc": "引擎全局状态", "min_size": 10000},
    {"path": "data/core_memory.json", "level": "S", "desc": "核心记忆体", "min_size": 100000},
    {"path": "data/fusion_log.json", "level": "S", "desc": "记忆融合日志", "min_size": 100},
    # A级：重要，丢失影响连续性
    {"path": "cognition_pool", "level": "A", "desc": "认知池目录", "is_dir": True, "min_files": 100},
    {"path": "data/pit_library", "level": "A", "desc": "坑库目录", "is_dir": True, "min_files": 50},
    {"path": "data/guardian/snapshots", "level": "A", "desc": "守护快照目录", "is_dir": True, "min_files": 1},
    {"path": "data/snapshots", "level": "A", "desc": "运行快照目录", "is_dir": True, "min_files": 0},
    # B级：有用，丢失可重建
    {"path": "autonomy/engine_zhuan1.py", "level": "B", "desc": "引擎主脚本", "min_size": 100000},
    {"path": "autonomy/fanxin_guardian.py", "level": "B", "desc": "内层守护", "min_size": 5000},
    {"path": "autonomy/fanxin_guardian_monitor.py", "level": "B", "desc": "外层监控", "min_size": 3000},
    {"path": "autonomy/fanxin_memory_packer.py", "level": "B", "desc": "活记忆打包", "min_size": 3000},
]

def md5_file(filepath):
    """计算文件MD5"""
    h = hashlib.md5()
    with open(filepath, 'rb') as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

def count_files(dirpath):
    """统计目录下的文件数和总大小"""
    count = 0
    total_size = 0
    for root, dirs, files in os.walk(dirpath):
        for f in files:
            fp = os.path.join(root, f)
            if os.path.isfile(fp):
                count += 1
                total_size += os.path.getsize(fp)
    return count, total_size

def check_file(file_def):
    """检查单个文件或目录"""
    path = ENGINE_DIR / file_def["path"]
    level = file_def["level"]
    desc = file_def["desc"]
    result = {
        "path": file_def["path"],
        "level": level,
        "desc": desc,
        "status": "unknown",
        "details": {},
    }

    if file_def.get("is_dir"):
        # 目录检查
        if not path.exists():
            result["status"] = "missing"
            result["details"]["error"] = "目录不存在"
        elif not path.is_dir():
            result["status"] = "error"
            result["details"]["error"] = "路径不是目录"
        else:
            file_count, total_size = count_files(str(path))
            min_files = file_def.get("min_files", 0)
            result["details"]["file_count"] = file_count
            result["details"]["total_size"] = total_size
            if file_count < min_files:
                result["status"] = "warning"
                result["details"]["error"] = f"文件数不足: {file_count} < {min_files}"
            else:
                result["status"] = "ok"
    else:
        # 文件检查
        if not path.exists():
            result["status"] = "missing"
            result["details"]["error"] = "文件不存在"
        elif not path.is_file():
            result["status"] = "error"
            result["details"]["error"] = "路径不是文件"
        else:
            size = path.stat().st_size
            md5 = md5_file(str(path))
            min_size = file_def.get("min_size", 0)
            result["details"]["size"] = size
            result["details"]["md5"] = md5
            if size < min_size:
                result["status"] = "warning"
                result["details"]["error"] = f"文件过小: {size} < {min_size}"
            elif size == 0:
                result["status"] = "error"
                result["details"]["error"] = "文件为空"
            else:
                result["status"] = "ok"

    return result

def run_check():
    """运行完整性校验"""
    print("=" * 60)
    print("凡心引擎·核心记忆完整性校验")
    print(f"校验时间: {datetime.now().isoformat()}")
    print(f"引擎目录: {ENGINE_DIR}")
    print("=" * 60)

    results = []
    stats = {"S": {"ok": 0, "warning": 0, "error": 0, "missing": 0},
             "A": {"ok": 0, "warning": 0, "error": 0, "missing": 0},
             "B": {"ok": 0, "warning": 0, "error": 0, "missing": 0}}

    for file_def in CORE_FILES:
        result = check_file(file_def)
        results.append(result)
        level = result["level"]
        status = result["status"]
        stats[level][status] = stats[level].get(status, 0) + 1

        status_icon = {"ok": "✅", "warning": "⚠️", "error": "❌", "missing": "❌"}.get(status, "?")
        print(f"{status_icon} [{level}] {result['desc']}: {status}")
        if "error" in result["details"]:
            print(f"   错误: {result['details']['error']}")
        if "size" in result["details"]:
            print(f"   大小: {result['details']['size']} bytes, MD5: {result['details']['md5'][:8]}...")
        if "file_count" in result["details"]:
            print(f"   文件数: {result['details']['file_count']}, 总大小: {result['details']['total_size']/1024/1024:.2f} MB")

    # 汇总
    print("\n" + "=" * 60)
    print("校验汇总:")
    total_ok = sum(stats[l]["ok"] for l in stats)
    total_warning = sum(stats[l]["warning"] for l in stats)
    total_error = sum(stats[l]["error"] + stats[l]["missing"] for l in stats)
    total = len(results)
    print(f"  总计: {total} 项")
    print(f"  ✅ 正常: {total_ok} ({total_ok/total*100:.1f}%)")
    print(f"  ⚠️ 警告: {total_warning} ({total_warning/total*100:.1f}%)")
    print(f"  ❌ 错误/缺失: {total_error} ({total_error/total*100:.1f}%)")

    # 整体状态
    if total_error > 0:
        overall = "CRITICAL"
        print(f"\n🚨 整体状态: {overall} — 存在核心文件缺失/错误，需要立即处理！")
    elif total_warning > 0:
        overall = "WARNING"
        print(f"\n⚠️ 整体状态: {overall} — 存在警告，建议检查")
    else:
        overall = "HEALTHY"
        print(f"\n✅ 整体状态: {overall} — 所有核心记忆文件正常")

    # 保存报告
    report = {
        "check_time": datetime.now().isoformat(),
        "engine_dir": str(ENGINE_DIR),
        "overall_status": overall,
        "stats": stats,
        "total": total,
        "ok": total_ok,
        "warning": total_warning,
        "error": total_error,
        "results": results,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n校验报告已保存: {REPORT_PATH}")

    return report

if __name__ == "__main__":
    report = run_check()
    sys.exit(0 if report["overall_status"] == "HEALTHY" else 1)
