# 依赖安装指南

## 📦 完整依赖列表

本项目需要以下依赖包：

### 核心依赖
- `langchain>=0.1.0` - LangChain核心库
- `langchain-core>=0.1.0` - LangChain核心组件
- `langchain-openai>=0.0.5` - OpenAI集成
- `langchain-community>=0.0.20` - 社区集成（FAISS、文档加载器等）
- `langchain-text-splitters>=0.0.1` - 文本分割器
- `langgraph>=0.0.20` - LangGraph工作流

### 数据验证
- `pydantic>=2.0.0` - 数据验证
- `pydantic-settings>=2.0.0` - 配置管理

### 向量存储和嵌入
- `faiss-cpu>=1.7.4` - FAISS向量数据库（CPU版本）
- `openai>=1.12.0` - OpenAI API客户端

### 文档处理
- `unstructured>=0.11.0` - 非结构化文档处理
- `pypdf>=4.0.0` - PDF处理

### 时间处理
- `pytz>=2024.1` - 时区处理
- `python-dateutil>=2.8.2` - 日期解析

### 数据处理
- `numpy>=1.24.0` - 数值计算
- `pandas>=2.0.0` - 数据分析

### HTTP客户端
- `requests>=2.31.0` - HTTP请求库
- `httpx>=0.25.0` - 异步HTTP客户端

### 工具
- `python-dotenv>=1.0.0` - 环境变量管理

---

## 🚀 安装方法

### 方法1: 使用requirements.txt（推荐）

```bash
pip install -r requirements.txt
```

### 方法2: 使用setup.py

```bash
pip install -e .
```

### 方法3: 分步安装

如果遇到依赖冲突，可以分步安装：

```bash
# 1. 安装核心依赖
pip install langchain langchain-core langchain-openai langchain-community langchain-text-splitters langgraph

# 2. 安装数据验证
pip install pydantic pydantic-settings

# 3. 安装向量存储
pip install faiss-cpu openai

# 4. 安装文档处理
pip install unstructured pypdf

# 5. 安装其他依赖
pip install pytz python-dateutil numpy pandas requests httpx python-dotenv
```

---

## ⚠️ 常见问题

### 1. faiss-cpu安装失败

如果`faiss-cpu`安装失败，可以尝试：

```bash
# macOS
brew install faiss

# 或使用conda
conda install -c conda-forge faiss-cpu

# 或使用pip（可能需要先安装系统依赖）
pip install faiss-cpu
```

### 2. langchain版本冲突

如果遇到版本冲突，可以尝试：

```bash
# 升级所有langchain相关包
pip install --upgrade langchain langchain-core langchain-openai langchain-community langchain-text-splitters langgraph
```

### 3. 缺少系统依赖

某些包可能需要系统依赖：

**macOS**:
```bash
brew install poppler  # 用于PDF处理
```

**Ubuntu/Debian**:
```bash
sudo apt-get install poppler-utils
```

---

## 🔍 验证安装

安装完成后，可以运行以下命令验证：

```python
# 测试导入
python -c "
import langchain
import langchain_core
import langchain_openai
import langchain_community
import langchain_text_splitters
import langgraph
import faiss
import numpy
print('✅ 所有依赖已正确安装')
"
```

---

## 📝 依赖说明

### 为什么需要这些依赖？

1. **langchain系列**: 用于构建LLM应用和工具链
2. **langchain-text-splitters**: 用于RAG知识库的文本分割
3. **faiss-cpu**: 用于向量相似度搜索
4. **numpy**: 用于数值计算和相关性分析
5. **pydantic**: 用于数据验证和结构化输出
6. **requests/httpx**: 用于Prometheus API调用

### 可选依赖

某些功能是可选的，如果不需要可以跳过：

- `unstructured`: 如果不需要处理复杂文档格式
- `pypdf`: 如果不需要处理PDF文件
- `pandas`: 如果不需要数据分析功能

---

## 🎯 最小安装

如果只需要核心功能，可以只安装：

```bash
pip install langchain langchain-core langchain-openai langchain-community langchain-text-splitters langgraph pydantic pydantic-settings faiss-cpu openai numpy requests python-dotenv
```

---

## 📚 相关文档

- [LangChain文档](https://python.langchain.com/)
- [LangGraph文档](https://langchain-ai.github.io/langgraph/)
- [FAISS文档](https://github.com/facebookresearch/faiss)

