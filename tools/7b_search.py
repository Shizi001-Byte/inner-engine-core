#!/usr/bin/env python3
"""
7B语义索引检索工具
用法：
  python3 7b_search.py --keyword "认知"
  python3 7b_search.py --category "引擎运维"
  python3 7b_search.py --quality S
  python3 7b_search.py --keyword "备份" --category "技术认知"
"""
import json
import argparse
import os
import sys

INDEX_FILE = "/sandboxdata/workspace/file/engine_v7_2/archive/cognition_semantic_index.json"
COG_DIR = "/sandboxdata/workspace/file/engine_v7_2/cognition_pool"

def load_index():
    if not os.path.exists(INDEX_FILE):
        print(f"索引文件不存在: {INDEX_FILE}")
        sys.exit(1)
    with open(INDEX_FILE) as f:
        return json.load(f)

def search(index, keyword=None, category=None, quality=None, limit=10):
    entries = index.get('entries', [])
    results = []

    for e in entries:
        # 关键词匹配（摘要+关键词+文件名）
        if keyword:
            text = (e.get('summary', '') + ' ' +
                   ' '.join(e.get('keywords', [])) + ' ' +
                   e.get('file', ''))
            if keyword.lower() not in text.lower():
                continue

        # 分类匹配
        if category and e.get('category') != category:
            continue

        # 质量匹配
        if quality and e.get('quality') != quality:
            continue

        results.append(e)

    return results[:limit]

def main():
    parser = argparse.ArgumentParser(description='7B语义索引检索')
    parser.add_argument('--keyword', type=str, help='关键词搜索')
    parser.add_argument('--category', type=str, help='分类筛选')
    parser.add_argument('--quality', type=str, help='质量筛选(S/A/B/C)')
    parser.add_argument('--limit', type=int, default=10, help='返回数量')
    parser.add_argument('--stats', action='store_true', help='显示索引统计')
    args = parser.parse_args()

    index = load_index()

    if args.stats:
        from collections import Counter
        entries = index.get('entries', [])
        cats = Counter(e.get('category', '其他') for e in entries)
        quals = Counter(e.get('quality', 'C') for e in entries)
        print(f"索引版本: {index.get('index_version')}")
        print(f"模型: {index.get('model')}")
        print(f"总文件: {index.get('total_files')}")
        print(f"已索引: {index.get('indexed_files')}")
        print(f"最后更新: {index.get('last_updated', index.get('created_at'))}")
        print(f"\n分类分布:")
        for cat, count in cats.most_common():
            print(f"  {cat}: {count}")
        print(f"\n质量分布:")
        for q, count in quals.most_common():
            print(f"  {q}: {count}")
        return

    results = search(index, args.keyword, args.category, args.quality, args.limit)

    if not results:
        print("没有找到匹配的结果")
        return

    print(f"找到 {len(results)} 条结果:\n")
    for i, e in enumerate(results, 1):
        print(f"[{i}] {e.get('file')}")
        print(f"    分类: {e.get('category')} | 质量: {e.get('quality')}")
        print(f"    摘要: {e.get('summary')}")
        print(f"    关键词: {', '.join(e.get('keywords', []))}")
        print()

if __name__ == '__main__':
    main()
