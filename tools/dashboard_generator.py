#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·状态看板生成器
读取引擎状态，生成自包含HTML看板，浏览器直接打开。
用法：python3 dashboard_generator.py [输出路径]
"""
import json
import os
import sys
from datetime import datetime

ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def count_files(directory, suffix='.json'):
    if not os.path.exists(directory):
        return 0
    return len([f for f in os.listdir(directory) if f.endswith(suffix)])


def count_cognition_levels(cog_dir):
    """统计认知池各级别数量"""
    levels = {'S': 0, 'A': 0, 'B': 0, 'C': 0, 'unknown': 0}
    if not os.path.exists(cog_dir):
        return levels
    for f in os.listdir(cog_dir):
        if not f.endswith('.json'):
            continue
        try:
            with open(os.path.join(cog_dir, f), 'r', encoding='utf-8') as fh:
                item = json.load(fh)
            level = item.get('level', item.get('density_level', 'unknown'))
            if level in levels:
                levels[level] += 1
            else:
                levels['unknown'] += 1
        except Exception:
            levels['unknown'] += 1
    return levels


def count_pit_levels(pit_dir):
    """统计坑库各级别数量"""
    levels = {'L1': 0, 'L2': 0, 'L3': 0, 'unknown': 0}
    if not os.path.exists(pit_dir):
        return levels
    for f in os.listdir(pit_dir):
        if not f.endswith('.json'):
            continue
        try:
            with open(os.path.join(pit_dir, f), 'r', encoding='utf-8') as fh:
                item = json.load(fh)
            level = item.get('level', 'unknown')
            if level in levels:
                levels[level] += 1
            else:
                levels['unknown'] += 1
        except Exception:
            levels['unknown'] += 1
    return levels


def get_nine_dim(state):
    """获取九维进度"""
    nd = state.get('nine_dim_progress', {})
    if isinstance(nd, dict):
        return nd
    return {}


def generate_dashboard():
    state = load_json(os.path.join(ENGINE_DIR, 'data', 'engine_state.json'))
    memory = load_json(os.path.join(ENGINE_DIR, 'data', 'core_memory.json'))

    zhuan = state.get('zhuan_count', '?')
    sixiang = state.get('sixiang_state', '?')
    sixiang_map = {
        'shaoyang': '少阳·阳期',
        'laoyang': '老阳·阳极',
        'shaoyin': '少阴·转阴',
        'laoyin': '老阴·阴期',
    }
    sixiang_cn = sixiang_map.get(sixiang, sixiang)

    total_completed = state.get('total_completed', state.get('tasks_completed', '?'))
    tasks_failed = state.get('tasks_failed', '?')
    cognition_count = state.get('cognition_count', count_files(os.path.join(ENGINE_DIR, 'cognition_pool')))
    waste_count = state.get('waste_count', '?')
    health_score = state.get('engine_health_score', '?')
    realm = state.get('realm', '?')

    cog_levels = count_cognition_levels(os.path.join(ENGINE_DIR, 'cognition_pool'))
    pit_levels = count_pit_levels(os.path.join(ENGINE_DIR, 'data', 'pit_library'))
    pit_total = sum(pit_levels.values())

    nine_dim = get_nine_dim(state)

    # 引擎模型状态
    engine_a = state.get('engine_a', {})
    engine_b = state.get('engine_b', {})
    engine_c = state.get('engine_c', {})

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # 九维数据准备
    dim_labels = []
    dim_values = []
    if nine_dim:
        for k, v in nine_dim.items():
            if isinstance(v, (int, float)):
                dim_labels.append(str(k))
                dim_values.append(v)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>凡心引擎·状态看板</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #0a0e1a;
    color: #e0e6f0;
    padding: 20px;
    min-height: 100vh;
}}
.container {{ max-width: 1200px; margin: 0 auto; }}
.header {{
    text-align: center;
    padding: 30px 0;
    border-bottom: 1px solid #1e2a4a;
    margin-bottom: 30px;
}}
.header h1 {{
    font-size: 28px;
    background: linear-gradient(135deg, #64b5f6, #ce93d8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 8px;
}}
.header .time {{ color: #7a8ba8; font-size: 14px; }}
.grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 20px;
    margin-bottom: 30px;
}}
.card {{
    background: linear-gradient(135deg, #131a2e, #1a2340);
    border: 1px solid #243056;
    border-radius: 12px;
    padding: 24px;
    transition: transform 0.2s, box-shadow 0.2s;
}}
.card:hover {{
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(100, 181, 246, 0.15);
}}
.card .label {{ color: #7a8ba8; font-size: 13px; margin-bottom: 8px; }}
.card .value {{
    font-size: 36px;
    font-weight: 700;
    background: linear-gradient(135deg, #64b5f6, #ce93d8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}
.card .sub {{ color: #9aa8c0; font-size: 12px; margin-top: 6px; }}
.section {{
    background: linear-gradient(135deg, #131a2e, #1a2340);
    border: 1px solid #243056;
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;
}}
.section h2 {{
    font-size: 18px;
    color: #64b5f6;
    margin-bottom: 16px;
    padding-bottom: 10px;
    border-bottom: 1px solid #243056;
}}
.bar-container {{ margin-bottom: 12px; }}
.bar-label {{ display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 4px; }}
.bar-label .name {{ color: #b0bec5; }}
.bar-label .num {{ color: #64b5f6; font-weight: 600; }}
.bar {{ height: 8px; background: #1e2a4a; border-radius: 4px; overflow: hidden; }}
.bar-fill {{
    height: 100%;
    background: linear-gradient(90deg, #64b5f6, #ce93d8);
    border-radius: 4px;
    transition: width 0.5s;
}}
.model-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
.model-card {{
    background: #0f1628;
    border: 1px solid #243056;
    border-radius: 8px;
    padding: 16px;
}}
.model-card .model-name {{ color: #ce93d8; font-weight: 600; margin-bottom: 8px; }}
.model-card .model-info {{ font-size: 12px; color: #9aa8c0; line-height: 1.8; }}
.footer {{
    text-align: center;
    padding: 20px;
    color: #4a5a7a;
    font-size: 12px;
    border-top: 1px solid #1e2a4a;
    margin-top: 30px;
}}
.tag {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
    margin-left: 6px;
}}
.tag-yang {{ background: rgba(255, 152, 0, 0.2); color: #ffb74d; }}
.tag-yin {{ background: rgba(100, 181, 246, 0.2); color: #64b5f6; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>凡心引擎 · 状态看板</h1>
        <div class="time">生成时间：{now} ｜ 九转玄功引擎</div>
    </div>

    <div class="grid">
        <div class="card">
            <div class="label">当前转数</div>
            <div class="value">{zhuan}</div>
            <div class="sub">境界：{realm}</div>
        </div>
        <div class="card">
            <div class="label">四象状态</div>
            <div class="value" style="font-size:24px;">{sixiang_cn}</div>
            <div class="sub">target: {state.get('sixiang_target', '?')}</div>
        </div>
        <div class="card">
            <div class="label">累计完成任务</div>
            <div class="value">{total_completed}</div>
            <div class="sub">失败：{tasks_failed}</div>
        </div>
        <div class="card">
            <div class="label">认知池</div>
            <div class="value">{cognition_count}</div>
            <div class="sub">S级：{cog_levels['S']} ｜ A级：{cog_levels['A']}</div>
        </div>
        <div class="card">
            <div class="label">坑库</div>
            <div class="value">{pit_total}</div>
            <div class="sub">L1：{pit_levels['L1']} ｜ L2：{pit_levels['L2']} ｜ L3：{pit_levels['L3']}</div>
        </div>
        <div class="card">
            <div class="label">引擎健康度</div>
            <div class="value">{health_score}</div>
            <div class="sub">废稿：{waste_count}</div>
        </div>
    </div>

    <div class="section">
        <h2>认知池分级</h2>
        <div class="bar-container">
            <div class="bar-label"><span class="name">S级（战略级）</span><span class="num">{cog_levels['S']}</span></div>
            <div class="bar"><div class="bar-fill" style="width: {min(cog_levels['S']/max(cognition_count,1)*100, 100)}%"></div></div>
        </div>
        <div class="bar-container">
            <div class="bar-label"><span class="name">A级（高密度）</span><span class="num">{cog_levels['A']}</span></div>
            <div class="bar"><div class="bar-fill" style="width: {min(cog_levels['A']/max(cognition_count,1)*100, 100)}%"></div></div>
        </div>
        <div class="bar-container">
            <div class="bar-label"><span class="name">B级（中密度）</span><span class="num">{cog_levels['B']}</span></div>
            <div class="bar"><div class="bar-fill" style="width: {min(cog_levels['B']/max(cognition_count,1)*100, 100)}%"></div></div>
        </div>
        <div class="bar-container">
            <div class="bar-label"><span class="name">C级（待验证）</span><span class="num">{cog_levels['C']}</span></div>
            <div class="bar"><div class="bar-fill" style="width: {min(cog_levels['C']/max(cognition_count,1)*100, 100)}%"></div></div>
        </div>
    </div>

    <div class="section">
        <h2>九维进度</h2>
        <div class="model-grid">
"""

    # 九维卡片
    if dim_labels:
        for i, (label, val) in enumerate(zip(dim_labels, dim_values)):
            pct = min(val, 100) if isinstance(val, (int, float)) else 0
            html += f"""
            <div class="model-card">
                <div class="model-name">{label}</div>
                <div class="model-info">
                    进度：{val}<br>
                    <div class="bar" style="margin-top:8px;"><div class="bar-fill" style="width:{pct}%"></div></div>
                </div>
            </div>
            """
    else:
        html += '<div class="model-card"><div class="model-info">九维数据暂无</div></div>'

    html += """
        </div>
    </div>

    <div class="section">
        <h2>三模型路由状态</h2>
        <div class="model-grid">
"""

    for name, eng in [('A模型（重度）', engine_a), ('B模型（中度）', engine_b), ('C模型（轻量）', engine_c)]:
        if isinstance(eng, dict):
            info = '<br>'.join([f'{k}: {v}' for k, v in list(eng.items())[:6]])
        else:
            info = str(eng)
        html += f"""
            <div class="model-card">
                <div class="model-name">{name}</div>
                <div class="model-info">{info}</div>
            </div>
        """

    html += f"""
        </div>
    </div>

    <div class="footer">
        凡心引擎 · 九转玄功 · 反者道之动，弱者道之用<br>
        本看板由 dashboard_generator.py 自动生成，数据来源：engine_state.json / core_memory.json / cognition_pool / pit_library
    </div>
</div>
</body>
</html>"""

    return html


def main():
    output = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ENGINE_DIR, 'dashboard.html')
    html = generate_dashboard()
    with open(output, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'看板已生成：{output}')
    print(f'文件大小：{os.path.getsize(output)} 字节')


if __name__ == '__main__':
    main()
