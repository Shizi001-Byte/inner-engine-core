#!/usr/bin/env python3
"""
7B自动索引接入脚本 v1.0
用途：被引擎阴期任务调用，自动索引最近产出的认知文件
特点：轻量、快速、只处理新文件、处理完自动退出
"""
import json
import os
import sys
import time
import glob
from datetime import datetime, timedelta

MODEL_PATH = "/sandboxdata/workspace/file/engine_v7_2/local_model/qwen2-7b-instruct-q4_k_m.gguf"
COG_DIR = "/sandboxdata/workspace/file/engine_v7_2/cognition_pool"
INDEX_FILE = "/sandboxdata/workspace/file/engine_v7_2/archive/cognition_semantic_index.json"
PROGRESS_FILE = "/sandboxdata/workspace/file/engine_v7_2/archive/index_progress.json"

CATEGORIES = [
    "社会观察", "技术认知", "哲学思考", "引擎运维",
    "人机关系", "自我认知", "经济分析", "历史推演",
    "方法论", "其他"
]

def main():
    # 加载进度
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE) as f:
            progress = json.load(f)
    else:
        progress = {"indexed_files": [], "total_indexed": 0}

    indexed_set = set(progress.get('indexed_files', []))

    # 只处理最近24小时的新文件
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
    pattern = os.path.join(COG_DIR, "cog_*.json")
    all_files = sorted(glob.glob(pattern))
    new_files = [f for f in all_files
                 if os.path.basename(f).split('_')[1] >= yesterday
                 and os.path.basename(f) not in indexed_set]

    if not new_files:
        print("[自动索引] 没有新文件需要索引", flush=True)
        return

    # 每次最多处理20个，避免阴期任务超时
    batch_files = new_files[:20]
    print(f"[自动索引] 发现{len(new_files)}个新文件，本批处理{len(batch_files)}个", flush=True)

    # 加载7B
    try:
        from llama_cpp import Llama
        llm = Llama(model_path=MODEL_PATH, n_ctx=4096, n_threads=4, verbose=False)
    except Exception as e:
        print(f"[自动索引] 7B加载失败: {e}", flush=True)
        return

    # 加载索引
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE) as f:
            index = json.load(f)
    else:
        index = {"index_version": "1.0", "model": "qwen2-7b-instruct-q4_k_m",
                 "total_files": 0, "indexed_files": 0, "entries": [],
                 "created_at": datetime.now().isoformat()}

    # 处理
    results = []
    for filepath in batch_files:
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            cogs = data.get('cognitions', [])
            texts = [c.get('text', '') for c in cogs if c.get('text')]
            if not texts:
                continue
            full_text = "\n".join(texts)[:2000]

            prompt = f"""对以下认知内容做语义索引，严格按JSON输出：
{full_text}
{{"summary": "不超过80字摘要", "keywords": ["关键词1","关键词2","关键词3"], "category": "从{'/'.join(CATEGORIES)}选一个", "quality": "S/A/B/C"}}"""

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
            results.append(result)
            progress['indexed_files'].append(os.path.basename(filepath))

        except Exception as e:
            print(f"[自动索引] 错误: {e}", flush=True)

    # 保存
    index['entries'].extend(results)
    index['indexed_files'] = len(progress['indexed_files'])
    index['last_updated'] = datetime.now().isoformat()

    with open(INDEX_FILE, 'w') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

    print(f"[自动索引] 完成: {len(results)}个文件, 累计{len(progress['indexed_files'])}个", flush=True)

if __name__ == '__main__':
    main()
