# ModelScope集成指南

## 概述

本项目已集成ModelScope模型服务，支持使用ModelScope提供的多个大模型进行AIOps RCA分析。

## 支持的ModelScope模型

- `Qwen/Qwen3-Next-80B-A3B-Thinking`
- `ZhipuAI/GLM-4.6`
- `Qwen/Qwen3-Coder-480B-A35B-Instruct`
- `Qwen/Qwen3-235B-A22B-Thinking-2507`

## 配置方法

### 方法1：环境变量

```bash
export MODELSCOPE_API_KEY="ms-43dbfb8b-60e9-4fae-88d0-83a58aab1d6b"
export MODELSCOPE_BASE_URL="https://api-inference.modelscope.cn/v1/chat/completions"
export MODELSCOPE_MODEL="Qwen/Qwen3-Next-80B-A3B-Thinking"
export PROMETHEUS_ENDPOINT="http://localhost:9090"
```

### 方法2：.env文件

创建`.env`文件：

```env
MODELSCOPE_API_KEY=ms-43dbfb8b-60e9-4fae-88d0-83a58aab1d6b
MODELSCOPE_BASE_URL=https://api-inference.modelscope.cn/v1/chat/completions
MODELSCOPE_MODEL=Qwen/Qwen3-Next-80B-A3B-Thinking
PROMETHEUS_ENDPOINT=http://localhost:9090
```

### 方法3：代码配置

```python
from mcp_tools.config import Settings

settings = Settings(
    modelscope_api_key="ms-43dbfb8b-60e9-4fae-88d0-83a58aab1d6b",
    modelscope_base_url="https://api-inference.modelscope.cn/v1/chat/completions",
    modelscope_model="Qwen/Qwen3-Next-80B-A3B-Thinking",
    prometheus_endpoint="http://localhost:9090",
)
```

## 使用示例

### 1. 使用MCP工具

```python
from mcp_tools.config import Settings
from mcp_tools.tools import handle_select_metrics

settings = Settings(
    modelscope_api_key="ms-43dbfb8b-60e9-4fae-88d0-83a58aab1d6b",
    modelscope_model="Qwen/Qwen3-Next-80B-A3B-Thinking",
)

result = handle_select_metrics(
    settings,
    {
        "question": "payment服务延迟飙升，请分析根因",
        "top_k": 5,
    },
    None
)

print(result)
```

### 2. 使用智能体

```python
from mcp_tools.config import Settings
from agents.part1_basic_react.agent import create_react_agent

settings = Settings(
    modelscope_api_key="ms-43dbfb8b-60e9-4fae-88d0-83a58aab1d6b",
    modelscope_model="Qwen/Qwen3-Next-80B-A3B-Thinking",
)

agent = create_react_agent(settings)
result = agent.invoke({
    "messages": [{"role": "user", "content": "payment服务延迟飙升"}]
})
```

## 技术实现

### ModelScope API兼容性

ModelScope使用OpenAI兼容的API接口，因此我们复用`OpenAILLMClient`：

```python
llm = create_llm_client(
    provider="openai",  # 使用OpenAI兼容接口
    api_key=settings.modelscope_api_key,
    base_url=settings.modelscope_base_url,
    model=settings.modelscope_model,
    temperature=0.7,
    max_tokens=4096,
)
```

### 优先级顺序

系统按以下顺序查找API密钥：
1. `MODELSCOPE_API_KEY` 环境变量
2. `settings.modelscope_api_key`
3. `SILICONFLOW_API_KEY` 环境变量
4. `settings.siliconflow_api_key`
5. `OPENAI_API_KEY` 环境变量

如果找到ModelScope配置，优先使用ModelScope；否则回退到SiliconFlow或OpenAI。

## 测试

运行测试脚本：

```bash
python3 test_modelscope.py
```

测试脚本会：
1. 测试获取指标列表
2. 测试使用ModelScope选择相关指标
3. 显示诊断结果

## 真实Prometheus工具集成

项目已集成`llm_metrics`文件夹中的真实Prometheus工具：

- ✅ `PrometheusClient`: 真实的Prometheus API客户端
- ✅ `MetricCache`: 指标缓存管理
- ✅ `DiagnosisService`: 三阶段指标选择服务
- ✅ `LLMClient`: 支持多种LLM提供商

如果`llm_metrics`文件夹不可用，系统会自动回退到占位符实现。

## 故障排除

### 1. 导入错误

如果遇到`ModuleNotFoundError`，确保已安装依赖：

```bash
pip install -r requirements.txt
```

### 2. Prometheus连接失败

检查Prometheus端点是否可访问：

```bash
curl http://localhost:9090/-/healthy
```

### 3. ModelScope API错误

- 检查API密钥是否正确
- 检查模型名称是否正确
- 检查网络连接

## 模型选择建议

| 模型 | 特点 | 适用场景 |
|------|------|---------|
| Qwen3-Next-80B-A3B-Thinking | 思考链模型，推理能力强 | 复杂根因分析 |
| GLM-4.6 | 通用大模型 | 一般诊断任务 |
| Qwen3-Coder-480B | 代码理解能力强 | 涉及代码/配置的问题 |
| Qwen3-235B-Thinking | 大型思考链模型 | 最复杂的诊断场景 |

## 下一步

1. 测试不同ModelScope模型的效果
2. 根据实际场景选择最适合的模型
3. 优化提示词以获得更好的结果
4. 集成到生产环境
