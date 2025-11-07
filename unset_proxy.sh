#!/bin/bash
# 代理管理脚本 - 用于清除和设置代理

echo "=" | head -c 60 && echo ""
echo "代理管理工具"
echo "=" | head -c 60 && echo ""

# 显示当前代理设置
echo ""
echo "当前代理设置:"
env | grep -i proxy || echo "  无代理设置"

# 清除所有代理
echo ""
echo "正在清除所有代理环境变量..."
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy NO_PROXY no_proxy

# 确认清除结果
echo ""
echo "清除后的状态:"
env | grep -i proxy || echo "  ✅ 已清除所有代理"

# 测试网络连接
echo ""
echo "测试网络连接..."
if ping -c 1 pypi.org > /dev/null 2>&1; then
    echo "  ✅ 可以访问 pypi.org"
else
    echo "  ⚠️  无法访问 pypi.org，可能需要检查网络"
fi

echo ""
echo "=" | head -c 60 && echo ""
echo "使用说明:"
echo "  1. 运行此脚本清除代理: bash unset_proxy.sh"
echo "  2. 然后运行: source .venv/bin/activate"
echo "  3. 安装依赖: uv pip install -r requirements.txt"
echo "=" | head -c 60 && echo ""

