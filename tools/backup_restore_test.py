#!/usr/bin/env python3
"""
备份恢复测试脚本——观尘子方法论落地
每周运行一次，验证核心文件的可恢复性。
独立脚本，不改动引擎主代码，零风险。
"""
import json, os, sys, time, shutil, hashlib, random, traceback
from datetime import datetime
from pathlib import Path

ENGINE_DIR = Path(__file__).parent.parent
TEST_DIR = ENGINE_DIR / "data" / "backup_restore_test"
REPORT_FILE = ENGINE_DIR / "data" / "backup_restore_report.json"

def file_md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

def test_json_file(name, path, required_keys=None):
    """测试JSON文件的可恢复性：复制→读取→关键字段验证"""
    result = {"name": name, "path": str(path)}
    if not path.exists():
        result["status"] = "skip"
        result["reason"] = "文件不存在"
        return result
    
    try:
        with open(path) as f:
            original = json.load(f)
        
        # 模拟恢复：复制到测试目录再读回
        TEST_DIR.mkdir(parents=True, exist_ok=True)
        tmp = TEST_DIR / f"restore_{int(time.time())}_{path.name}"
        shutil.copy2(path, tmp)
        
        with open(tmp) as f:
            restored = json.load(f)
        
        # 验证
        checks = {"parse_success": True, "type_match": type(original) == type(restored)}
        if required_keys and isinstance(restored, dict):
            for k in required_keys:
                checks[f"has_{k}"] = k in restored
        
        all_pass = all(checks.values())
        result["status"] = "pass" if all_pass else "fail"
        result["checks"] = checks
        result["size_kb"] = round(path.stat().st_size / 1024, 1)
        result["md5"] = file_md5(path)
        
        if isinstance(restored, dict):
            result["top_keys"] = list(restored.keys())[:10]
        
        tmp.unlink(missing_ok=True)
        return result
    except Exception as e:
        result["status"] = "fail"
        result["error"] = str(e)
        result["traceback"] = traceback.format_exc()
        return result

def test_cognition_pool():
    """测试认知池：抽样5个文件验证可恢复性+语义索引一致性"""
    cog_dir = ENGINE_DIR / "cognition_pool"
    idx_file = cog_dir / "_semantic_index.json"
    
    if not idx_file.exists():
        return {"name": "认知池", "status": "skip", "reason": "语义索引不存在"}
    
    with open(idx_file) as f:
        idx = json.load(f)
    
    total = idx.get("total_cognitions", 0)
    cog_list = idx.get("cognitions", [])
    
    # 随机抽样5个认知文件验证（不强制字段，只检查JSON可解析）
    samples = random.sample(cog_list, min(5, len(cog_list)))
    sample_results = []
    for s in samples:
        fpath = cog_dir / s.get("file", "")
        r = test_json_file(f"认知抽样:{s.get('file','?')}", fpath)
        sample_results.append(r)
    
    pass_count = sum(1 for r in sample_results if r["status"] == "pass")
    all_pass = pass_count == len(sample_results)
    
    # 检查索引与文件一致性：索引中列出的文件是否都存在
    missing_files = 0
    for s in cog_list[:100]:  # 只检查前100个，避免太慢
        fpath = cog_dir / s.get("file", "")
        if not fpath.exists():
            missing_files += 1
    
    return {
        "name": "认知池", "status": "pass" if all_pass else "fail",
        "total_cognitions": total,
        "s_count": idx.get("by_grade", {}).get("S", 0),
        "sampled": len(samples), "sampled_pass": pass_count,
        "missing_in_first100": missing_files,
        "sample_details": sample_results
    }

def test_pit_library():
    """测试坑库：找最新的pit_review文件验证"""
    pit_dir = ENGINE_DIR / "assets" / "yin_period"
    if not pit_dir.exists():
        return {"name": "坑库", "status": "skip", "reason": "目录不存在"}
    
    pit_files = sorted(pit_dir.glob("pit_review_*.json"), reverse=True)
    if not pit_files:
        return {"name": "坑库", "status": "skip", "reason": "未找到pit_review文件"}
    
    latest = pit_files[0]
    r = test_json_file(f"坑库(最新):{latest.name}", latest)
    return r

def main():
    print("=" * 60)
    print("备份恢复测试——观尘子方法论落地")
    print(f"测试时间: {datetime.now().isoformat()}")
    print("=" * 60)
    
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    
    results = []
    
    # 1. engine_state.json（最核心文件）—— 用实际存在的字段
    r = test_json_file("engine_state.json", ENGINE_DIR / "data" / "engine_state.json",
                       ["zhuan_count", "current_zhuan_tasks", "total_completed"])
    results.append(r)
    
    # 2. 认知池
    results.append(test_cognition_pool())
    
    # 3. 坑库
    results.append(test_pit_library())
    
    # 4. archive_index.json（归档索引）
    r = test_json_file("archive_index.json", ENGINE_DIR / "data" / "archive_index.json")
    results.append(r)
    
    # 5. core_memory.json（核心记忆）
    r = test_json_file("core_memory.json", ENGINE_DIR / "data" / "core_memory.json")
    results.append(r)
    
    # 汇总
    pass_count = sum(1 for r in results if r["status"] == "pass")
    fail_count = sum(1 for r in results if r["status"] == "fail")
    skip_count = sum(1 for r in results if r["status"] == "skip")
    
    print()
    for r in results:
        icon = "✅" if r["status"] == "pass" else "❌" if r["status"] == "fail" else "⏭️"
        print(f"{icon} {r['name']}: {r['status']}")
        if r["status"] == "pass":
            extras = []
            for k in ["size_kb", "total_cognitions", "s_count", "sampled_pass", "md5"]:
                if k in r:
                    extras.append(f"{k}={r[k]}")
            if extras:
                print(f"   {', '.join(extras)}")
        elif r["status"] == "fail":
            print(f"   error: {r.get('error', r.get('reason', '未知'))}")
            if "checks" in r:
                failed_checks = [k for k, v in r["checks"].items() if not v]
                if failed_checks:
                    print(f"   失败检查项: {failed_checks}")
    
    print()
    print("=" * 60)
    print(f"汇总: ✅通过{pass_count} ❌失败{fail_count} ⏭️跳过{skip_count}")
    overall = "PASS" if fail_count == 0 else "FAIL"
    print(f"整体状态: {overall}")
    print("=" * 60)
    
    # 保存报告
    report = {
        "test_time": datetime.now().isoformat(),
        "overall": overall,
        "pass_count": pass_count, "fail_count": fail_count, "skip_count": skip_count,
        "results": results,
    }
    with open(REPORT_FILE, 'w') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\n报告已保存: {REPORT_FILE}")
    
    # 清理
    shutil.rmtree(TEST_DIR, ignore_errors=True)
    
    return 0 if fail_count == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
