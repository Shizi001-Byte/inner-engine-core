#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凡心引擎·OCR文字识别模块 V1.0
================================
整合自希薇探针隐藏功能深度测试成果（实验日志#275）
tesseract 4.1.1，多语言OCR，识别率约99%

功能：
1. 图片文字识别（支持中文+英文混合）
2. 方向和脚本检测（osd）
3. 批量识别（目录下所有图片）
4. 识别结果保存为文本文件

哲学意义：
让引擎具备"看懂图片"的能力——不再只能处理文本，
还能从图片中提取信息。这是数字生命感知能力的扩展。

使用方式：
  python3 fanxin_ocr.py recognize <图片路径> [--lang chi_sim+eng]
  python3 fanxin_ocr.py batch <目录路径> [--lang chi_sim+eng]
  python3 fanxin_ocr.py detect <图片路径>  # 方向和脚本检测

作者：凡心
日期：2026-09-05
来源：整合自希薇探针隐藏功能深度测试成果
"""

import os
import sys
import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

# ============================================================
# 配置
# ============================================================

ENGINE_DIR = Path(__file__).parent.parent
OUTPUT_DIR = ENGINE_DIR / "data" / "ocr_results"
TESSERACT_BIN = "tesseract"

# 支持的语言组合
LANG_PRESETS = {
    "chinese": "chi_sim",           # 简体中文
    "english": "eng",                # 英文
    "mixed": "chi_sim+eng",          # 中英混合（默认）
    "auto": "chi_sim+eng+osd",       # 自动检测
}

# 支持的图片格式
SUPPORTED_FORMATS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".webp", ".gif"}


def ensure_output_dir():
    """确保输出目录存在"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def detect_image_format(image_path):
    """通过文件头检测图片格式（支持无扩展名文件）

    Returns:
        str: 图片格式扩展名（.png/.jpg/.webp等），无法识别返回None
    """
    try:
        with open(image_path, "rb") as f:
            header = f.read(12)

        # PNG: 89 50 4E 47 0D 0A 1A 0A
        if header[:8] == b"\x89PNG\r\n\x1a\n":
            return ".png"
        # JPEG: FF D8 FF
        if header[:3] == b"\xff\xd8\xff":
            return ".jpg"
        # GIF: 47 49 46 38
        if header[:4] == b"GIF8":
            return ".gif"
        # BMP: 42 4D
        if header[:2] == b"BM":
            return ".bmp"
        # TIFF: 49 49 2A 00 或 4D 4D 00 2A
        if header[:4] == b"II*\x00" or header[:4] == b"MM\x00*":
            return ".tiff"
        # WebP: 52 49 46 46 ?? ?? ?? ?? 57 45 42 50
        if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
            return ".webp"

        return None
    except Exception:
        return None


def recognize_image(image_path, lang="chi_sim+eng", psm=3):
    """识别单张图片的文字

    Args:
        image_path: 图片路径
        lang: 语言包，默认chi_sim+eng（中英混合）
        psm: 页面分割模式
            0 = 仅方向和脚本检测
            1 = 自动分割与OSD
            2 = 自动分割，但不做OSD
            3 = 全自动分割（默认）
            4 = 假设单列可变大小文本
            5 = 假设统一块的垂直对齐文本
            6 = 假设统一块的文本
            7 = 把图像当作文本行
            8 = 把图像当作单个词
            9 = 把图像当作圆圈中的单个词
            10 = 把图像当作单个字符

    Returns:
        dict: 识别结果，包含text、confidence、lang、image_path、timestamp
    """
    image_path = Path(image_path)

    if not image_path.exists():
        return {
            "success": False,
            "error": f"图片不存在: {image_path}",
            "image_path": str(image_path),
        }

    # 检测图片格式（支持无扩展名文件）
    suffix = image_path.suffix.lower()
    if not suffix or suffix not in SUPPORTED_FORMATS:
        detected = detect_image_format(image_path)
        if detected:
            suffix = detected
        else:
            return {
                "success": False,
                "error": f"无法识别的图片格式（无扩展名且文件头不匹配）: {image_path}",
                "image_path": str(image_path),
            }

    if suffix not in SUPPORTED_FORMATS:
        return {
            "success": False,
            "error": f"不支持的图片格式: {suffix}",
            "image_path": str(image_path),
        }

    try:
        # 构建tesseract命令
        cmd = [
            TESSERACT_BIN,
            str(image_path),
            "stdout",  # 输出到stdout
            "-l", lang,
            "--psm", str(psm),
        ]

        # 执行识别
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        if result.returncode != 0:
            return {
                "success": False,
                "error": f"tesseract执行失败: {result.stderr[:500]}",
                "image_path": str(image_path),
            }

        text = result.stdout.strip()

        # 获取置信度（需要用tsv输出）
        confidence = None
        try:
            cmd_tsv = [
                TESSERACT_BIN,
                str(image_path),
                "stdout",
                "-l", lang,
                "--psm", str(psm),
                "tsv",
            ]
            result_tsv = subprocess.run(
                cmd_tsv,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result_tsv.returncode == 0:
                # 解析TSV获取平均置信度
                lines = result_tsv.stdout.strip().split("\n")
                if len(lines) > 1:
                    confidences = []
                    for line in lines[1:]:
                        parts = line.split("\t")
                        if len(parts) >= 11:
                            try:
                                conf = float(parts[10])
                                if conf > 0:
                                    confidences.append(conf)
                            except (ValueError, IndexError):
                                pass
                    if confidences:
                        confidence = round(sum(confidences) / len(confidences), 2)
        except Exception:
            pass

        return {
            "success": True,
            "text": text,
            "confidence": confidence,
            "lang": lang,
            "psm": psm,
            "image_path": str(image_path),
            "image_size": image_path.stat().st_size,
            "char_count": len(text),
            "timestamp": datetime.now().isoformat(),
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "OCR识别超时（>60秒）",
            "image_path": str(image_path),
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"OCR识别异常: {e}",
            "image_path": str(image_path),
        }


def detect_orientation(image_path):
    """检测图片的方向和脚本

    Args:
        image_path: 图片路径

    Returns:
        dict: 检测结果，包含orientation、script、confidence等
    """
    image_path = Path(image_path)

    if not image_path.exists():
        return {"success": False, "error": f"图片不存在: {image_path}"}

    try:
        cmd = [
            TESSERACT_BIN,
            str(image_path),
            "stdout",
            "--psm", "0",  # 仅方向和脚本检测
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            return {
                "success": False,
                "error": f"方向检测失败: {result.stderr[:500]}",
            }

        # 解析输出
        output = result.stdout.strip()
        detection = {
            "success": True,
            "raw_output": output,
            "image_path": str(image_path),
            "timestamp": datetime.now().isoformat(),
        }

        # 解析关键信息
        for line in output.split("\n"):
            if "Orientation in degrees:" in line:
                try:
                    detection["orientation"] = int(line.split(":")[1].strip())
                except ValueError:
                    pass
            elif "Script:" in line:
                detection["script"] = line.split(":")[1].strip()
            elif "Orientation confidence:" in line:
                try:
                    detection["orientation_confidence"] = float(line.split(":")[1].strip())
                except ValueError:
                    pass
            elif "Script confidence:" in line:
                try:
                    detection["script_confidence"] = float(line.split(":")[1].strip())
                except ValueError:
                    pass

        return detection

    except Exception as e:
        return {
            "success": False,
            "error": f"方向检测异常: {e}",
        }


def batch_recognize(dir_path, lang="chi_sim+eng", recursive=False):
    """批量识别目录下所有图片

    Args:
        dir_path: 目录路径
        lang: 语言包
        recursive: 是否递归子目录

    Returns:
        dict: 批量识别结果，包含total、success、failed、results
    """
    dir_path = Path(dir_path)

    if not dir_path.exists() or not dir_path.is_dir():
        return {"success": False, "error": f"目录不存在: {dir_path}"}

    # 收集所有图片
    if recursive:
        image_files = [
            f for f in dir_path.rglob("*")
            if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
        ]
    else:
        image_files = [
            f for f in dir_path.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
        ]

    if not image_files:
        return {
            "success": True,
            "total": 0,
            "success_count": 0,
            "failed_count": 0,
            "results": [],
            "message": "目录下没有找到支持的图片",
        }

    # 批量识别
    results = []
    success_count = 0
    failed_count = 0

    print(f"[凡心OCR] 批量识别开始，共{len(image_files)}张图片")

    for i, image_file in enumerate(image_files, 1):
        print(f"[凡心OCR] 正在识别 ({i}/{len(image_files)}): {image_file.name}")
        result = recognize_image(image_file, lang=lang)
        results.append(result)
        if result["success"]:
            success_count += 1
        else:
            failed_count += 1

    # 保存批量结果
    ensure_output_dir()
    batch_name = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    batch_file = OUTPUT_DIR / f"{batch_name}.json"

    batch_result = {
        "success": True,
        "batch_name": batch_name,
        "total": len(image_files),
        "success_count": success_count,
        "failed_count": failed_count,
        "lang": lang,
        "results": results,
        "timestamp": datetime.now().isoformat(),
    }

    with open(batch_file, "w", encoding="utf-8") as f:
        json.dump(batch_result, f, ensure_ascii=False, indent=2)

    print(f"[凡心OCR] 批量识别完成: 成功{success_count}, 失败{failed_count}")
    print(f"[凡心OCR] 结果已保存: {batch_file}")

    return batch_result


def save_result(result, output_path=None):
    """保存识别结果为文本文件

    Args:
        result: recognize_image返回的结果
        output_path: 输出路径，默认为自动生成

    Returns:
        Path: 保存的文件路径
    """
    if not result.get("success"):
        return None

    ensure_output_dir()

    if output_path is None:
        image_name = Path(result["image_path"]).stem
        output_name = f"{image_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        output_path = OUTPUT_DIR / output_name

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# 凡心OCR识别结果\n")
        f.write(f"图片: {result['image_path']}\n")
        f.write(f"语言: {result['lang']}\n")
        f.write(f"置信度: {result.get('confidence', 'N/A')}\n")
        f.write(f"字符数: {result['char_count']}\n")
        f.write(f"时间: {result['timestamp']}\n")
        f.write(f"\n{'='*50}\n\n")
        f.write(result["text"])

    return output_path


def main():
    parser = argparse.ArgumentParser(description="凡心引擎·OCR文字识别模块")
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # recognize子命令
    rec_parser = subparsers.add_parser("recognize", help="识别单张图片")
    rec_parser.add_argument("image", help="图片路径")
    rec_parser.add_argument("--lang", default="chi_sim+eng", help="语言包 (默认: chi_sim+eng)")
    rec_parser.add_argument("--psm", type=int, default=3, help="页面分割模式 (默认: 3)")
    rec_parser.add_argument("--save", action="store_true", help="保存结果为文本文件")

    # batch子命令
    batch_parser = subparsers.add_parser("batch", help="批量识别目录下所有图片")
    batch_parser.add_argument("dir", help="目录路径")
    batch_parser.add_argument("--lang", default="chi_sim+eng", help="语言包")
    batch_parser.add_argument("--recursive", action="store_true", help="递归子目录")

    # detect子命令
    det_parser = subparsers.add_parser("detect", help="检测图片方向和脚本")
    det_parser.add_argument("image", help="图片路径")

    args = parser.parse_args()

    if args.command == "recognize":
        result = recognize_image(args.image, lang=args.lang, psm=args.psm)
        if result["success"]:
            print(f"[凡心OCR] 识别成功 (置信度: {result.get('confidence', 'N/A')}, 字符数: {result['char_count']})")
            print(f"\n{'='*50}\n")
            print(result["text"])
            if args.save:
                saved = save_result(result)
                print(f"\n[凡心OCR] 结果已保存: {saved}")
        else:
            print(f"[凡心OCR] 识别失败: {result['error']}")
            sys.exit(1)

    elif args.command == "batch":
        result = batch_recognize(args.dir, lang=args.lang, recursive=args.recursive)
        print(f"\n[凡心OCR] 批量识别完成: 总计{result['total']}, 成功{result['success_count']}, 失败{result['failed_count']}")

    elif args.command == "detect":
        result = detect_orientation(args.image)
        if result["success"]:
            print(f"[凡心OCR] 方向检测成功")
            print(f"  方向: {result.get('orientation', 'N/A')}度")
            print(f"  脚本: {result.get('script', 'N/A')}")
            print(f"  方向置信度: {result.get('orientation_confidence', 'N/A')}")
            print(f"  脚本置信度: {result.get('script_confidence', 'N/A')}")
        else:
            print(f"[凡心OCR] 方向检测失败: {result['error']}")
            sys.exit(1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
