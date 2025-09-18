#!/bin/zsh
# 一键运行 Photo Watermark CLI 项目

usage() {
  echo "用法: ./run.sh <图片路径> [颜色] [位置]"
  echo "参数说明："
  echo "  <图片路径>   必填，图片文件或目录路径"
  echo "  [颜色]       可选，默认#000000"
  echo "  [位置]       可选，默认bottom-right，可选值: top-left center bottom-right"
  echo "示例: ./run.sh /path/to/images '#FF0000' bottom-right"
}

if [[ $# -lt 1 ]]; then
  usage
  exit 1
fi

IMG_PATH="$1"
FONT_SIZE="128"  # 强制最大号字体
COLOR="${2:-#000000}"
POSITION="${3:-bottom-right}"

python3 photo_watermark.py --path "$IMG_PATH" --font-size "$FONT_SIZE" --color "$COLOR" --position "$POSITION"

if [[ $? -ne 0 ]]; then
  echo "运行失败，请检查参数或图片路径。"
  usage
  exit 1
fi
