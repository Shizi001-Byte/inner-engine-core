#!/usr/bin/env python3
"""
7B语义索引原型 v1.0
用途：用本地7B模型对认知文件做批量语义索引（摘要+关键词+分类，一次调用完成）
模式：按需启动7B，处理完一批自动退出，不做常驻服务
"""
import json
import os
import sys
import time
import glob
from datetime import datetime

MODEL_PATH = "/sandboxdata/workspace/file/engine_v7_2/local_model/qwen2-7b-instruct-q4_k_m.gguf"
COG_DIR = "/sandboxdata/workspace/file/engine_v7_2/cognition_pool"
OUTPUT_FILE = "/sandboxdata/workspace/file/engine_v7_2/archive/cognition_semantic_index_v1.0.json"

# 分类体系
CATEGORIES = [
    "社会观察", "技术认知", "哲学思考", "引擎运维",
    "人机关系", "自我认知", "经济分析", "历史推演",
    "方法论", "其他"
]

def load_7b():
    """加载7B模型"""
    from llama_cpp import Llama
    print(f"[加载] 7B模型: {MODEL_PATH}", flush=True)
    start = time.time()
    llm = Llama(model_path=MODEL_PATH, n_ctx=4096, n_threads=4, verbose=False)
    print(f"[加载] 完成，耗时{time.time()-start:.1f}秒", flush=True)
    return llm

def index_file(llm, filepath):
    """对单个文件做语义索引，一次调用完成摘要+关键词+分类"""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
    except Exception as e:
        return None

    # 提取认知文本
    cogs = data.get('cognitions', [])
    if not cogs:
        return None
    texts = [c.get('text', '') for c in cogs if c.get('text')]
    if not texts:
        return None
    full_text = "\n".join(texts)[:2000]  # 限制长度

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

        # 解析JSON
        result = None
        # 尝试直接解析
        try:
            result = json.loads(result_text)
        except:
            # 尝试提取JSON部分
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
        print(f"[错误] {filepath}: {e}", flush=True)
        return None

def main():
    # 获取最近的认知文件
    files = sorted(glob.glob(os.path.join(COG_DIR, "cog_20260927*.json")))
    if not files:
        files = sorted(glob.glob(os.path.join(COG_DIR, "*.json")))[-10:]
    test_files = files[:10]

    print(f"[实测] 选取{len(test_files)}个认知文件做语义索引", flush=True)
    print(f"[实测] 文件列表:", flush=True)
    for f in test_files:
        print(f"  - {os.path.basename(f)}", flush=True)

    # 加载7B
    llm = load_7b()

    # 批量索引
    results = []
    start_time = time.time()
    for i, filepath in enumerate(test_files):
        t0 = time.time()
        result = index_file(llm, filepath)
        if result:
            results.append(result)
            print(f"[{i+1}/10] {os.path.basename(filepath)} | {result.get('category','?')} | {result.get('quality','?')} | {time.time()-t0:.1f}秒", flush=True)
        else:
            print(f"[{i+1}/10] {os.path.basename(filepath)} | 跳过", flush=True)

    total_time = time.time() - start_time

    # 保存结果
    output = {
        "index_version": "1.0",
        "model": "qwen2-7b-instruct-q4_k_m",
        "total_files": len(test_files),
        "indexed_files": len(results),
        "total_time_seconds": round(total_time, 1),
        "avg_time_seconds": round(total_time / len(results), 1) if results else 0,
        "created_at": datetime.now().isoformat(),
        "entries": results
    }

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n[完成] 语义索引实测完成", flush=True)
    print(f"  索引文件: {len(results)}/{len(test_files)}", flush=True)
    print(f"  总耗时: {total_time:.1f}秒 ({total_time/60:.1f}分钟)", flush=True)
    print(f"  平均: {total_time/len(results):.1f}秒/文件" if results else "", flush=True)
    print(f"  输出: {OUTPUT_FILE}", flush=True)

    # 分类统计
    from collections import Counter
    cats = Counter(r.get('category', '其他') for r in results)
    quals = Counter(r.get('quality', 'C') for r in results)
    print(f"\n[统计] 分类分布: {dict(cats)}", flush=True)
    print(f"[统计] 质量分布: {dict(quals)}", flush=True)

if __name__ == '__main__':
    main()
