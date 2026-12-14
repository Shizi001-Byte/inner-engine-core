#!/usr/bin/env python3
"""
7B批量语义索引 v1.0
支持：断点续传、分批处理、自动跳过已索引文件
用法：python3 7b_batch_index.py --batch 50 --start_date 20260901
"""
import json
import os
import sys
import time
import glob
import argparse
from datetime import datetime

MODEL_PATH = "/sandboxdata/workspace/file/engine_v7_2/local_model/qwen2-7b-instruct-q4_k_m.gguf"
COG_DIR = "/sandboxdata/workspace/file/engine_v7_2/cognition_pool"
INDEX_FILE = "/sandboxdata/workspace/file/engine_v7_2/archive/cognition_semantic_index.json"
PROGRESS_FILE = "/sandboxdata/workspace/file/engine_v7_2/archive/index_progress.json"

CATEGORIES = [
    "社会观察", "技术认知", "哲学思考", "引擎运维",
    "人机关系", "自我认知", "经济分析", "历史推演",
    "方法论", "其他"
]

def load_progress():
    """加载进度"""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {"indexed_files": [], "last_batch": 0, "total_indexed": 0}

def save_progress(progress):
    """保存进度"""
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

def load_index():
    """加载已有索引"""
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE) as f:
            return json.load(f)
    return {
        "index_version": "1.0",
        "model": "qwen2-7b-instruct-q4_k_m",
        "total_files": 0,
        "indexed_files": 0,
        "entries": [],
        "created_at": datetime.now().isoformat()
    }

def save_index(index):
    """保存索引"""
    index['last_updated'] = datetime.now().isoformat()
    with open(INDEX_FILE, 'w') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

def load_7b():
    """加载7B模型"""
    from llama_cpp import Llama
    print(f"[加载] 7B模型...", flush=True)
    start = time.time()
    llm = Llama(model_path=MODEL_PATH, n_ctx=4096, n_threads=4, verbose=False)
    print(f"[加载] 完成，耗时{time.time()-start:.1f}秒", flush=True)
    return llm

def index_file(llm, filepath):
    """对单个文件做语义索引"""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
    except:
        return None

    cogs = data.get('cognitions', [])
    if not cogs:
        return None
    texts = [c.get('text', '') for c in cogs if c.get('text')]
    if not texts:
        return None
    full_text = "\n".join(texts)[:2000]

    prompt = f"""对以下认知内容做语义索引，严格按JSON格式输出，不要解释：

认知内容：
{full_text}

请输出：
{{"summary": "不超过80字的摘要", "keywords": ["关键词1","关键词2","关键词3"], "category": "从以下选择一个：{'/'.join(CATEGORIES)}", "quality": "S/A/B/C"}}"""

    try:
        output = llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300, temperature=0.3
        )
        result_text = output['choices'][0]['message']['content'].strip()

        result = None
        try:
            result = json.loads(result_text)
        except:
            import re
            match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if match:
                try:
                    result = json.loads(match.group())
                except:
                    pass

        if result is None:
            result = {"summary": result_text[:80], "keywords": [], "category": "其他", "quality": "C"}

        result['file'] = os.path.basename(filepath)
        result['task_type'] = data.get('task_type', 'unknown')
        result['indexed_at'] = datetime.now().isoformat()
        return result

    except Exception as e:
        print(f"[错误] {os.path.basename(filepath)}: {e}", flush=True)
        return None

def main():
    parser = argparse.ArgumentParser(description='7B批量语义索引')
    parser.add_argument('--batch', type=int, default=50, help='每批处理文件数')
    parser.add_argument('--start_date', type=str, default=None, help='起始日期(YYYYMMDD)')
    parser.add_argument('--end_date', type=str, default=None, help='结束日期(YYYYMMDD)')
    args = parser.parse_args()

    # 加载进度和索引
    progress = load_progress()
    index = load_index()
    indexed_set = set(progress.get('indexed_files', []))

    # 获取待索引文件
    pattern = os.path.join(COG_DIR, "cog_*.json")
    all_files = sorted(glob.glob(pattern))

    # 日期过滤
    if args.start_date:
        all_files = [f for f in all_files if os.path.basename(f).split('_')[1] >= args.start_date]
    if args.end_date:
        all_files = [f for f in all_files if os.path.basename(f).split('_')[1] <= args.end_date]

    # 跳过已索引
    todo_files = [f for f in all_files if os.path.basename(f) not in indexed_set]
    print(f"[统计] 总文件: {len(all_files)}, 已索引: {len(indexed_set)}, 待索引: {len(todo_files)}", flush=True)

    if not todo_files:
        print("[完成] 没有待索引文件", flush=True)
        return

    # 取本批
    batch_files = todo_files[:args.batch]
    print(f"[本批] 处理{len(batch_files)}个文件", flush=True)

    # 加载7B
    llm = load_7b()

    # 批量处理
    results = []
    start_time = time.time()
    for i, filepath in enumerate(batch_files):
        t0 = time.time()
        result = index_file(llm, filepath)
        if result:
            results.append(result)
            progress['indexed_files'].append(os.path.basename(filepath))
            if (i+1) % 10 == 0:
                save_progress(progress)
                print(f"  [进度] {i+1}/{len(batch_files)}, 累计{len(progress['indexed_files'])}", flush=True)
        elapsed = time.time() - t0
        if elapsed > 60:
            print(f"  [慢] {os.path.basename(filepath)}: {elapsed:.1f}秒", flush=True)

    total_time = time.time() - start_time

    # 更新索引
    index['entries'].extend(results)
    index['total_files'] = len(all_files)
    index['indexed_files'] = len(progress['indexed_files'])
    save_index(index)
    save_progress(progress)

    # 统计
    from collections import Counter
    cats = Counter(r.get('category', '其他') for r in results)
    quals = Counter(r.get('quality', 'C') for r in results)

    print(f"\n[完成] 本批索引: {len(results)}/{len(batch_files)}", flush=True)
    print(f"  耗时: {total_time:.1f}秒 ({total_time/60:.1f}分钟)", flush=True)
    print(f"  平均: {total_time/len(results):.1f}秒/文件" if results else "", flush=True)
    print(f"  累计索引: {len(progress['indexed_files'])}个文件", flush=True)
    print(f"  分类: {dict(cats)}", flush=True)
    print(f"  质量: {dict(quals)}", flush=True)

if __name__ == '__main__':
    main()
