# UV配置文件和使用说明

## 📋 UV已配置完成

已创建以下文件：
- ✅ `pyproject.toml` - UV项目配置文件
- ✅ `.venv/` - 虚拟环境目录（已创建）

## 🚀 安装依赖

由于网络连接问题，请手动运行以下命令：

### 方法1: 使用UV（推荐）

```bash
# 激活虚拟环境
source .venv/bin/activate

# 安装依赖（使用默认源）
uv pip install -r requirements.txt

# 或使用国内镜像源（如果网络慢）
uv pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 方法2: 使用UV sync（基于pyproject.toml）

```bash
# 激活虚拟环境
source .venv/bin/activate

# 同步依赖
uv sync
```

### 方法3: 分步安装（如果遇到问题）

```bash
source .venv/bin/activate

# 先安装核心依赖
uv pip install langchain langchain-core langchain-openai langchain-community langchain-text-splitters langgraph

# 再安装其他依赖
uv pip install pydantic pydantic-settings faiss-cpu openai numpy pandas pytz python-dateutil requests httpx python-dotenv unstructured pypdf
```

## ✅ 验证安装

安装完成后，运行：

```bash
python check_dependencies.py
```

## 📝 注意事项

1. UV虚拟环境在 `.venv` 目录
2. 每次使用前需要激活：`source .venv/bin/activate`
3. 如果网络有问题，可以：
   - 检查代理设置
   - 使用国内镜像源
   - 分步安装依赖

## 🔧 网络问题排查

如果遇到连接问题：

1. **检查代理设置**:
   ```bash
   echo $HTTP_PROXY
   echo $HTTPS_PROXY
   ```

2. **临时禁用代理**:
   ```bash
   unset HTTP_PROXY
   unset HTTPS_PROXY
   ```

3. **使用国内镜像**:
   ```bash
   uv pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

