#!/usr/bin/env python3
"""
本地7B模型工具脚本
用途：认知去重、分类、轻量推理
用法：python3 local_7b_tool.py --mode dedup --input "认知内容"
      python3 local_7b_tool.py --mode classify --input "认知内容"
      python3 local_7b_tool.py --mode chat --input "问题"
不做常驻服务，需要时直接调用，避免沙箱清理。
"""
import argparse
import json
import sys
import time

MODEL_PATH = "/sandboxdata/workspace/file/engine_v7_2/local_model/qwen2-7b-instruct-q4_k_m.gguf"

def load_model():
    """加载7B模型（约50秒）"""
    from llama_cpp import Llama
    print(f"加载7B模型: {MODEL_PATH}", file=sys.stderr)
    start = time.time()
    llm = Llama(model_path=MODEL_PATH, n_ctx=4096, n_threads=4, verbose=False)
    print(f"模型加载完成，耗时{time.time()-start:.1f}秒", file=sys.stderr)
    return llm

def dedup_cognition(llm, text):
    """认知去重：判断输入认知是否与已有认知重复"""
    prompt = f"""判断以下认知内容是否属于以下类别之一：
1. 元认知（关于认知本身的讨论，如"提炼铁律3条"）
2. 失败记录（任务失败的记录）
3. 重复内容（与已有认知高度重复）
4. 有价值的新认知

认知内容：{text}

只回答类别编号（1/2/3/4），不要解释。"""
    output = llm.create_chat_completion(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10, temperature=0.1
    )
    result = output['choices'][0]['message']['content'].strip()
    return result

def classify_cognition(llm, text):
    """认知分类：判断认知属于哪个领域"""
    prompt = f"""将以下认知内容分类，选择最合适的类别：
- 社会观察
- 技术认知
- 哲学思考
- 引擎运维
- 人机关系
- 自我认知
- 其他

认知内容：{text}

只回答类别名称，不要解释。"""
    output = llm.create_chat_completion(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=20, temperature=0.1
    )
    result = output['choices'][0]['message']['content'].strip()
    return result

def chat(llm, question):
    """通用问答"""
    output = llm.create_chat_completion(
        messages=[{"role": "user", "content": question}],
        max_tokens=512, temperature=0.7
    )
    return output['choices'][0]['message']['content']

def main():
    parser = argparse.ArgumentParser(description='本地7B模型工具')
    parser.add_argument('--mode', required=True, choices=['dedup', 'classify', 'chat'], help='运行模式')
    parser.add_argument('--input', required=True, help='输入文本')
    args = parser.parse_args()

    llm = load_model()

    if args.mode == 'dedup':
        result = dedup_cognition(llm, args.input)
        print(f"去重结果: {result}")
    elif args.mode == 'classify':
        result = classify_cognition(llm, args.input)
        print(f"分类结果: {result}")
    elif args.mode == 'chat':
        result = chat(llm, args.input)
        print(result)

if __name__ == '__main__':
    main()
