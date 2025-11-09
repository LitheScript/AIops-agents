#!/bin/bash
# Mermaid图表编译脚本
# 将.mmd文件编译为PNG图片，用于插入LaTeX文档
# 使用方法: ./compile_mermaid.sh [input.mmd] [output.png]

set -e

# 检查参数
if [ $# -lt 1 ]; then
    echo "用法: $0 <input.mmd> [output.png]"
    echo "示例: $0 roadmap.mmd roadmap.png"
    exit 1
fi

INPUT_FILE="$1"
OUTPUT_FILE="${2:-${INPUT_FILE%.mmd}.png}"

# 检查输入文件是否存在
if [ ! -f "$INPUT_FILE" ]; then
    echo "❌ 错误: 文件不存在: $INPUT_FILE"
    exit 1
fi

# 检查mmdc是否安装
if ! command -v mmdc &> /dev/null; then
    echo "❌ mermaid-cli (mmdc) 未安装"
    echo ""
    echo "请先安装 mermaid-cli:"
    echo "  npm install -g @mermaid-js/mermaid-cli"
    echo ""
    echo "如果网络有问题，可以："
    echo "  1. 清除代理: unset http_proxy https_proxy"
    echo "  2. 或使用国内npm镜像: npm config set registry https://registry.npmmirror.com"
    exit 1
fi

echo "🔄 正在编译: $INPUT_FILE -> $OUTPUT_FILE"

# 编译Mermaid图表
mmdc -i "$INPUT_FILE" -o "$OUTPUT_FILE" \
    --width 1600 \
    --height 1200 \
    --backgroundColor white \
    --theme default

if [ $? -eq 0 ]; then
    echo "✅ 编译成功！"
    echo "📄 输出文件: $OUTPUT_FILE"
    echo ""
    echo "💡 在LaTeX中使用:"
    echo "  \\begin{figure}[H]"
    echo "    \\centering"
    echo "    \\includegraphics[width=0.9\\textwidth]{$OUTPUT_FILE}"
    echo "    \\caption{Mermaid图表标题}"
    echo "  \\end{figure}"
else
    echo "❌ 编译失败"
    exit 1
fi

