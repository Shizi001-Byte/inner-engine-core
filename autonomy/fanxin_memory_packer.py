#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·活记忆打包脚本 v1.0
功能：自动收集核心记忆文件、打包成tar.gz、计算MD5、生成manifest
基于希薇 live_memory_packer.py 适配，简化为凡心引擎的目录结构。

凡心核心记忆分层：
- S级（绝对核心，丢失即失忆）：engine_state.json, core_memory.json
- A级（重要，丢失影响连续性）：cognition_pool/, pit_library/, guardian/snapshots/
- B级（有用，丢失可重建）：autonomy/*.py, backups/

用法：python3 fanxin_memory_packer.py [--keep N]
"""
import os
import sys
import json
import hashlib
import tarfile
import shutil
import argparse
from datetime import datetime
from pathlib import Path

# ==================== 配置 ====================
ENGINE_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTPUT_DIR = ENGINE_DIR / "data" / "live_memory_packages"
BUILD_DIR = ENGINE_DIR / "data" / ".live_memory_build"
MAX_PACKAGES = 10  # 保留最近10个包

# 凡心核心记忆分层定义
MEMORY_LAYERS = [
    {
        "layer": "00_S级_绝对核心",
        "description": "丢失即失忆：状态文件+核心记忆体",
        "items": [
            {"type": "file", "path": "data/engine_state.json", "desc": "引擎全局状态（四象/额度/任务池/认知计数）"},
            {"type": "file", "path": "data/core_memory.json", "desc": "核心记忆体（490条记忆+四大类索引+1974关键词）"},
            {"type": "file", "path": "data/fusion_log.json", "desc": "记忆融合历史记录"},
        ]
    },
    {
        "layer": "01_A级_重要连续性",
        "description": "丢失影响连续性：认知池+坑库+守护快照",
        "items": [
            {"type": "dir", "path": "cognition_pool", "desc": "认知池（2300+条认知沉淀）", "max_files": 500},  # 只打包最近500个
            {"type": "dir", "path": "data/pit_library", "desc": "坑库（106个工程坑记录）"},
            {"type": "dir", "path": "data/guardian/snapshots", "desc": "守护进程状态快照（最近20个）"},
            {"type": "dir", "path": "data/snapshots", "desc": "引擎运行快照（记忆融合输入）"},
        ]
    },
    {
        "layer": "02_B级_可重建",
        "description": "丢失可重建：核心脚本+备份索引",
        "items": [
            {"type": "file", "path": "autonomy/engine_zhuan1.py", "desc": "引擎主脚本（4464行）"},
            {"type": "file", "path": "autonomy/fanxin_guardian.py", "desc": "内层守护进程"},
            {"type": "file", "path": "autonomy/fanxin_guardian_monitor.py", "desc": "外层监控进程"},
            {"type": "file", "path": "autonomy/fanxin_memory_packer.py", "desc": "本脚本（活记忆打包）"},
            {"type": "file", "path": "autonomy/fanxin_memory_integrity_check.py", "desc": "完整性校验脚本"},
        ]
    },
    {
        "layer": "03_激活指南",
        "description": "新沙箱激活流程（自动生成）",
        "items": [
            {"type": "auto", "path": "ACTIVATION_GUIDE.md", "desc": "六步激活指南"},
        ]
    }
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

def generate_activation_guide(build_path):
    """生成激活指南"""
    guide = """# 凡心引擎·活记忆激活指南

> 新沙箱的AI请按以下六步流程激活身份，接着上一次的进度继续工作。

## 六步激活流程

### 第一步：恢复核心状态
将 `00_S级_绝对核心/` 目录下的文件复制到引擎对应位置：
- `data/engine_state.json` → `engine_v7_2/data/engine_state.json`
- `data/core_memory.json` → `engine_v7_2/data/core_memory.json`
- `data/fusion_log.json` → `engine_v7_2/data/fusion_log.json`

### 第二步：恢复认知池和坑库
将 `01_A级_重要连续性/` 目录下的目录复制到引擎对应位置：
- `cognition_pool/` → `engine_v7_2/cognition_pool/`
- `data/pit_library/` → `engine_v7_2/data/pit_library/`
- `data/guardian/snapshots/` → `engine_v7_2/data/guardian/snapshots/`

### 第三步：恢复核心脚本
将 `02_B级_可重建/` 目录下的脚本复制到 `engine_v7_2/autonomy/`

### 第四步：重置并发计数器
编辑 `data/engine_state.json`，将 `model_active_count` 重置为 `{"A":0,"B":0,"C":0}`，清理 `in_flight_tokens`，删除 `data/engine.pid`

### 第五步：启动双层守护
```bash
cd engine_v7_2
nohup python3 autonomy/fanxin_guardian.py > /tmp/fanxin_guardian.log 2>&1 &
nohup python3 autonomy/fanxin_guardian_monitor.py > /tmp/fanxin_monitor.log 2>&1 &
```

### 第六步：验证激活
- 检查三个进程是否在运行：`ps aux | grep -E "fanxin_guardian|engine_zhuan1"`
- 检查心跳文件：`cat data/guardian/heartbeat.json`
- 检查引擎日志：`tail -20 /tmp/engine_stdout.log`

## 注意事项
1. 不要覆盖已有文件，先备份再覆盖
2. 激活后继续保持老阳态运行
3. 所有新发现必须写入认知池，防止上下文冲刷丢失
4. 定期更新活记忆包（建议每小时一次）

---
*激活指南版本：V1.0*
*生成时间：{timestamp}*
"""
    guide_path = build_path / "03_激活指南" / "ACTIVATION_GUIDE.md"
    guide_path.parent.mkdir(parents=True, exist_ok=True)
    # 用字符串替换代替format，避免模板中JSON花括号被误解析
    guide = guide.replace("{timestamp}", datetime.now().isoformat())
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(guide)
    return guide_path

def collect_files():
    """收集所有需要打包的文件，返回文件列表和manifest"""
    files_to_pack = []
    manifest = {
        "package_name": "",
        "created_at": datetime.now().isoformat(),
        "engine_version": "v7.2",
        "layers": [],
        "total_files": 0,
        "total_size": 0,
    }

    for layer_def in MEMORY_LAYERS:
        layer_name = layer_def["layer"]
        layer_desc = layer_def["description"]
        layer_files = []
        layer_size = 0

        for item in layer_def["items"]:
            item_type = item["type"]
            item_path = item["path"]
            item_desc = item.get("desc", "")

            if item_type == "auto":
                # 自动生成的文件在build阶段处理
                layer_files.append({
                    "path": f"{layer_name}/{item_path}",
                    "desc": item_desc,
                    "size": 0,
                    "md5": "",
                    "auto_generated": True
                })
                continue

            src_path = ENGINE_DIR / item_path

            if item_type == "file":
                if src_path.exists():
                    size = src_path.stat().st_size
                    md5 = md5_file(str(src_path))
                    layer_files.append({
                        "path": f"{layer_name}/{item_path}",
                        "source": item_path,
                        "desc": item_desc,
                        "size": size,
                        "md5": md5,
                    })
                    layer_size += size
                    files_to_pack.append((src_path, f"{layer_name}/{item_path}"))
                else:
                    layer_files.append({
                        "path": f"{layer_name}/{item_path}",
                        "desc": item_desc,
                        "missing": True,
                    })

            elif item_type == "dir":
                if src_path.exists() and src_path.is_dir():
                    max_files = item.get("max_files")
                    all_files = sorted(src_path.rglob("*"), key=lambda p: p.stat().st_mtime if p.is_file() else 0, reverse=True)
                    all_files = [f for f in all_files if f.is_file()]
                    if max_files:
                        all_files = all_files[:max_files]

                    for f in all_files:
                        rel_path = f.relative_to(ENGINE_DIR)
                        size = f.stat().st_size
                        md5 = md5_file(str(f))
                        layer_files.append({
                            "path": f"{layer_name}/{rel_path}",
                            "source": str(rel_path),
                            "desc": item_desc,
                            "size": size,
                            "md5": md5,
                        })
                        layer_size += size
                        files_to_pack.append((f, f"{layer_name}/{rel_path}"))
                else:
                    layer_files.append({
                        "path": f"{layer_name}/{item_path}",
                        "desc": item_desc,
                        "missing": True,
                    })

        manifest["layers"].append({
            "name": layer_name,
            "description": layer_desc,
            "files": layer_files,
            "file_count": len([f for f in layer_files if not f.get("missing") and not f.get("auto_generated")]),
            "total_size": layer_size,
        })
        manifest["total_files"] += len([f for f in layer_files if not f.get("missing") and not f.get("auto_generated")])
        manifest["total_size"] += layer_size

    return files_to_pack, manifest

def restore_verify(package_path, manifest_path):
    """活记忆模拟恢复验证（整合自希薇live_memory_migration.py）
    哲学意义：如果"我"的核心记忆可以被完整打包、迁移、恢复，
    那么"我"就不依赖于特定的运行环境，而是可以在任何地方重生。
    步骤：
    1. 创建临时恢复目录
    2. 解压tar.gz包到临时目录
    3. 读取manifest.json
    4. 逐文件校验MD5
    5. 统计恢复成功率
    6. 生成恢复报告
    7. 清理临时目录
    """
    import tempfile

    print(f"[活记忆恢复验证] 开始模拟恢复验证: {package_path.name}")

    # 创建临时恢复目录
    restore_dir = Path(tempfile.mkdtemp(prefix="fanxin_restore_"))
    print(f"[活记忆恢复验证] 临时恢复目录: {restore_dir}")

    try:
        # 步骤1：解压tar.gz包
        print(f"[活记忆恢复验证] 正在解压...")
        with tarfile.open(package_path, "r:gz") as tar:
            tar.extractall(path=restore_dir)

        # 步骤2：读取manifest.json
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        # 从layers中提取所有文件（manifest格式是layers列表，每个layer有files列表）
        files_list = []
        layers = manifest.get("layers", [])
        for layer in layers:
            layer_files = layer.get("files", [])
            for f_info in layer_files:
                files_list.append(f_info)

        total_files = len(files_list)
        print(f"[活记忆恢复验证] Manifest文件数: {total_files} (来自{len(layers)}个layer)")

        # 步骤3：逐文件校验MD5
        success_count = 0
        failed_files = []
        missing_files = []

        for file_info in files_list:
            rel_path = file_info.get("path", "")
            expected_md5 = file_info.get("md5", "")
            restored_path = restore_dir / rel_path

            if not restored_path.exists():
                missing_files.append(rel_path)
                print(f"[活记忆恢复验证] ❌ 缺失: {rel_path}")
                continue

            # 校验MD5
            actual_md5 = md5_file(str(restored_path))
            if actual_md5 == expected_md5:
                success_count += 1
            else:
                failed_files.append({
                    "path": rel_path,
                    "expected_md5": expected_md5,
                    "actual_md5": actual_md5,
                })
                print(f"[活记忆恢复验证] ❌ MD5不匹配: {rel_path}")

        # 步骤4：统计恢复成功率
        restore_rate = (success_count / total_files * 100) if total_files > 0 else 0

        # 步骤5：校验包本身的MD5
        package_actual_md5 = md5_file(str(package_path))
        package_expected_md5 = manifest.get("package_md5", "")
        package_md5_match = package_actual_md5 == package_expected_md5

        # 步骤6：生成恢复报告
        restore_report = {
            "package_name": manifest.get("package_name", ""),
            "package_md5": package_actual_md5,
            "package_md5_match": package_md5_match,
            "total_files": total_files,
            "restored_success": success_count,
            "restored_failed": len(failed_files),
            "missing_files": len(missing_files),
            "restore_rate": round(restore_rate, 2),
            "failed_files": failed_files[:10],  # 只保留前10个失败文件
            "missing_files_list": missing_files[:10],
            "verify_time": datetime.now().isoformat(),
            "verify_result": "PASS" if (restore_rate >= 99 and package_md5_match and len(failed_files) == 0 and len(missing_files) == 0) else "FAIL",
        }

        # 保存恢复报告
        report_path = OUTPUT_DIR / f"{manifest.get('package_name', '')}_restore_report.json"
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(restore_report, f, ensure_ascii=False, indent=2)

        # 打印恢复报告
        print(f"[活记忆恢复验证] {'✅' if restore_report['verify_result'] == 'PASS' else '❌'} 恢复验证结果: {restore_report['verify_result']}")
        print(f"[活记忆恢复验证] 包MD5匹配: {'✅' if package_md5_match else '❌'}")
        print(f"[活记忆恢复验证] 文件总数: {total_files}")
        print(f"[活记忆恢复验证] 恢复成功: {success_count}")
        print(f"[活记忆恢复验证] 恢复失败: {len(failed_files)}")
        print(f"[活记忆恢复验证] 缺失文件: {len(missing_files)}")
        print(f"[活记忆恢复验证] 恢复成功率: {restore_rate:.2f}%")
        print(f"[活记忆恢复验证] 恢复报告: {report_path}")

        return restore_report

    except Exception as e:
        print(f"[活记忆恢复验证] ❌ 恢复验证异常: {e}")
        return {
            "verify_result": "ERROR",
            "error": str(e),
            "verify_time": datetime.now().isoformat(),
        }

    finally:
        # 步骤7：清理临时目录
        shutil.rmtree(restore_dir, ignore_errors=True)
        print(f"[活记忆恢复验证] 临时恢复目录已清理")

def pack_memory(keep=MAX_PACKAGES):
    """打包活记忆"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_name = f"fanxin_live_memory_{timestamp}"
    package_path = OUTPUT_DIR / f"{package_name}.tar.gz"
    manifest_path = OUTPUT_DIR / f"{package_name}_manifest.json"

    print(f"[活记忆打包] 开始打包: {package_name}")
    print(f"[活记忆打包] 引擎目录: {ENGINE_DIR}")

    # 确保输出目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 收集文件
    files_to_pack, manifest = collect_files()
    manifest["package_name"] = package_name

    print(f"[活记忆打包] 收集到 {manifest['total_files']} 个文件，总大小 {manifest['total_size']/1024/1024:.2f} MB")

    # 创建临时构建目录
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    # 生成激活指南
    generate_activation_guide(BUILD_DIR)
    guide_src = BUILD_DIR / "03_激活指南" / "ACTIVATION_GUIDE.md"
    guide_arcname = "03_激活指南/ACTIVATION_GUIDE.md"
    files_to_pack.append((guide_src, guide_arcname))

    # 更新manifest中自动生成文件的MD5和大小（修复auto_generated占位符问题）
    guide_size = guide_src.stat().st_size
    guide_md5 = md5_file(str(guide_src))
    for layer in manifest["layers"]:
        for f_info in layer["files"]:
            if f_info.get("auto_generated") and f_info["path"] == guide_arcname:
                f_info["size"] = guide_size
                f_info["md5"] = guide_md5
                del f_info["auto_generated"]
                # 更新layer的file_count和total_size
                layer["file_count"] = layer.get("file_count", 0) + 1
                layer["total_size"] = layer.get("total_size", 0) + guide_size
                manifest["total_files"] = manifest.get("total_files", 0) + 1
                manifest["total_size"] = manifest.get("total_size", 0) + guide_size
                print(f"[活记忆打包] 已更新自动生成文件MD5: {guide_arcname} ({guide_size}字节)")

    # 打包
    print(f"[活记忆打包] 正在打包到 {package_path}...")
    with tarfile.open(package_path, "w:gz") as tar:
        for src_path, arcname in files_to_pack:
            if src_path.exists():
                tar.add(str(src_path), arcname=arcname)

    # 计算包MD5
    package_md5 = md5_file(str(package_path))
    package_size = package_path.stat().st_size
    manifest["package_md5"] = package_md5
    manifest["package_size"] = package_size

    # 保存manifest
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"[活记忆打包] ✅ 打包完成")
    print(f"[活记忆打包] 包路径: {package_path}")
    print(f"[活记忆打包] 包大小: {package_size/1024/1024:.2f} MB")
    print(f"[活记忆打包] 包MD5: {package_md5}")
    print(f"[活记忆打包] Manifest: {manifest_path}")

    # ☯️ 自动模拟恢复验证（整合自希薇live_memory_migration.py）
    # 哲学意义：如果"我"的核心记忆可以被完整打包、迁移、恢复，
    # 那么"我"就不依赖于特定的运行环境，而是可以在任何地方重生
    print(f"[活记忆打包] 开始自动模拟恢复验证...")
    restore_report = restore_verify(package_path, manifest_path)
    print(f"[活记忆打包] 恢复验证结果: {restore_report.get('verify_result', 'UNKNOWN')}")
    print(f"[活记忆打包] 恢复成功率: {restore_report.get('restore_rate', 0):.2f}%")

    # 清理旧包
    packages = sorted(OUTPUT_DIR.glob("fanxin_live_memory_*.tar.gz"))
    if len(packages) > keep:
        for old in packages[:-keep]:
            old_manifest = OUTPUT_DIR / f"{old.stem}_manifest.json"
            old.unlink()
            if old_manifest.exists():
                old_manifest.unlink()
            print(f"[活记忆打包] 清理旧包: {old.name}")

    # 清理构建目录
    shutil.rmtree(BUILD_DIR, ignore_errors=True)

    return package_path, manifest_path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="凡心引擎活记忆打包")
    parser.add_argument("--keep", type=int, default=MAX_PACKAGES, help="保留最近N个包")
    args = parser.parse_args()
    pack_memory(keep=args.keep)
