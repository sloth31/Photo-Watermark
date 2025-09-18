"""
Photo Watermark CLI 主程序

根据项目 PRD，实现图片批量添加拍摄时间水印的命令行工具。
"""

import argparse
import os
from typing import List
from PIL import Image, ImageDraw, ImageFont
import piexif
import shutil

def parse_args():
    parser = argparse.ArgumentParser(description="批量为图片添加拍摄时间水印")
    parser.add_argument('--path', type=str, required=True, help='图片文件或目录路径')
    parser.add_argument('--font-size', type=int, default=24, help='水印字体大小，默认24')
    parser.add_argument('--color', type=str, default='#000000', help='水印颜色，默认黑色')
    parser.add_argument('--position', type=str, default='bottom-right', choices=['top-left', 'center', 'bottom-right'], help='水印位置')
    return parser.parse_args()

def get_image_files(path: str) -> List[str]:
    """
    获取目录下所有图片文件（支持 jpg, jpeg, png）。
    如果 path 是文件，则直接返回。
    """
    exts = ('.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG')
    if os.path.isfile(path) and path.lower().endswith(exts):
        return [path]
    files = []
    for root, _, filenames in os.walk(path):
        for fname in filenames:
            if fname.lower().endswith(exts):
                files.append(os.path.join(root, fname))
    return files

def get_exif_datetime_and_location(img_path: str):
    """
    读取图片 EXIF 拍摄时间和地点（如有），返回 'YYYY-MM-DD HH:MM' 和 地点字符串。
    """
    date = ""
    location = ""
    try:
        exif_dict = piexif.load(img_path)
        date_str = exif_dict['Exif'].get(piexif.ExifIFD.DateTimeOriginal)
        if date_str:
            # EXIF 日期格式为 'YYYY:MM:DD HH:MM:SS'
            date_full = date_str.decode().replace(':', '-', 2)
            date = date_full[:16]  # 'YYYY-MM-DD HH:MM'
        # GPS 信息
        gps = exif_dict.get('GPS', {})
        if gps:
            def dms_to_deg(dms, ref):
                deg = dms[0][0] / dms[0][1]
                min = dms[1][0] / dms[1][1]
                sec = dms[2][0] / dms[2][1]
                val = deg + min / 60 + sec / 3600
                if ref in ['S', 'W']:
                    val = -val
                return val
            lat = lon = None
            if piexif.GPSIFD.GPSLatitude in gps and piexif.GPSIFD.GPSLatitudeRef in gps:
                lat = dms_to_deg(gps[piexif.GPSIFD.GPSLatitude], gps[piexif.GPSIFD.GPSLatitudeRef].decode())
            if piexif.GPSIFD.GPSLongitude in gps and piexif.GPSIFD.GPSLongitudeRef in gps:
                lon = dms_to_deg(gps[piexif.GPSIFD.GPSLongitude], gps[piexif.GPSIFD.GPSLongitudeRef].decode())
            if lat and lon:
                location = f"({lat:.5f}, {lon:.5f})"
    except Exception:
        pass
    return date, location

def add_watermark(img_path: str, font_size: int, color: str, position: str, out_path: str):
    date, location = get_exif_datetime_and_location(img_path)
    img = Image.open(img_path)
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    w, h = img.size
    adaptive_font_size = int(h * 0.25)
    txt_layer = Image.new('RGBA', img.size, (255,255,255,0))
    draw = ImageDraw.Draw(txt_layer)
    # 字体设置，优先使用 Arial，找不到则用默认
    try:
        font = ImageFont.truetype("arial.ttf", adaptive_font_size)
    except:
        font = ImageFont.load_default()
    # 构造水印内容：仅年月日和地点
    if not date:
        lines = ["无拍摄时间信息", ""]
    else:
        date_part = date.split(' ')[0] if ' ' in date else date
        lines = [date_part, location if location else ""]
    # 计算每行文本尺寸，取最大宽度和总高度
    line_sizes = []
    for line in lines:
        try:
            size = font.getsize(line)
        except AttributeError:
            bbox = font.getbbox(line)
            size = (bbox[2] - bbox[0], bbox[3] - bbox[1])
        line_sizes.append(size)
    max_width = max(s[0] for s in line_sizes)
    total_height = sum(s[1] for s in line_sizes) + int(adaptive_font_size*0.2)
    margin = int(min(w, h) * 0.04)
    if position == 'top-left':
        x = margin
        y = margin
    elif position == 'center':
        x = (w - max_width) // 2
        y = (h - total_height) // 2
    else:
        x = w - max_width - margin
        y = h - total_height - margin
    # 背景框
    bg_padding = int(adaptive_font_size * 0.2)
    bg_xy = (x - bg_padding, y - bg_padding, x + max_width + bg_padding, y + total_height + bg_padding)
    draw.rectangle(bg_xy, fill=(0,0,0,160))
    # 绘制两行文字
    cur_y = y
    for idx, line in enumerate(lines):
        draw.text((x, cur_y), line, font=font, fill=color if color != '#000000' else '#FFFF00', stroke_width=3, stroke_fill="#FFFFFF")
        cur_y += line_sizes[idx][1] + int(adaptive_font_size*0.2)
    watermarked = Image.alpha_composite(img, txt_layer).convert('RGB')
    watermarked.save(out_path)

def safe_color(color: str) -> str:
    """
    检查颜色字符串合法性，非法则返回默认黑色。
    """
    if isinstance(color, str) and color.startswith('#') and len(color) in (7, 4):
        return color
    return '#000000'

def safe_font_size(size: int) -> int:
    """
    检查字体大小合法性，非法则返回默认24。
    """
    try:
        s = int(size)
        return max(8, min(s, 128))
    except:
        return 128

if __name__ == "__main__":
    args = parse_args()
    image_files = get_image_files(args.path)
    if not image_files:
        print("未找到图片文件，请检查路径和格式。")
        exit(1)
    # 输出目录
    if os.path.isfile(args.path):
        out_dir = os.path.join(os.path.dirname(args.path), os.path.basename(os.path.dirname(args.path)) + "_watermark")
    else:
        out_dir = args.path.rstrip('/').rstrip('\\') + "_watermark"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except Exception as e:
        print(f"创建输出目录失败: {e}")
        exit(1)
    print(f"输出目录: {out_dir}")
    for f in image_files:
        out_path = os.path.join(out_dir, os.path.basename(f))
        try:
            add_watermark(f, args.font_size, safe_color(args.color), args.position, out_path)
            print(f"已处理: {f} -> {out_path}")
        except Exception as e:
            print(f"处理失败: {f}, 错误: {e}")
    print("全部图片水印处理完成！")
