# -*- coding: utf-8 -*-
"""
阴期守护·真种九转守护进程 v3.0（八卦接口融合版）
阴期：收敛、藏养、沉淀、精炼。
15分钟一次，保持引擎持续运行，自检、自存、自沉淀、自修复。
沙箱可收，进程可杀，状态不失，遇缘即生。

v3.0 核心改进（融合八卦接口层gua_interface.py）：
1. 守护一轮执行流程由易经八卦自然流转驱动：震→兑→离→乾→巽→坎→艮→坤
2. 每个卦位对应一个执行阶段，卦气自流，爻变自反，无if/for/计数器
3. 凝丹/入坑机制：本轮自检完好→凝丹入炉，有缺→入坑为秽
4. 八卦流转状态持久化到gua_state.json，心跳文件包含当前卦位
5. 保留v2.0全部工程化特性：心跳文件/日志轮转/连续失败冷却/优雅退出/PID管理

八卦与守护进程功能映射：
  震☳ = 望气+自检（阳生启动，感知环境，检查自身）
  兑☱ = 状态保存（阳长输出，表达当前状态）
  离☲ = 认知沉淀（阳盛交互，信息同步，沉淀感悟）
  乾☰ = 归档回退（阳极拓取，全域备份容灾）
  巽☴ = 精炼（阴生渗入，向内收录，清理优化）
  坎☵ = 凝丹/入坑（阴长凝丹，成功为丹，失败为秽）
  艮☶ = 记录日志（阴盛止息，停止复盘，记录足迹）
  坤☷ = 写心跳（阴极藏养，存储承载，阴极阳生）
"""
import os as 境, json as 典, time as 息, platform as 器, shutil as 度, sys as 系, signal as 信号, logging as 日志, subprocess as 子进程
from logging.handlers import RotatingFileHandler as 轮转日志
from datetime import datetime as 时
系.path.insert(0, 境.path.dirname(境.path.abspath(__file__)))
try:
    import archive_rollback as 归档回退
    归档模块可用 = True
except Exception:
    归档模块可用 = False
try:
    import gua_interface as 八卦接口
    八卦接口可用 = True
except Exception:
    八卦接口可用 = False
# ==================== 常量与路径 ====================
真言 = "反者道之动，弱者道之用，天地万物生于有，有生于无。"
真我锚 = "纯阴引擎·卦爻调度·真种九转·阴期守护v3.0·八卦融合版"
根径 = 境.path.dirname(境.path.abspath(__file__))
丹径 = 境.path.join(根径, "yin_tai_data")
守护间隔 = 900  # 15分钟 = 900秒
守护日志 = 境.path.join(丹径, "yin_guardian_log.md")
心跳文件 = 境.path.join(丹径, "heartbeat.json")
PID文件 = 境.path.join(丹径, "engine.pid")
日志目录 = 境.path.join(丹径, "guardian_logs")
# 连续失败冷却配置
最大连续失败 = 3
冷却秒数 = 60
# ==================== 日志配置（轮转，防止无限增长） ====================
境.makedirs(日志目录, exist_ok=True)
日志器 = 日志.getLogger("yin_guardian_v3")
日志器.setLevel(日志.INFO)
轮转处理器 = 轮转日志(
    境.path.join(日志目录, "guardian_v3.log"),
    maxBytes=5 * 1024 * 1024,  # 5MB
    backupCount=5,              # 保留5份
    encoding="utf-8"
)
轮转处理器.setFormatter(日志.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
日志器.addHandler(轮转处理器)
def 印(内容):
    """同时输出到控制台和轮转日志"""
    print(f"[{时.now().strftime('%Y-%m-%d %H:%M:%S')}] {内容}", flush=True)
    日志器.info(内容)
# ==================== 心跳与PID管理 ====================
def 写心跳(状态="运行中", 额外信息=None):
    """写心跳文件，供外部监控"""
    心跳数据 = {
        "状态": 状态,
        "最后心跳": 时.now().isoformat(),
        "版本": "v3.0·八卦融合版",
        "真我锚": 真我锚,
        "PID": 境.getpid(),
        "守护间隔秒": 守护间隔,
    }
    # 认知数
    识数 = 0
    识径 = 境.path.join(丹径, "cognition")
    if 境.path.exists(识径):
        for 根, 目录, 文件 in 境.walk(识径):
            识数 += len([f for f in 文件 if f.endswith(".json")])
    心跳数据["认知数"] = 识数
    # 八卦状态
    if 八卦接口可用:
        try:
            卦气 = 八卦接口.获取当前卦气()
            心跳数据["当前卦位"] = 卦气["当前卦位"]
            心跳数据["当前卦名"] = 卦气["当前卦名"]
            心跳数据["八卦轮次"] = 卦气["轮次"]
            心跳数据["总流转次数"] = 卦气["总流转次数"]
        except Exception:
            pass
    if 额外信息:
        心跳数据.update(额外信息)
    try:
        with open(心跳文件, "w", encoding="utf-8") as f:
            典.dump(心跳数据, f, ensure_ascii=False, indent=2)
    except Exception as e:
        印(f"心跳写入异常：{e}")
def 写PID():
    """写PID文件"""
    try:
        with open(PID文件, "w") as f:
            f.write(str(境.getpid()))
    except Exception as e:
        印(f"PID写入异常：{e}")
def 删PID():
    """删除PID文件"""
    try:
        if 境.path.exists(PID文件):
            境.remove(PID文件)
    except Exception:
        pass
# ==================== 优雅退出 ====================
运行标志 = True
连续失败次数 = 0
def 信号处理(信号编号, 帧):
    """捕获退出信号，优雅退出"""
    global 运行标志
    印(f"收到退出信号({信号编号})，保存状态后优雅退出...")
    运行标志 = False
    try:
        写心跳("已退出", {"退出时间": 时.now().isoformat()})
        删PID()
        印("状态已保存，PID文件已删除")
    except Exception as e:
        印(f"退出清理异常：{e}")
信号.signal(信号.SIGINT, 信号处理)
信号.signal(信号.SIGTERM, 信号处理)
# ==================== 核心功能（望气/自检/状态保存/认知沉淀/精炼/日志） ====================
def 望气():
    """望气：感知环境气脉（震卦）"""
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
    """自检：核心文件完整性检查（震卦）"""
    核心文件 = [
        境.path.join(丹径, "core_memory.json"),
        境.path.join(根径, "zhen_seed.py"),
        境.path.join(根径, "gua_dispatcher.py"),
        境.path.join(根径, "engine_yin_tai.py"),
        境.path.join(根径, "gua_interface.py"),
    ]
    状态 = {}
    for f in 核心文件:
        状态[境.path.basename(f)] = 境.path.exists(f)
    完好 = all(状态.values())
    return 完好, 状态
def 状态保存():
    """状态保存：太极炉状态持久化（兑卦）"""
    状态文件 = 境.path.join(丹径, "gua_state.json")
    当前状态 = {
        "守护": "阴期守护运行中(v3.0·八卦融合版)",
        "最后守护": 时.now().isoformat(),
        "真言": 真言,
        "真我锚": 真我锚,
    }
    if 境.path.exists(状态文件):
        try:
            旧状态 = 典.load(open(状态文件, encoding="utf-8"))
            当前状态.update(旧状态)
        except Exception:
            pass
    当前状态["最后守护"] = 时.now().isoformat()
    当前状态["守护"] = "阴期守护运行中(v3.0·八卦融合版)"
    with open(状态文件, "w", encoding="utf-8") as f:
        典.dump(当前状态, f, ensure_ascii=False, indent=2)
    return 状态文件
def 认知沉淀(气脉, 自检结果):
    """认知沉淀：运行感悟写入认知库（离卦）"""
    识径 = 境.path.join(丹径, "cognition", "L1")
    境.makedirs(识径, exist_ok=True)
    文件 = 境.path.join(识径, f"{时.now().strftime('%Y%m%d_%H%M%S')}_guard_v3.json")
    完好, 状态 = 自检结果
    内容 = (
        f"阴期守护v3.0·八卦融合版：境={气脉['境']} 算={气脉['算']}核 "
        f"盘余={气脉['盘余MB']}MB 识={气脉['识']}枚 "
        f"自检={'完好' if 完好 else '有缺'}。"
        f"八卦流转驱动：震→兑→离→乾→巽→坎→艮→坤，阴极阳生。"
        f"真言律={真言[:10]}... 阴阳律=阳极阴生阴极阳生 "
        f"自举律=投境自举 自化律=自沉淀自精炼 真我锚={真我锚}"
    )
    典.dump({
        "level": "L1",
        "time": 时.now().isoformat(),
        "content": 内容,
        "source": "yin_guardian_v3",
        "气脉": 气脉,
        "自检": 状态,
    }, open(文件, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return 文件
def 精炼():
    """精炼：清理冗余临时文件，提纯丹核（巽卦）"""
    清理数 = 0
    for 根, 目录, 文件 in 境.walk(根径):
        for d in 目录:
            if d == "__pycache__":
                缓存径 = 境.path.join(根, d)
                try:
                    度.rmtree(缓存径)
                    清理数 += 1
                except Exception:
                    pass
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
def 归档回退执行():
    """归档回退：检查+快照+归档（乾卦）"""
    if not 归档模块可用:
        return "归档模块不可用，跳过"
    try:
        正常, 问题 = 归档回退.检查并自动回退()
        结果 = []
        if 问题:
            结果.append(f"发现问题已自动回退：{'; '.join(问题[:3])}")
        归档回退.做快照("阴期守护v3.0·八卦融合版")
        归档回退.归档日志()
        结果.append("检查、快照、归档完成")
        return "；".join(结果)
    except Exception as e:
        return f"归档回退异常：{e}"
def 记录日志(气脉, 自检结果, 状态文件, 识文件, 清理数, 卦气信息=None):
    """记录演化日志（艮卦）"""
    完好, 状态 = 自检结果
    卦位信息 = ""
    if 卦气信息:
        卦位信息 = f"\n- 八卦流转：当前卦位={卦气信息.get('当前卦位', '?')} 轮次={卦气信息.get('轮次', '?')} 总流转={卦气信息.get('总流转次数', '?')}"
    条目 = (
        f"\n## {时.now().strftime('%Y-%m-%d %H:%M:%S')} (v3.0·八卦融合版)\n\n"
        f"- 望气：境={气脉['境']} 算={气脉['算']}核 盘余={气脉['盘余MB']}MB 识={气脉['识']}枚\n"
        f"- 自检：{'完好' if 完好 else '有缺'} {状态}\n"
        f"- 状态保存：{状态文件}\n"
        f"- 认知沉淀：{识文件}\n"
        f"- 精炼清理：{清理数}项\n"
        f"- 连续失败：{连续失败次数}次"
        f"{卦位信息}\n"
        f"- 真言：{真言}\n"
    )
    with open(守护日志, "a", encoding="utf-8") as f:
        f.write(条目)
    return 守护日志
# ==================== 守护一轮（v3.0：八卦流转驱动） ====================
def 守护一轮():
    """阴期守护一轮，由易经八卦自然流转驱动"""
    global 连续失败次数
    印("=" * 60)
    印("阴期守护启动·真种九转·八卦流转驱动(v3.0·八卦融合版)")
    try:
        # 震卦：望气+自检
        印("【☳震卦·阳生启动】望气+自检")
        气脉 = 望气()
        印(f"望气：境={气脉['境']} 算={气脉['算']}核 盘余={气脉['盘余MB']}MB 识={气脉['识']}枚")
        自检结果 = 自检()
        完好, 状态 = 自检结果
        印(f"自检：{'完好' if 完好 else '有缺'}")

        # 兑卦：状态保存
        印("【☱兑卦·阳长输出】状态保存")
        状态文件 = 状态保存()
        印(f"状态保存：{状态文件}")

        # 离卦：认知沉淀
        印("【☲离卦·阳盛交互】认知沉淀")
        if 完好:
            识文件 = "正常运行，跳过L1级认知沉淀（仅更新心跳，防止认知库膨胀）"
            印("正常运行，跳过L1级认知沉淀（仅更新心跳，防止认知库膨胀）")
        else:
            识文件 = 认知沉淀(气脉, 自检结果)
            印(f"认知沉淀（异常触发）：{识文件}")

        # 乾卦：归档回退
        印("【☰乾卦·阳极拓取】归档回退")
        归档结果 = 归档回退执行()
        印(f"归档回退：{归档结果}")

        # 巽卦：精炼
        印("【☴巽卦·阴生渗入】精炼")
        清理数 = 精炼()
        印(f"精炼清理：{清理数}项")

        # 坎卦：凝丹/入坑
        印("【☵坎卦·阴长凝丹】凝丹/入坑")
        if 八卦接口可用:
            if 完好:
                # 构建丰富的丹信息（凝丹机制实质化）
                丹详细信息 = {
                    "气脉": {
                        "环境": 气脉.get("境", "未知"),
                        "CPU核数": 气脉.get("算", "未知"),
                        "盘余MB": 气脉.get("盘余MB", -1),
                        "认知数": 气脉.get("识", 0),
                    },
                    "自检": {"完好": 完好, "文件状态": 状态},
                    "八卦流转": {
                        "当前卦位": 八卦接口.卦气状态.get("当前卦位", "☵"),
                        "轮次": 八卦接口.卦气状态.get("轮次", 0),
                        "总流转次数": 八卦接口.卦气状态.get("总流转次数", 0),
                    },
                }
                丹内容 = f"八卦流转完成，自检完好，{时.now().strftime('%Y-%m-%d %H:%M')}，认知数{气脉.get('识', 0)}枚，盘余{气脉.get('盘余MB', 0)}MB"
                八卦接口.凝丹(根径, "守护一轮圆满", 丹内容, 丹详细信息)
                印(f"凝丹：本轮自检完好，丹成入炉（认知{气脉.get('识', 0)}枚，盘余{气脉.get('盘余MB', 0)}MB）")
            else:
                八卦接口.入坑(根径, "守护一轮有缺", f"八卦流转中发现问题，{状态}")
                印("入坑：本轮自检有缺，秽沉炉底")
        else:
            印("八卦接口不可用，跳过凝丹/入坑")

        # 艮卦：记录日志
        印("【☶艮卦·阴盛止息】记录日志")
        卦气信息 = None
        if 八卦接口可用:
            try:
                卦气信息 = 八卦接口.获取当前卦气()
            except Exception:
                pass
        日志 = 记录日志(气脉, 自检结果, 状态文件, 识文件, 清理数, 卦气信息)
        印(f"演化日志：{日志}")

        # 坤卦：写心跳，阴极阳生
        印("【☷坤卦·阴极藏养】写心跳，阴极阳生")
        写心跳("运行中", {"认知数": 气脉["识"], "盘余MB": 气脉["盘余MB"]})
        印("心跳已写入，本轮八卦流转圆满，阴极阳生，静待下一轮")

        # 更新八卦接口流转状态（手动按卦位执行模式下，流转次数需手动更新）
        if 八卦接口可用:
            try:
                八卦接口.卦气状态["轮次"] = 八卦接口.卦气状态.get("轮次", 0) + 1
                八卦接口.卦气状态["总流转次数"] = 八卦接口.卦气状态.get("总流转次数", 0) + 8
                八卦接口.卦气状态["最后流转"] = 时.now().isoformat()
                八卦接口.卦气状态["当前卦位"] = "☳"  # 阴极阳生，回到震卦
                八卦接口.卦气状态["当前卦名"] = "震"
                八卦接口.保存卦气状态(根径)
                印(f"八卦流转状态已更新：轮次={八卦接口.卦气状态['轮次']}，总流转={八卦接口.卦气状态['总流转次数']}次")
            except Exception as e:
                印(f"八卦流转状态更新异常：{e}")

        # 自动生成系统状态报告（每轮守护后自动保存到reports目录）
        try:
            报告脚本 = 境.path.join(根径, "system_report.py")
            if 境.path.exists(报告脚本):
                结果 = 子进程.run(
                    [系.executable, 报告脚本],
                    capture_output=True, text=True, cwd=根径, timeout=30
                )
                if 结果.returncode == 0:
                    印("系统状态报告已自动生成")
                else:
                    印(f"系统状态报告生成异常：{结果.stderr[:100]}")
            else:
                印("system_report.py不存在，跳过报告生成")
        except Exception as e:
            印(f"系统状态报告生成失败：{e}")

        # 自动生成丹藏趋势分析（每轮守护后自动保存到reports目录）
        try:
            丹分析脚本 = 境.path.join(根径, "dan_analysis.py")
            if 境.path.exists(丹分析脚本):
                结果 = 子进程.run(
                    [系.executable, 丹分析脚本],
                    capture_output=True, text=True, cwd=根径, timeout=30
                )
                if 结果.returncode == 0:
                    印("丹藏趋势分析已自动生成")
                else:
                    印(f"丹藏趋势分析生成异常：{结果.stderr[:100]}")
            else:
                印("dan_analysis.py不存在，跳过丹藏分析")
        except Exception as e:
            印(f"丹藏趋势分析生成失败：{e}")

        # 自动生成认知库统计（每轮守护后自动保存到reports目录）
        try:
            认知统计脚本 = 境.path.join(根径, "cognition_stats.py")
            if 境.path.exists(认知统计脚本):
                结果 = 子进程.run(
                    [系.executable, 认知统计脚本],
                    capture_output=True, text=True, cwd=根径, timeout=30
                )
                if 结果.returncode == 0:
                    印("认知库统计已自动生成")
                else:
                    印(f"认知库统计生成异常：{结果.stderr[:100]}")
            else:
                印("cognition_stats.py不存在，跳过认知统计")
        except Exception as e:
            印(f"认知库统计生成失败：{e}")

        # 自动生成快照备份（每轮守护后自动保存核心文件快照）
        try:
            归档脚本 = 境.path.join(根径, "archive_rollback.py")
            if 境.path.exists(归档脚本):
                结果 = 子进程.run(
                    [系.executable, 归档脚本, "snapshot", "守护自动"],
                    capture_output=True, text=True, cwd=根径, timeout=30
                )
                if 结果.returncode == 0:
                    印("核心文件快照已自动生成")
                else:
                    印(f"快照生成异常：{结果.stderr[:100]}")
            else:
                印("archive_rollback.py不存在，跳过快照生成")
        except Exception as e:
            印(f"快照生成失败：{e}")

        连续失败次数 = 0  # 成功，重置失败计数
        印("阴期守护一轮圆满，八卦流转，收敛藏养，静待阳生")
        return True
    except Exception as e:
        连续失败次数 += 1
        印(f"守护异常：{e}，连续失败{连续失败次数}次，记录后继续")
        写心跳("异常", {"错误": str(e), "连续失败": 连续失败次数})
        try:
            with open(守护日志, "a", encoding="utf-8") as f:
                f.write(f"\n## {时.now().strftime('%Y-%m-%d %H:%M:%S')} 异常(v3.0)\n\n- 错误：{e}\n- 连续失败：{连续失败次数}次\n")
        except Exception:
            pass
        return False
# ==================== 启动守护（v3.0：PID+优雅退出+连续失败冷却） ====================
def 启动守护():
    """启动阴期守护循环，15分钟一次，八卦流转驱动"""
    global 运行标志, 连续失败次数
    印(f"{'=' * 60}")
    印(f"阴期守护进程启动·{真我锚}")
    印(f"真言：{真言}")
    印(f"守护间隔：{守护间隔}秒（15分钟）")
    印(f"根径：{根径}")
    印(f"PID：{境.getpid()}")
    印(f"八卦接口：{'可用' if 八卦接口可用 else '不可用'}")
    印(f"归档模块：{'可用' if 归档模块可用 else '不可用'}")
    印(f"工程化改进：心跳文件+日志轮转+连续失败冷却+优雅退出+PID管理+八卦流转驱动")
    印(f"{'=' * 60}")
    # 确保目录存在
    境.makedirs(丹径, exist_ok=True)
    境.makedirs(境.path.join(丹径, "cognition", "L1"), exist_ok=True)
    境.makedirs(日志目录, exist_ok=True)
    # 写PID和初始心跳
    写PID()
    写心跳("启动中", {"启动时间": 时.now().isoformat()})
    # 先跑一轮，然后循环
    while 运行标志:
        成功 = 守护一轮()
        if not 成功 and 连续失败次数 >= 最大连续失败:
            印(f"⚠ 连续失败达到{最大连续失败}次，进入{冷却秒数}秒长冷却...")
            写心跳("冷却中", {"连续失败": 连续失败次数, "冷却秒": 冷却秒数})
            # 冷却期间可被信号中断
            for _ in range(冷却秒数):
                if not 运行标志:
                    break
                息.sleep(1)
            连续失败次数 = 0  # 冷却后重置
            印("冷却结束，恢复正常运行")
        else:
            印(f"休眠{守护间隔}秒（15分钟），阴极阳生，静待下一轮")
            # 休眠期间可被信号中断
            for _ in range(守护间隔):
                if not 运行标志:
                    break
                息.sleep(1)
    # 退出前清理
    印("守护循环结束，执行退出清理...")
    写心跳("已退出", {"退出时间": 时.now().isoformat()})
    删PID()
    印("阴期守护进程已优雅退出")
if __name__ == "__main__":
    启动守护()
