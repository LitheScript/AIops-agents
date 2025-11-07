# AIOps RCA Agent 使用指南

## 概述

本项目实现了readme.md中描述的完整AIOps根因定位（RCA）智能体框架，包含6个部分的完整实现：

1. **第1部分：基础ReAct智能体** - 快速启动，封装现有工具
2. **第2部分：健壮工具设计** - RAG指标搜索和相关性分析
3. **第3部分：RAG知识库** - 历史事件、Runbooks和架构图索引
4. **第4部分：高级推理框架** - Reflexion循环和TSC
5. **第5部分：多智能体架构** - Sherlock架构
6. **第6部分：结构化输出** - Pydantic RCA报告模型

## 安装

```bash
# 安装依赖
pip install -r requirements.txt

# 或使用setup.py
pip install -e .
```

## 配置

创建 `.env` 文件（参考 `.env.example`）：

```env
PROMETHEUS_ENDPOINT=http://localhost:9090
OPENAI_API_KEY=your-api-key
SILICONFLOW_API_KEY=your-api-key
VECTOR_STORE_PATH=./vector_store
KNOWLEDGE_BASE_PATH=./knowledge_base
```

## 使用方法

### 1. 命令行使用

```bash
# 使用结构化输出模式（推荐）
python main.py \
    --mode structured \
    --incident-id INC-2024-001 \
    --query "payment服务延迟飙升，请分析根因" \
    --output report.json \
    --save-to-kb

# 使用基础ReAct模式
python main.py --mode basic --query "调查payment服务的延迟问题"

# 使用Reflexion模式
python main.py --mode reflexion --query "payment服务出现503错误"

# 使用TSC模式（多轨迹并行）
python main.py --mode tsc --query "payment服务延迟飙升"

# 使用Sherlock多智能体模式
python main.py --mode sherlock --query "K8s Pod frontend-xyz 进入CrashLoopBackOff状态"
```

### 2. Python代码使用

```python
from mcp_tools.config import Settings
from agents.part6_structured_output.report import (
    create_structured_output_agent,
    save_report_to_knowledge_base,
)
from agents.part4_advanced_reasoning.reflexion import create_reflexion_agent

# 初始化设置
settings = Settings()

# 创建智能体
base_agent = create_reflexion_agent(settings)
structured_agent = create_structured_output_agent(settings, base_agent)

# 运行分析
report = structured_agent(
    initial_message="payment服务延迟飙升，请分析根因",
    incident_id="INC-2024-001"
)

# 保存报告
print(report.json(indent=2, ensure_ascii=False))
save_report_to_knowledge_base(report, settings.knowledge_base_path)
```

## 知识库索引

在使用RAG功能之前，需要索引知识库：

```python
from agents.part3_rag.knowledge_base import (
    initialize_rag_tools,
    index_incident_reports,
    index_runbooks,
    index_architecture_diagrams,
)
from mcp_tools.config import Settings

settings = Settings()
initialize_rag_tools(settings)

# 索引事件报告
index_incident_reports("./knowledge_base/incidents.json")

# 索引Runbooks
index_runbooks("./knowledge_base/runbooks/")

# 索引架构图
index_architecture_diagrams("./knowledge_base/architecture/")
```

## 项目结构

```
AIOps_agents/
├── mcp_tools/                    # MCP工具库
│   ├── config.py                 # 配置管理
│   ├── schemas.py                # Pydantic数据模型
│   ├── tools.py                  # 核心工具函数
│   ├── time_parser.py            # 时间解析
│   └── rate_limiter.py           # 速率限制
├── agents/                       # 智能体实现
│   ├── part1_basic_react/        # 基础ReAct
│   ├── part2_robust_tools/       # 健壮工具
│   ├── part3_rag/                # RAG知识库
│   ├── part4_advanced_reasoning/ # 高级推理
│   ├── part5_multi_agent/        # 多智能体
│   └── part6_structured_output/  # 结构化输出
├── examples/                     # 使用示例
├── main.py                       # 主入口
├── requirements.txt              # 依赖
└── README.md                     # 项目说明
```

## 功能特性

### 工具能力

- **指标查询**: 查询Prometheus指标列表和时间序列数据
- **指标选择**: 基于LLM的三阶段指标筛选
- **异常检测**: 使用MAD算法检测指标异常
- **相关性分析**: 基于CoFlux方法的指标相关性分析
- **RAG搜索**: 语义搜索相关指标和历史知识

### 智能体能力

- **ReAct循环**: 推理和行动交替进行
- **Reflexion**: 自我评估和改进
- **TSC**: 多轨迹并行运行，提高鲁棒性
- **多智能体**: 专业智能体协作（Observability, Diagnostic, Persistence, Knowledge）
- **结构化输出**: 强制Pydantic格式的RCA报告

## 注意事项

1. **Prometheus连接**: 确保Prometheus端点可访问
2. **API密钥**: 需要OpenAI或SiliconFlow API密钥
3. **向量存储**: 首次使用RAG功能需要索引知识库
4. **资源消耗**: TSC模式会运行多个轨迹，消耗更多资源

## 扩展开发

### 添加新工具

在 `agents/part2_robust_tools/tools.py` 中添加：

```python
@tool
def your_new_tool(param: str) -> str:
    """工具描述（LLM会根据这个描述决定何时使用）"""
    # 实现逻辑
    return result
```

### 添加新智能体

参考 `agents/part5_multi_agent/sherlock.py` 中的专业智能体实现。

### 自定义RAG源

在 `agents/part3_rag/knowledge_base.py` 中添加新的索引函数。

## 故障排除

1. **导入错误**: 确保所有依赖已安装
2. **API错误**: 检查API密钥和端点配置
3. **向量存储错误**: 确保向量存储路径存在且有写权限
4. **Prometheus错误**: 检查Prometheus端点是否可访问

## 参考文档

详细的设计文档和理论背景请参考 `readme.md`。

