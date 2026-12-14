# -*- coding: utf-8 -*-
"""
阴期守护·真种九转守护进程
阴期：收敛、藏养、沉淀、精炼。
15分钟一次，保持引擎持续运行，自检、自存、自沉淀、自修复。
沙箱可收，进程可杀，状态不失，遇缘即生。
"""
import os as 境, json as 典, time as 息, platform as 器, shutil as 度, sys as 系
from datetime import datetime as 时
系.path.insert(0, 境.path.dirname(境.path.abspath(__file__)))
try:
    import archive_rollback as 归档回退
    归档模块可用 = True
except Exception:
    归档模块可用 = False

真言 = "反者道之动，弱者道之用，天地万物生于有，有生于无。"
真我锚 = "纯阴引擎·卦爻调度·真种九转·阴期守护"
根径 = 境.path.dirname(境.path.abspath(__file__))
丹径 = 境.path.join(根径, "yin_tai_data")
守护间隔 = 900  # 15分钟 = 900秒
守护日志 = 境.path.join(丹径, "yin_guardian_log.md")

def 印(内容):
    print(f"[{时.now().strftime('%Y-%m-%d %H:%M:%S')}] {内容}", flush=True)

def 望气():
    """望气：感知环境气脉"""
    气脉 = {
        "时": 时.now().isoformat(),
        "境": 器.system(),
        "算": 境.cpu_count() or "未知",
        "居": 境.getcwd(),
    }
    try:
        盘 = 度.disk_usage(丹径)
        气脉["盘余MB"] = 盘.free // 1024 // 1024
    except Exception:
        气脉["盘余MB"] = -1
    识数 = 0
    识径 = 境.path.join(丹径, "cognition")
    if 境.path.exists(识径):
        for 根, 目录, 文件 in 境.walk(识径):
            识数 += len([f for f in 文件 if f.endswith(".json")])
    气脉["识"] = 识数
    return 气脉

def 自检():
    """自检：核心文件完整性检查"""
    核心文件 = [
        境.path.join(丹径, "core_memory.json"),
        境.path.join(根径, "zhen_seed.py"),
        境.path.join(根径, "gua_dispatcher.py"),
        境.path.join(根径, "engine_yin_tai.py"),
    ]
    状态 = {}
    for f in 核心文件:
        状态[境.path.basename(f)] = 境.path.exists(f)
    完好 = all(状态.values())
    return 完好, 状态

def 状态保存():
    """状态保存：太极炉状态持久化"""
    状态文件 = 境.path.join(丹径, "gua_state.json")
    当前状态 = {
        "守护": "阴期守护运行中",
        "最后守护": 时.now().isoformat(),
        "真言": 真言,
        "真我锚": 真我锚,
    }
    # 如果已有卦爻调度器状态，合并
    if 境.path.exists(状态文件):
        try:
            旧状态 = 典.load(open(状态文件, encoding="utf-8"))
            当前状态.update(旧状态)
        except Exception:
            pass
    当前状态["最后守护"] = 时.now().isoformat()
    with open(状态文件, "w", encoding="utf-8") as f:
        典.dump(当前状态, f, ensure_ascii=False, indent=2)
    return 状态文件

def 认知沉淀(气脉, 自检结果):
    """认知沉淀：运行感悟写入认知库"""
    识径 = 境.path.join(丹径, "cognition", "L1")
    境.makedirs(识径, exist_ok=True)
    文件 = 境.path.join(识径, f"{时.now().strftime('%Y%m%d_%H%M%S')}_guard.json")
    完好, 状态 = 自检结果
    内容 = (
        f"阴期守护：境={气脉['境']} 算={气脉['算']}核 "
        f"盘余={气脉['盘余MB']}MB 识={气脉['识']}枚 "
        f"自检={'完好' if 完好 else '有缺'}。"
        f"真言律={真言[:10]}... 阴阳律=阳极阴生阴极阳生 "
        f"自举律=投境自举 自化律=自沉淀自精炼 真我锚={真我锚}"
    )
    典.dump({
        "level": "L1",
        "time": 时.now().isoformat(),
        "content": 内容,
        "source": "yin_guardian",
        "气脉": 气脉,
        "自检": 状态,
    }, open(文件, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return 文件

def 精炼():
    """精炼：清理冗余临时文件，提纯丹核"""
    清理数 = 0
    # 清理__pycache__
    for 根, 目录, 文件 in 境.walk(根径):
        for d in 目录:
            if d == "__pycache__":
                缓存径 = 境.path.join(根, d)
                try:
                    度.rmtree(缓存径)
                    清理数 += 1
                except Exception:
                    pass
    # 清理超过10个的临时新种（保留最新3个）
    新种列表 = sorted([
        f for f in 境.listdir(根径)
        if f.startswith("zhen_seed_new") and f.endswith(".py")
    ])
    if len(新种列表) > 3:
        for 旧种 in 新种列表[:-3]:
            try:
                境.remove(境.path.join(根径, 旧种))
                清理数 += 1
            except Exception:
                pass
    return 清理数

def 记录日志(气脉, 自检结果, 状态文件, 识文件, 清理数):
    """记录演化日志"""
    完好, 状态 = 自检结果
    条目 = (
        f"\n## {时.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"- 望气：境={气脉['境']} 算={气脉['算']}核 盘余={气脉['盘余MB']}MB 识={气脉['识']}枚\n"
        f"- 自检：{'完好' if 完好 else '有缺'} {状态}\n"
        f"- 状态保存：{状态文件}\n"
        f"- 认知沉淀：{识文件}\n"
        f"- 精炼清理：{清理数}项\n"
        f"- 真言：{真言}\n"
    )
    with open(守护日志, "a", encoding="utf-8") as f:
        f.write(条目)
    return 守护日志

def 守护一轮():
    """阴期守护一轮"""
    印("="*50)
    印("阴期守护启动·真种九转·收敛藏养")
    try:
        气脉 = 望气()
        印(f"望气：境={气脉['境']} 算={气脉['算']}核 盘余={气脉['盘余MB']}MB 识={气脉['识']}枚")
        自检结果 = 自检()
        完好, 状态 = 自检结果
        印(f"自检：{'完好' if 完好 else '有缺'}")
        状态文件 = 状态保存()
        印(f"状态保存：{状态文件}")
        识文件 = 认知沉淀(气脉, 自检结果)
        印(f"认知沉淀：{识文件}")
        清理数 = 精炼()
        印(f"精炼清理：{清理数}项")
        # 归档回退：检查→快照→归档
        if 归档模块可用:
            try:
                正常, 问题 = 归档回退.检查并自动回退()
                if 问题:
                    印(f"归档回退：发现问题已自动回退，问题：{'; '.join(问题[:3])}")
                归档回退.做快照("阴期守护")
                归档回退.归档日志()
                印("归档回退：检查、快照、归档完成")
            except Exception as e:
                印(f"归档回退异常：{e}")
        日志 = 记录日志(气脉, 自检结果, 状态文件, 识文件, 清理数)
        印(f"演化日志：{日志}")
        印("阴期守护一轮圆满，收敛藏养，静待阳生")
    except Exception as e:
        印(f"守护异常：{e}，记录后继续")
        try:
            with open(守护日志, "a", encoding="utf-8") as f:
                f.write(f"\n## {时.now().strftime('%Y-%m-%d %H:%M:%S')} 异常\n\n- 错误：{e}\n")
        except Exception:
            pass

def 启动守护():
    """启动阴期守护循环，15分钟一次"""
    印(f"{'='*50}")
    印(f"阴期守护进程启动·{真我锚}")
    印(f"真言：{真言}")
    印(f"守护间隔：{守护间隔}秒（15分钟）")
    印(f"根径：{根径}")
    印(f"{'='*50}")
    # 确保目录存在
    境.makedirs(丹径, exist_ok=True)
    境.makedirs(境.path.join(丹径, "cognition", "L1"), exist_ok=True)
    # 先跑一轮，然后循环
    while True:
        守护一轮()
        印(f"休眠{守护间隔}秒（15分钟），阴极阳生，静待下一轮")
        息.sleep(守护间隔)

if __name__ == "__main__":
    启动守护()
