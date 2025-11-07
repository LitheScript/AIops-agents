# UV使用指南

## 🚀 快速开始

### 1. 创建虚拟环境

```bash
uv venv
```

### 2. 激活虚拟环境

```bash
source .venv/bin/activate
```

### 3. 安装依赖

**方法1: 使用requirements.txt**
```bash
uv pip install -r requirements.txt
```

**方法2: 使用pyproject.toml（推荐）**
```bash
uv sync
```

**方法3: 使用国内镜像源（如果网络慢）**
```bash
uv pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 4. 检查依赖

```bash
python check_dependencies.py
```

---

## 📦 UV的优势

- ⚡ **速度快**: 比pip快10-100倍
- 🔒 **可靠**: 使用Rust编写，更稳定
- 📦 **兼容**: 完全兼容pip和requirements.txt
- 🎯 **简单**: 命令简洁直观

---

## 🛠️ 常用命令

```bash
# 创建虚拟环境
uv venv

# 安装依赖
uv pip install -r requirements.txt

# 安装单个包
uv pip install package-name

# 列出已安装的包
uv pip list

# 卸载包
uv pip uninstall package-name

# 更新包
uv pip install --upgrade package-name

# 导出依赖
uv pip freeze > requirements.txt
```

---

## 🔧 配置镜像源

如果需要使用国内镜像源，可以创建 `~/.pip/pip.conf`:

```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
```

或者在命令中使用 `-i` 参数。

---

## 📝 注意事项

1. UV创建的虚拟环境在 `.venv` 目录
2. 激活后使用 `uv pip` 而不是 `pip`
3. 也可以直接使用 `uv sync` 同步pyproject.toml中的依赖

---

## 🎯 推荐工作流

```bash
# 1. 创建虚拟环境
uv venv

# 2. 激活虚拟环境
source .venv/bin/activate

# 3. 安装依赖
uv pip install -r requirements.txt

# 4. 验证安装
python check_dependencies.py
```

