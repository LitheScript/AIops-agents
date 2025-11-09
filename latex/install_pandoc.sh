#!/bin/bash
# 清除代理并安装pandoc

echo "🔧 清除所有代理设置..."

# 清除环境变量
unset http_proxy
unset https_proxy
unset HTTP_PROXY
unset HTTPS_PROXY
unset all_proxy
unset ALL_PROXY
unset HOMEBREW_HTTP_PROXY
unset HOMEBREW_HTTPS_PROXY

# 设置不使用代理
export HOMEBREW_NO_PROXY=1
export NO_PROXY="*"

# 清除git代理
git config --global --unset http.proxy 2>/dev/null
git config --global --unset https.proxy 2>/dev/null

# 清除npm代理
npm config delete proxy 2>/dev/null
npm config delete https-proxy 2>/dev/null

echo "✅ 代理已清除"
echo ""

# 检查pandoc是否已安装
if command -v pandoc &> /dev/null; then
    echo "✅ pandoc已安装: $(pandoc --version | head -1)"
    exit 0
fi

echo "📦 开始安装pandoc..."
echo ""

# 安装pandoc
brew install pandoc

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ pandoc安装成功！"
    pandoc --version | head -3
else
    echo ""
    echo "❌ pandoc安装失败"
    echo ""
    echo "💡 替代方案："
    echo "  1. 手动下载: https://github.com/jgm/pandoc/releases"
    echo "  2. 或使用在线转换工具"
    exit 1
fi

