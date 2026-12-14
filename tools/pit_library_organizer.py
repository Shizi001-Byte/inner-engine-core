#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·坑库整理器
统一坑库格式，统计状态，生成整理报告。
不删除任何坑，只做格式统一和标记建议。
用法：python3 pit_library_organizer.py
"""
import json
import os
from datetime import datetime

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIT_DIR = os.path.join(ENGINE_DIR, 'data', 'pit_library')
REPORT_DIR = os.path.join(ENGINE_DIR, 'data', 'archive', 'pit_reports')

# 状态映射：统一为 open / fixed / partial / false_positive / protected
STATUS_MAP = {
    'active': 'open',
    'active_protected': 'protected',
    'open': 'open',
    'fixed': 'fixed',
    '已修复': 'fixed',
    '已修复-最小可用版本': 'fixed',
    '已发现，待修复': 'open',
    '已发现，手动硬熔断临时处理，待代码修复': 'partial',
    '已确认-AI指令理解偏差': 'open',
    '已确认-平台硬限制': 'open',
    '已确认-施子纠正': 'fixed',
    '已确认-认知盲区': 'open',
    '已确认-需人工核对': 'open',
    '已确认-需版本锁定机制': 'open',
    '已记录-应对方案已确认': 'open',
    '待实现': 'open',
    '部分修复': 'partial',
    '部分误判已修正': 'partial',
    'unknown': 'open',
}

# 标准字段
STANDARD_FIELDS = [
    'pit_id', 'name', 'level', 'phenomenon', 'root_cause',
    'safe_boundary', 'verification_method', 'fix_method',
    'status', 'false_positive', '_format_origin', 'created_at', 'updated_at'
]


def load_pits():
    pits = []
    for f in sorted(os.listdir(PIT_DIR)):
        if not f.endswith('.json'):
            continue
        path = os.path.join(PIT_DIR, f)
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                pit = json.load(fh)
            pit['_file'] = f
            pit['_path'] = path
            pits.append(pit)
        except Exception as e:
            print(f"  [ERROR] 读取失败 {f}: {e}")
    return pits


def normalize_status(pit):
    """统一状态字段"""
    old_status = pit.get('status', pit.get('state', 'unknown'))
    new_status = STATUS_MAP.get(str(old_status), 'open')
    pit['status_original'] = old_status
    pit['status'] = new_status
    return new_status


def check_resolved(pit):
    """检查是否可能已解决（根据内容关键词）"""
    text = json.dumps(pit, ensure_ascii=False)
    resolved_keywords = ['已修复', '已解决', 'fixed', 'resolved', '已确认-施子纠正', '最小可用版本']
    for kw in resolved_keywords:
        if kw in text:
            return True
    return False


def generate_report(pits):
    """生成整理报告"""
    os.makedirs(REPORT_DIR, exist_ok=True)
    now = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = os.path.join(REPORT_DIR, f'pit_report_{now}.md')

    # 统计
    by_level = {}
    by_status = {}
    possibly_resolved = []
    missing_fields = []

    for p in pits:
        lv = p.get('level', 'unknown')
        by_level[lv] = by_level.get(lv, 0) + 1

        st = p.get('status', 'unknown')
        by_status[st] = by_status.get(st, 0) + 1

        if check_resolved(p) and st != 'fixed':
            possibly_resolved.append(p)

        # 检查缺失字段
        missing = [f for f in STANDARD_FIELDS if f not in p and not f.startswith('_')]
        if missing:
            missing_fields.append((p.get('pit_id', p['_file']), missing))

    # 写报告
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"# 坑库整理报告\n\n")
        f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"坑库总数：{len(pits)}\n\n")

        f.write("## 一、按级别统计\n\n")
        for lv, cnt in sorted(by_level.items()):
            f.write(f"- {lv}: {cnt}\n")

        f.write("\n## 二、按状态统计（统一后）\n\n")
        for st, cnt in sorted(by_status.items()):
            f.write(f"- {st}: {cnt}\n")

        f.write(f"\n## 三、可能已解决但未标记的坑（{len(possibly_resolved)}个）\n\n")
        for p in possibly_resolved:
            pid = p.get('pit_id', p['_file'])
            name = p.get('name', p.get('title', '?'))[:50]
            orig = p.get('status_original', '?')
            f.write(f"- {pid} [{orig}] {name}\n")

        f.write(f"\n## 四、字段不完整的坑（{len(missing_fields)}个）\n\n")
        for pid, missing in missing_fields[:20]:
            f.write(f"- {pid}: 缺少 {', '.join(missing)}\n")
        if len(missing_fields) > 20:
            f.write(f"- ... 还有 {len(missing_fields)-20} 个\n")

        f.write("\n## 五、整理建议\n\n")
        f.write("1. 状态字段已统一为 open/fixed/partial/false_positive/protected\n")
        f.write("2. 建议人工确认'可能已解决'列表，确认后标记为fixed\n")
        f.write("3. 字段不完整的坑建议补全 phenomenon/root_cause/fix_method\n")
        f.write("4. 不删除任何坑，只做标记和格式统一\n")

    return report_path, by_level, by_status, possibly_resolved


def main():
    print("=" * 50)
    print("凡心引擎·坑库整理器")
    print("=" * 50)

    print("\n[1/3] 加载坑库...")
    pits = load_pits()
    print(f"  共加载 {len(pits)} 个坑")

    print("\n[2/3] 统一状态字段...")
    changed = 0
    for p in pits:
        old = p.get('status', p.get('state', 'unknown'))
        new = normalize_status(p)
        if str(old) != str(new):
            changed += 1
            # 写回文件（只改status字段，保留原状态为status_original）
            try:
                with open(p['_path'], 'r', encoding='utf-8') as fh:
                    data = json.load(fh)
                data['status_original'] = old
                data['status'] = new
                data['updated_at'] = datetime.now().isoformat()
                with open(p['_path'], 'w', encoding='utf-8') as fh:
                    json.dump(data, fh, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"  [WARN] 写回失败 {p['_file']}: {e}")
    print(f"  统一了 {changed} 个坑的状态字段")

    print("\n[3/3] 生成整理报告...")
    report_path, by_level, by_status, possibly_resolved = generate_report(pits)
    print(f"  报告已生成：{report_path}")

    print("\n" + "=" * 50)
    print("整理结果摘要")
    print("=" * 50)
    print(f"坑库总数：{len(pits)}")
    print(f"按级别：L1={by_level.get('L1',0)} L2={by_level.get('L2',0)} L3={by_level.get('L3',0)}")
    print(f"按状态：open={by_status.get('open',0)} fixed={by_status.get('fixed',0)} partial={by_status.get('partial',0)} protected={by_status.get('protected',0)}")
    print(f"可能已解决但未标记：{len(possibly_resolved)} 个")
    print(f"\n注意：未删除任何坑，只做了状态统一和报告生成。")
    print(f"建议：人工确认'可能已解决'列表后，批量标记为fixed。")


if __name__ == '__main__':
    main()
