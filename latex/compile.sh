#!/bin/bash
# LaTeX编译脚本
# 使用方法: ./latex/compile.sh

cd "$(dirname "$0")" || exit 1

echo "正在编译LaTeX文档..."
latexmk -xelatex -synctex=1 -interaction=nonstopmode readme.tex

if [ $? -eq 0 ]; then
    echo "✅ 编译成功！PDF文件: readme.pdf"
else
    echo "❌ 编译失败，请检查错误信息"
    exit 1
fi

