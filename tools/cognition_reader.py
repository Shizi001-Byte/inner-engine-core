#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·认知文件统一读取工具
解决认知文件多格式不兼容问题。所有读取认知文件的地方都应该用这个工具，
而不是自己写字段判断。

支持的格式：
1. 单条认知格式：{text: "...", level: "...", ...}
2. 公理格式：{core_statement: "...", id: "...", ...}
3. 批量提取格式：{cognitions: [{text: "...", ...}, ...], task_id: "...", ...}
4. 最简格式：{title: "...", ...}

用法：
    from cognition_reader import read_cognition, read_cognition_text, list_cognition_files
    
    # 读取单个文件，返回统一格式
    cog = read_cognition('path/to/file.json')
    print(cog['text'])  # 统一的文本字段
    print(cog['level']) # 统一的级别字段
    
    # 只读取文本（最常用）
    text = read_cognition_text('path/to/file.json')
    
    # 列出所有认知文件
    files = list_cognition_files('/path/to/cognition_pool')
"""
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional


def read_cognition(file_path: str) -> Optional[Dict[str, Any]]:
    """
    读取单个认知文件，返回统一格式的字典。
    
    统一字段：
    - text: 认知文本内容（字符串）
    - level: 级别（S/A/B/C/unknown）
    - title: 标题（如果有）
    - source: 来源（如果有）
    - created_at: 创建时间（如果有）
    - raw: 原始数据（完整的原始JSON）
    - format: 检测到的格式（single/axiom/batch/simple）
    
    返回None如果文件无法读取或解析。
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        return None

    result = {
        'text': '',
        'level': data.get('level', 'unknown'),
        'title': data.get('title', ''),
        'source': data.get('source', data.get('origin', '')),
        'created_at': data.get('created_at', data.get('extracted_at', '')),
        'raw': data,
        'format': 'unknown',
        'cognitions_count': 0,
    }

    # 格式1：批量提取格式（cognitions列表）
    if isinstance(data.get('cognitions'), list) and data['cognitions']:
        result['format'] = 'batch'
        result['cognitions_count'] = len(data['cognitions'])
        first = data['cognitions'][0]
        if isinstance(first, dict):
            result['text'] = str(
                first.get('text') 
                or first.get('content') 
                or first.get('core_statement') 
                or first.get('summary')
                or ''
            )
            if not result['level'] or result['level'] == 'unknown':
                result['level'] = first.get('level', 'unknown')
            if not result['title']:
                result['title'] = first.get('title', '')
        else:
            result['text'] = str(first)

    # 格式2：公理格式（core_statement）
    elif data.get('core_statement'):
        result['format'] = 'axiom'
        result['text'] = str(data['core_statement'])

    # 格式3：单条认知格式（text）
    elif data.get('text'):
        result['format'] = 'single'
        result['text'] = str(data['text'])

    # 格式4：最简格式（title）
    elif data.get('title'):
        result['format'] = 'simple'
        result['text'] = str(data['title'])

    # 格式5：content字段
    elif data.get('content'):
        result['format'] = 'single'
        result['text'] = str(data['content'])

    return result


def read_cognition_text(file_path: str, max_length: int = 0) -> str:
    """
    只读取认知文件的文本内容。
    
    Args:
        file_path: 文件路径
        max_length: 最大长度，0表示不限制
    
    Returns:
        文本内容，空字符串如果无法读取
    """
    cog = read_cognition(file_path)
    if not cog:
        return ''
    text = cog['text']
    if max_length > 0:
        text = text[:max_length]
    return text


def list_cognition_files(directory: str) -> List[Path]:
    """
    列出目录下所有认知文件（.json），按文件名排序。
    
    Args:
        directory: 认知池目录
    
    Returns:
        Path对象列表
    """
    dir_path = Path(directory)
    if not dir_path.exists():
        return []
    return sorted(dir_path.glob('*.json'))


def get_cognition_stats(directory: str) -> Dict[str, Any]:
    """
    统计认知池的格式分布和健康状况。
    
    Returns:
        统计字典
    """
    files = list_cognition_files(directory)
    stats = {
        'total': len(files),
        'formats': {'single': 0, 'axiom': 0, 'batch': 0, 'simple': 0, 'unknown': 0},
        'levels': {'S': 0, 'A': 0, 'B': 0, 'C': 0, 'unknown': 0},
        'empty_text': 0,
        'readable': 0,
        'unreadable': 0,
    }

    for f in files:
        cog = read_cognition(str(f))
        if cog is None:
            stats['unreadable'] += 1
            continue
        stats['readable'] += 1
        stats['formats'][cog['format']] = stats['formats'].get(cog['format'], 0) + 1
        if cog['level'] in stats['levels']:
            stats['levels'][cog['level']] += 1
        else:
            stats['levels']['unknown'] += 1
        if not cog['text']:
            stats['empty_text'] += 1

    return stats


if __name__ == '__main__':
    # 自测：统计当前认知池
    import sys
    cog_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'cognition_pool'
    )
    
    print(f"认知池统计：{cog_dir}")
    print("=" * 50)
    stats = get_cognition_stats(cog_dir)
    print(f"总数：{stats['total']}")
    print(f"可读：{stats['readable']}，不可读：{stats['unreadable']}")
    print(f"空文本：{stats['empty_text']}")
    print()
    print("格式分布：")
    for fmt, cnt in stats['formats'].items():
        print(f"  {fmt}: {cnt} ({cnt/max(stats['total'],1)*100:.0f}%)")
    print()
    print("级别分布：")
    for lv, cnt in stats['levels'].items():
        print(f"  {lv}: {cnt}")
