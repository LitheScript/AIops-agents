#!/bin/bash
# Word文档转LaTeX脚本
# 使用方法: ./convert_docx_to_tex.sh

# 检查pandoc是否安装
if ! command -v pandoc &> /dev/null; then
    echo "❌ pandoc未安装"
    echo ""
    echo "请先安装pandoc："
    echo "  方法1: brew install pandoc"
    echo "  方法2: 从 https://pandoc.org/installing.html 下载安装"
    echo ""
    echo "如果网络有问题，可以："
    echo "  1. 清除代理: unset http_proxy https_proxy"
    echo "  2. 或使用国内镜像安装"
    exit 1
fi

# 输入文件
INPUT_FILE="前期合作报告_20251107(1).docx"
OUTPUT_FILE="前期合作报告_20251107.tex"

# 检查输入文件是否存在
if [ ! -f "$INPUT_FILE" ]; then
    echo "❌ 文件不存在: $INPUT_FILE"
    exit 1
fi

echo "🔄 正在转换: $INPUT_FILE -> $OUTPUT_FILE"
echo ""

# 转换命令
# --wrap=none: 不自动换行
# --standalone: 生成独立的LaTeX文档
# --toc: 生成目录
pandoc "$INPUT_FILE" \
    -o "$OUTPUT_FILE" \
    --wrap=none \
    --standalone \
    --toc \
    --pdf-engine=xelatex \
    -V CJKmainfont="Songti SC" \
    -V geometry:margin=2cm \
    2>&1

if [ $? -eq 0 ]; then
    echo "✅ 转换成功！"
    echo "📄 输出文件: $OUTPUT_FILE"
    echo ""
    echo "💡 提示："
    echo "  - 转换后的LaTeX文件可能需要手动调整格式"
    echo "  - 中文支持需要xelatex编译器"
    echo "  - 可以合并到现有的readme.tex中"
else
    echo "❌ 转换失败"
    exit 1
fi

