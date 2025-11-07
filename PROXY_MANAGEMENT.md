# 代理管理说明

## 🔧 清除代理环境变量

如果遇到网络连接问题，可能是代理设置导致的。请运行：

```bash
# 方法1: 使用脚本（推荐）
bash unset_proxy.sh

# 方法2: 手动清除
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy NO_PROXY no_proxy
```

## 📝 永久清除代理

如果代理是在shell配置文件中设置的（如 `~/.zshrc` 或 `~/.bashrc`），需要编辑这些文件：

```bash
# 编辑配置文件
nano ~/.zshrc  # 或 ~/.bashrc

# 注释掉或删除以下行：
# export HTTP_PROXY=...
# export HTTPS_PROXY=...
# export http_proxy=...
# export https_proxy=...
# export ALL_PROXY=...

# 重新加载配置
source ~/.zshrc  # 或 source ~/.bashrc
```

## ✅ 验证代理已清除

```bash
env | grep -i proxy
```

如果没有输出，说明代理已清除。

## 🚀 清除后安装依赖

```bash
# 1. 清除代理
bash unset_proxy.sh

# 2. 激活虚拟环境
source .venv/bin/activate

# 3. 安装依赖
uv pip install -r requirements.txt
```

## ⚠️ 注意事项

1. **当前shell**: `unset` 命令只影响当前shell会话
2. **新shell**: 如果打开新的终端，代理可能还会存在
3. **永久清除**: 需要编辑shell配置文件才能永久清除

## 🔍 检查代理来源

```bash
# 检查shell配置文件
grep -i proxy ~/.zshrc ~/.bashrc ~/.bash_profile ~/.profile 2>/dev/null

# 检查系统代理设置（macOS）
networksetup -getwebproxy Wi-Fi
networksetup -getsecurewebproxy Wi-Fi
```

