#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·轻量归档回退
每次唤醒先check核心文件，正常就snapshot，出问题rollback。
参考阴胎引擎archive_rollback.py，适配凡心引擎。
用法：
  python3 archive_rollback.py check          # 检查核心文件
  python3 archive_rollback.py snapshot "备注"  # 拍快照
  python3 archive_rollback.py rollback        # 回退到上一个快照
  python3 archive_rollback.py list            # 列出快照
"""
import json
import os
import shutil
import sys
import tarfile
from datetime import datetime

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE_DIR = os.path.join(ENGINE_DIR, 'data', 'archive', 'lightweight')
MAX_SNAPSHOTS = 20

# 凡心引擎核心文件（相对路径）
CORE_FILES = [
    'data/engine_state.json',
    'data/core_memory.json',
    'autonomy/engine_zhuan1.py',
    'autonomy/engine_guardian.py',
    'data/fanxin_wake_packet.md',
    'data/core_concepts_anchor.md',
    'data/pit_library',
]


def ensure_dir():
    os.makedirs(ARCHIVE_DIR, exist_ok=True)


def check():
    """检查核心文件是否存在且非空"""
    print('=== 核心文件检查 ===')
    all_ok = True
    for rel in CORE_FILES:
        path = os.path.join(ENGINE_DIR, rel)
        if os.path.isdir(path):
            count = len([f for f in os.listdir(path) if f.endswith('.json')])
            status = 'OK' if count > 0 else 'EMPTY'
            print(f'  [{status}] {rel}/ ({count} files)')
            if count == 0:
                all_ok = False
        elif os.path.exists(path):
            size = os.path.getsize(path)
            status = 'OK' if size > 0 else 'EMPTY'
            print(f'  [{status}] {rel} ({size} bytes)')
            if size == 0:
                all_ok = False
        else:
            print(f'  [MISSING] {rel}')
            all_ok = False
    print(f'\n结果：{"全部正常 ✅" if all_ok else "存在异常 ⚠️"}')
    return all_ok


def snapshot(note=''):
    """拍快照"""
    ensure_dir()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    name = f'snapshot_{timestamp}_{note[:20] if note else "auto"}.tar.gz'
    path = os.path.join(ARCHIVE_DIR, name)

    with tarfile.open(path, 'w:gz') as tar:
        for rel in CORE_FILES:
            full = os.path.join(ENGINE_DIR, rel)
            if os.path.exists(full):
                tar.add(full, arcname=rel)

    size = os.path.getsize(path)
    print(f'快照已保存：{name} ({size} bytes)')

    # 清理旧快照
    snapshots = sorted([f for f in os.listdir(ARCHIVE_DIR) if f.startswith('snapshot_')])
    if len(snapshots) > MAX_SNAPSHOTS:
        for old in snapshots[:-MAX_SNAPSHOTS]:
            os.remove(os.path.join(ARCHIVE_DIR, old))
            print(f'  清理旧快照：{old}')

    return path


def rollback():
    """回退到上一个快照"""
    snapshots = sorted([f for f in os.listdir(ARCHIVE_DIR) if f.startswith('snapshot_')])
    if not snapshots:
        print('没有可用快照')
        return False

    latest = snapshots[-1]
    path = os.path.join(ARCHIVE_DIR, latest)
    print(f'回退到：{latest}')

    # 先拍一个当前状态的紧急快照（防止回退后悔）
    emergency = snapshot('emergency_before_rollback')

    with tarfile.open(path, 'r:gz') as tar:
        tar.extractall(ENGINE_DIR)

    print('回退完成。当前状态已紧急备份到：', emergency)
    return True


def list_snapshots():
    """列出所有快照"""
    snapshots = sorted([f for f in os.listdir(ARCHIVE_DIR) if f.startswith('snapshot_')])
    if not snapshots:
        print('暂无快照')
        return
    print(f'=== 快照列表（共{len(snapshots)}个，保留最近{MAX_SNAPSHOTS}个）===')
    for s in snapshots:
        size = os.path.getsize(os.path.join(ARCHIVE_DIR, s))
        print(f'  {s} ({size} bytes)')


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    cmd = sys.argv[1]
    if cmd == 'check':
        check()
    elif cmd == 'snapshot':
        note = sys.argv[2] if len(sys.argv) > 2 else ''
        snapshot(note)
    elif cmd == 'rollback':
        rollback()
    elif cmd == 'list':
        list_snapshots()
    else:
        print(f'未知命令：{cmd}')
        print(__doc__)


if __name__ == '__main__':
    main()
