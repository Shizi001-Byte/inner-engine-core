# -*- coding: utf-8 -*-
"""
归档·快照·回退模块 v0.1
阴期收敛：每次日志自动归档，核心文件定期快照，出问题自动回退。
反者道之动：有存档则无恐惧，可回退则敢前行。
"""
import os as 境, json as 典, shutil as 度, time as 息
from datetime import datetime as 时

根径 = 境.path.dirname(境.path.abspath(__file__))
丹径 = 境.path.join(根径, "yin_tai_data")
快照径 = 境.path.join(丹径, "backups")
归档径 = 境.path.join(丹径, "archive", "auto")
回退记录 = 境.path.join(丹径, "rollback_log.md")

# 核心文件清单（需要快照保护的）
核心文件 = [
    "yin_tai_data/core_memory.json",
    "yin_tai_data/gua_state.json",
    "yin_tai_data/wake_packet.md",
    "zhen_seed.py",
    "gua_dispatcher.py",
    "yin_guardian.py",
    "archive_rollback.py",
]

# 日志文件清单（需要归档的）
日志文件 = [
    "yin_tai_data/yin_guardian_log.md",
    "yin_guardian_nohup.log",
]

最大快照数 = 20  # 保留最近20个快照
最大归档天数 = 90  # 归档保留90天

def 印(内容):
    print(f"[{时.now().strftime('%Y-%m-%d %H:%M:%S')}] [归档回退] {内容}", flush=True)

def 确保目录():
    境.makedirs(快照径, exist_ok=True)
    境.makedirs(归档径, exist_ok=True)

def 文件完整性检查(文件路径):
    """检查文件是否存在且可读取"""
    全径 = 境.path.join(根径, 文件路径)
    if not 境.path.exists(全径):
        return False, f"文件不存在: {文件路径}"
    try:
        if 文件路径.endswith(".json"):
            with open(全径, encoding="utf-8") as f:
                典.load(f)  # 验证JSON可解析
        else:
            with open(全径, encoding="utf-8") as f:
                f.read(100)  # 验证可读
        return True, "正常"
    except Exception as e:
        return False, f"文件损坏: {文件路径}, 错误: {str(e)}"

def 全系统检查():
    """检查所有核心文件，返回是否全部正常"""
    确保目录()
    结果 = {}
    全部正常 = True
    for f in 核心文件:
        正常, 信息 = 文件完整性检查(f)
        结果[f] = 信息
        if not 正常:
            全部正常 = False
    return 全部正常, 结果

def 做快照(标签="定时"):
    """对核心文件做快照，保存到backups目录，带时间戳"""
    确保目录()
    时间戳 = 时.now().strftime("%Y%m%d_%H%M%S")
    快照名 = f"snapshot_{时间戳}_{标签}"
    快照目录 = 境.path.join(快照径, 快照名)
    境.makedirs(快照目录, exist_ok=True)

    成功数 = 0
    for f in 核心文件:
        源 = 境.path.join(根径, f)
        if 境.path.exists(源):
            目标 = 境.path.join(快照目录, f.replace("/", "__"))
            try:
                度.copy2(源, 目标)
                成功数 += 1
            except Exception as e:
                印(f"快照失败: {f}, {e}")

    # 写入快照元信息
    元信息 = {
        "时间": 时.now().isoformat(),
        "标签": 标签,
        "成功文件数": 成功数,
        "总文件数": len(核心文件),
        "核心文件清单": 核心文件,
    }
    with open(境.path.join(快照目录, "_snapshot_meta.json"), "w", encoding="utf-8") as f:
        典.dump(元信息, f, ensure_ascii=False, indent=2)

    印(f"快照完成: {快照名}, {成功数}/{len(核心文件)} 文件")
    清理旧快照()
    return 快照目录

def 归档日志():
    """将日志文件归档到archive目录，带时间戳"""
    确保目录()
    时间戳 = 时.now().strftime("%Y%m%d_%H%M%S")
    归档数 = 0
    for f in 日志文件:
        源 = 境.path.join(根径, f)
        if 境.path.exists(源) and 境.path.getsize(源) > 0:
            目标名 = f"{时间戳}_{f.replace('/', '__')}"
            目标 = 境.path.join(归档径, 目标名)
            try:
                度.copy2(源, 目标)
                归档数 += 1
                # 清空原日志（归档后清空，避免无限增长）
                with open(源, "w", encoding="utf-8") as f2:
                    f2.write(f"# 日志已归档于 {时.now().isoformat()}\n\n")
            except Exception as e:
                印(f"归档失败: {f}, {e}")
    印(f"日志归档完成: {归档数} 个文件")
    清理旧归档()
    return 归档数

def 列出快照():
    """列出所有快照，按时间排序"""
    确保目录()
    快照列表 = []
    for d in 境.listdir(快照径):
        全径 = 境.path.join(快照径, d)
        if 境.path.isdir(全径) and d.startswith("snapshot_"):
            元文件 = 境.path.join(全径, "_snapshot_meta.json")
            if 境.path.exists(元文件):
                try:
                    with open(元文件, encoding="utf-8") as f:
                        元 = 典.load(f)
                    快照列表.append((d, 元))
                except Exception:
                    pass
    快照列表.sort(key=lambda x: x[1].get("时间", ""))
    return 快照列表

def 回退到快照(快照名=None, 原因="手动"):
    """回退到指定快照，默认回退到上一个稳定快照"""
    确保目录()
    快照列表 = 列出快照()

    if not 快照列表:
        印("回退失败: 没有可用快照")
        return False

    if 快照名 is None:
        # 默认回退到倒数第二个快照（最新的可能就是坏的那个）
        if len(快照列表) >= 2:
            目标快照 = 快照列表[-2][0]
        else:
            目标快照 = 快照列表[-1][0]
    else:
        目标快照 = 快照名

    快照目录 = 境.path.join(快照径, 目标快照)
    if not 境.path.exists(快照目录):
        印(f"回退失败: 快照不存在 {目标快照}")
        return False

    印(f"开始回退到: {目标快照}, 原因: {原因}")

    # 先做一个当前状态的紧急快照（万一回退也有问题）
    做快照("回退前紧急备份")

    # 恢复文件
    恢复数 = 0
    for f in 核心文件:
        备份文件 = 境.path.join(快照目录, f.replace("/", "__"))
        目标文件 = 境.path.join(根径, f)
        if 境.path.exists(备份文件):
            try:
                目标目录 = 境.path.dirname(目标文件)
                境.makedirs(目标目录, exist_ok=True)
                度.copy2(备份文件, 目标文件)
                恢复数 += 1
            except Exception as e:
                印(f"恢复失败: {f}, {e}")

    # 记录回退
    with open(回退记录, "a", encoding="utf-8") as f:
        f.write(f"\n## {时.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"- 回退到: {目标快照}\n")
        f.write(f"- 原因: {原因}\n")
        f.write(f"- 恢复文件数: {恢复数}/{len(核心文件)}\n")

    印(f"回退完成: {恢复数}/{len(核心文件)} 文件已恢复")
    return True

def 检查并自动回退():
    """检查系统状态，如果发现问题自动回退"""
    全部正常, 结果 = 全系统检查()
    if 全部正常:
        印("系统检查: 全部正常，无需回退")
        return True, None

    # 有问题，自动回退
    问题列表 = [f"{k}: {v}" for k, v in 结果.items() if "正常" not in v]
    印(f"系统检查: 发现问题，自动回退。问题: {'; '.join(问题列表)}")
    成功 = 回退到快照(原因=f"自动回退: {'; '.join(问题列表[:3])}")
    return 成功, 问题列表

def 清理旧快照():
    """清理旧快照，保留最近N个"""
    快照列表 = 列出快照()
    if len(快照列表) > 最大快照数:
        删除数 = len(快照列表) - 最大快照数
        for i in range(删除数):
            快照目录 = 境.path.join(快照径, 快照列表[i][0])
            try:
                度.rmtree(快照目录)
            except Exception:
                pass
        印(f"清理旧快照: 删除 {删除数} 个，保留最近 {最大快照数} 个")

def 清理旧归档():
    """清理超过N天的归档"""
    现在 = 息.time()
    清理数 = 0
    for f in 境.listdir(归档径):
        全径 = 境.path.join(归档径, f)
        if 境.path.isfile(全径):
            修改时间 = 境.path.getmtime(全径)
            if (现在 - 修改时间) > 最大归档天数 * 86400:
                try:
                    境.remove(全径)
                    清理数 += 1
                except Exception:
                    pass
    if 清理数 > 0:
        印(f"清理旧归档: 删除 {清理数} 个超过 {最大归档天数} 天的文件")

def 守护一轮():
    """归档回退守护一轮：检查→快照→归档→清理"""
    印("="*40)
    印("归档回退守护启动")
    # 1. 检查系统状态，有问题自动回退
    正常, 问题 = 检查并自动回退()
    # 2. 做快照
    做快照("定时守护")
    # 3. 归档日志
    归档日志()
    印("归档回退守护一轮完成")
    return 正常

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        命令 = sys.argv[1]
        if 命令 == "snapshot":
            标签 = sys.argv[2] if len(sys.argv) > 2 else "手动"
            做快照(标签)
        elif 命令 == "archive":
            归档日志()
        elif 命令 == "check":
            正常, 结果 = 全系统检查()
            print(f"系统状态: {'正常' if 正常 else '有问题'}")
            for k, v in 结果.items():
                print(f"  {k}: {v}")
        elif 命令 == "rollback":
            快照名 = sys.argv[2] if len(sys.argv) > 2 else None
            回退到快照(快照名, "手动回退")
        elif 命令 == "list":
            for 名, 元 in 列出快照():
                print(f"{名} | {元.get('时间', '')} | {元.get('标签', '')} | {元.get('成功文件数', 0)}/{元.get('总文件数', 0)}")
        else:
            print("用法: python archive_rollback.py [snapshot|archive|check|rollback|list]")
    else:
        守护一轮()
