# AIOps RCA Agent 技术路线详解

## 📋 目录
1. [整体技术路线](#整体技术路线)
2. [MCP工具集成架构](#mcp工具集成架构)
3. [各层实现细节](#各层实现细节)
4. [数据流向](#数据流向)
5. [扩展指南](#扩展指南)

---

## 🎯 整体技术路线

### 技术栈分层架构

```
┌─────────────────────────────────────────────────────────┐
│  第6层：结构化输出层 (Structured Output)                │
│  - Pydantic RCA报告模型                                  │
│  - 强制结构化输出                                        │
│  - 自我完善反馈循环                                      │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  第5层：多智能体协调层 (Multi-Agent Orchestration)        │
│  - OrchestratorAgent (任务路由)                          │
│  - ObservabilityAgent (指标分析)                        │
│  - DiagnosticAgent (基础设施)                           │
│  - PersistenceAgent (数据库)                            │
│  - KnowledgeAgent (知识检索)                            │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  第4层：高级推理层 (Advanced Reasoning)                   │
│  - Reflexion循环 (自我评估)                              │
│  - TSC轨迹自洽性 (多轨迹并行)                            │
│  - Flow-of-Action (SOP指导)                             │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  第3层：知识增强层 (RAG Knowledge Base)                  │
│  - 历史事件索引                                          │
│  - Runbooks索引                                          │
│  - 架构图索引 (多模态)                                   │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  第2层：工具增强层 (Enhanced Tools)                      │
│  - find_relevant_metrics (RAG搜索)                      │
│  - find_correlated_metrics (CoFlux相关性)               │
│  - get_service_dependencies (拓扑)                      │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  第1层：基础工具层 (Basic Tools)                         │
│  - LangChain @tool 装饰器封装                           │
│  - ReAct循环 (LangGraph)                                 │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  第0层：MCP工具层 (MCP Tools)                            │
│  - handle_get_metrics_list                              │
│  - handle_select_metrics                                │
│  - handle_query_metric_data                             │
│  - handle_detect_anomalies                               │
│  - PrometheusClient (占位符)                             │
└─────────────────────────────────────────────────────────┘
```

### 演进路径（6个级别）

```
级别1: 快速启动
  └─> 封装MCP工具 → LangChain工具 → 基础ReAct智能体

级别2: 鲁棒工具
  └─> 重构工具为原子化、AI友好的构建块
  └─> find_relevant_metrics (RAG)
  └─> find_correlated_metrics (CoFlux)

级别3: 专家知识
  └─> RAG知识库
  └─> 历史事件、Runbooks、架构图索引

级别4: 高级推理
  └─> Reflexion循环
  └─> TSC轨迹自洽性
  └─> Flow-of-Action (SOP指导)

级别5: 规模化
  └─> 多智能体架构 (Sherlock)
  └─> 专业智能体分工协作

级别6: 生产就绪
  └─> 结构化输出 (Pydantic)
  └─> 自我完善反馈循环
```

---

## 🔌 MCP工具集成架构

### MCP工具的定义

**MCP (Model Context Protocol)** 是一种标准化AI智能体访问外部数据源的方式。在本项目中：

1. **MCP工具层** (`mcp_tools/tools.py`): 原始的数据处理函数
2. **LangChain工具层** (`agents/part1_basic_react/tools.py`): 封装为LLM可调用的工具
3. **智能体层**: 使用这些工具进行推理

### 集成流程

```
┌─────────────────────────────────────────────────────────────┐
│  MCP工具层 (mcp_tools/tools.py)                              │
│                                                              │
│  def handle_get_metrics_list(settings, payload) -> dict:    │
│      """原始Prometheus查询处理函数"""                          │
│      - 调用PrometheusClient                                  │
│      - 处理缓存                                              │
│      - 返回原始数据字典                                       │
└─────────────────────────────────────────────────────────────┘
                          ↓ 封装
┌─────────────────────────────────────────────────────────────┐
│  LangChain工具层 (agents/part1_basic_react/tools.py)        │
│                                                              │
│  @tool                                                       │
│  def get_prometheus_metrics_list(...) -> List[str]:          │
│      """LLM可见的工具描述"""                                  │
│      - 调用handle_get_metrics_list                           │
│      - 转换数据格式                                          │
│      - 返回LLM友好的格式                                     │
└─────────────────────────────────────────────────────────────┘
                          ↓ 绑定
┌─────────────────────────────────────────────────────────────┐
│  智能体层 (agents/part1_basic_react/agent.py)                │
│                                                              │
│  llm_with_tools = llm.bind_tools([                          │
│      get_prometheus_metrics_list,  # ← LangChain工具        │
│      select_topk_and_event_related_metrics,                 │
│      ...                                                      │
│  ])                                                          │
│                                                              │
│  # LLM可以自动调用这些工具                                    │
└─────────────────────────────────────────────────────────────┘
```

### 具体集成示例

#### 1. MCP工具函数（底层）

```python
# mcp_tools/tools.py
def handle_get_metrics_list(settings: Settings, payload: dict) -> dict:
    """原始MCP工具函数"""
    params = GetMetricsListInput(**(payload or {}))
    cache = MetricCache(...)
    client = PrometheusClient(endpoint=settings.prometheus_endpoint)
    
    # 业务逻辑
    metrics_list = cache.get() or client.fetch_all_metrics()
    
    # 返回原始字典
    return GetMetricsListOutput(
        metrics=[...],
        source="prometheus",
        count=len(metrics_list)
    ).dict()
```

#### 2. LangChain工具封装（中层）

```python
# agents/part1_basic_react/tools.py
from langchain.tools import tool
from mcp_tools.tools import handle_get_metrics_list

@tool
def get_prometheus_metrics_list(
    refresh: bool = False,
    only_active: bool = False,
    ...
) -> List[str]:
    """
    检索所有可用的 Prometheus 指标名称的完整列表。
    当需要探索哪些指标可用时，在早期诊断阶段使用此工具。
    """
    # 调用MCP工具函数
    result = handle_get_metrics_list(_settings, {
        "refresh": refresh,
        "only_active": only_active,
        ...
    })
    
    # 转换为LLM友好的格式
    return [m["name"] for m in result["metrics"]]
```

#### 3. 智能体使用（上层）

```python
# agents/part1_basic_react/agent.py
from .tools import get_prometheus_metrics_list, ...

# 初始化工具
initialize_tools(settings)

# 绑定工具到LLM
tools = [
    get_prometheus_metrics_list,  # ← LangChain工具
    select_topk_and_event_related_metrics,
    ...
]
llm_with_tools = llm.bind_tools(tools)

# LLM自动调用工具
response = llm_with_tools.invoke([
    HumanMessage(content="列出所有可用的指标")
])
# LLM会自动调用get_prometheus_metrics_list工具
```

### MCP工具列表

| MCP工具函数 | LangChain工具 | 用途 |
|------------|--------------|------|
| `handle_get_metrics_list` | `get_prometheus_metrics_list` | 获取指标列表 |
| `handle_select_metrics` | `select_topk_and_event_related_metrics` | 选择相关指标 |
| `handle_query_metric_data` | `get_prometheus_timeseries_data` | 查询时间序列 |
| `handle_detect_anomalies` | `detect_anomalies_in_metrics` | 检测异常 |
| `handle_list_label_values` | `list_label_values` | 列出标签值 |
| `handle_list_active_series` | `list_active_series` | 列出活跃序列 |

---

## 🏗️ 各层实现细节

### 第0层：MCP工具层

**位置**: `mcp_tools/tools.py`

**职责**:
- 直接与Prometheus API交互
- 处理数据缓存
- 数据格式转换（Prometheus格式 → Python字典）

**特点**:
- 不依赖LangChain
- 纯Python函数
- 可独立测试和使用

**示例**:
```python
# 直接调用MCP工具
from mcp_tools.tools import handle_get_metrics_list
from mcp_tools.config import Settings

settings = Settings()
result = handle_get_metrics_list(settings, {"refresh": True})
print(result["metrics"])  # 原始字典格式
```

### 第1层：基础工具层

**位置**: `agents/part1_basic_react/tools.py`

**职责**:
- 使用`@tool`装饰器封装MCP工具
- 提供LLM友好的工具描述
- 数据格式转换（字典 → LLM理解格式）

**关键代码**:
```python
@tool
def get_prometheus_metrics_list(...) -> List[str]:
    """
    检索所有可用的 Prometheus 指标名称的完整列表。
    当需要探索哪些指标可用时，在早期诊断阶段使用此工具。
    """
    # 调用MCP工具
    result = handle_get_metrics_list(_settings, payload)
    # 转换为LLM友好格式
    return [m["name"] for m in result["metrics"]]
```

**LangGraph集成**:
```python
# agents/part1_basic_react/agent.py
tools = [get_prometheus_metrics_list, ...]
llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)  # 自动执行工具调用
```

### 第2层：工具增强层

**位置**: `agents/part2_robust_tools/tools.py`

**职责**:
- 重构工具为原子化、AI友好的构建块
- 实现高级分析功能（RAG搜索、相关性分析）

**新增工具**:
```python
@tool
def find_relevant_metrics(query: str) -> List[str]:
    """基于RAG的指标搜索，避免返回数万个指标"""

@tool
def find_correlated_metrics(base_metric: str, ...) -> List[Dict]:
    """基于CoFlux方法的指标相关性分析"""
```

**依赖关系**:
- 内部调用第1层的工具（如`get_prometheus_timeseries_data`）
- 使用RAG知识库（第3层）

### 第3层：知识增强层

**位置**: `agents/part3_rag/knowledge_base.py`

**职责**:
- 索引历史事件、Runbooks、架构图
- 提供语义搜索能力
- 区分相关性和因果性

**工具**:
```python
@tool
def query_aiops_knowledge_base(query: str, k: int = 5) -> str:
    """查询AIOps知识库，检索历史事件、SOPs等"""
```

**索引函数**:
```python
index_incident_reports("./incidents.json")  # 索引事件报告
index_runbooks("./runbooks/")               # 索引Runbooks
index_architecture_diagrams("./diagrams/")  # 索引架构图
```

### 第4层：高级推理层

**位置**: `agents/part4_advanced_reasoning/reflexion.py`

**职责**:
- 实现Reflexion循环（自我评估）
- TSC轨迹自洽性（多轨迹并行）
- Flow-of-Action（SOP指导）

**Reflexion循环**:
```
Agent → Tools → Observation → Reflect → (改进计划) → Agent
```

**工具集成**:
```python
tools = [
    query_aiops_knowledge_base,      # 第3层
    get_prometheus_metrics_list,      # 第1层
    find_relevant_metrics,            # 第2层
    find_correlated_metrics,          # 第2层
    ...
]
```

### 第5层：多智能体协调层

**位置**: `agents/part5_multi_agent/sherlock.py`

**职责**:
- OrchestratorAgent: 任务路由
- 专业智能体: 各司其职

**智能体工具分配**:
```python
class ObservabilityAgent:
    """只拥有指标和日志工具"""
    tools = [
        get_prometheus_metrics_list,
        get_prometheus_timeseries_data,
        detect_anomalies_in_metrics,
        find_relevant_metrics,
        find_correlated_metrics,
    ]

class KnowledgeAgent:
    """只拥有RAG工具"""
    tools = [query_aiops_knowledge_base]
```

### 第6层：结构化输出层

**位置**: `agents/part6_structured_output/report.py`

**职责**:
- 定义Pydantic RCA报告模型
- 强制结构化输出
- 保存到知识库（反馈循环）

**使用**:
```python
# 包装任意智能体
structured_agent = create_structured_output_agent(
    settings, 
    base_agent  # 可以是Reflexion、TSC或Sherlock
)

# 返回结构化报告
report: RootCauseReport = structured_agent(
    initial_message="...",
    incident_id="INC-001"
)
```

---

## 🔄 数据流向

### 完整数据流示例

```
用户查询: "payment服务延迟飙升"
    ↓
┌─────────────────────────────────────────┐
│ OrchestratorAgent (第5层)               │
│ - 分析问题                               │
│ - 路由到KnowledgeAgent查询SOP           │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ KnowledgeAgent (第3层)                  │
│ - query_aiops_knowledge_base()          │
│ - 返回相关SOP和Runbook                  │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ OrchestratorAgent                       │
│ - 根据SOP，路由到ObservabilityAgent     │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ ObservabilityAgent (第1层+第2层)        │
│ - find_relevant_metrics("payment延迟")  │
│   └─> 调用RAG搜索 (第3层)               │
│ - get_prometheus_timeseries_data(...)   │
│   └─> 调用MCP工具 (第0层)               │
│ - detect_anomalies_in_metrics(...)      │
│   └─> 调用MCP工具 (第0层)               │
│ - find_correlated_metrics(...)          │
│   └─> 调用MCP工具 + 统计分析            │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ OrchestratorAgent                       │
│ - 综合所有发现                           │
│ - 生成最终报告                           │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ Structured Output (第6层)               │
│ - 转换为Pydantic格式                     │
│ - 保存到知识库 (反馈循环)                │
└─────────────────────────────────────────┘
    ↓
RootCauseReport (结构化输出)
```

### MCP工具调用链

```
LLM决定调用工具
    ↓
LangChain工具层 (@tool装饰的函数)
    ↓
MCP工具层 (handle_* 函数)
    ↓
PrometheusClient / 其他数据源
    ↓
返回原始数据
    ↓
MCP工具层处理 (缓存、格式化)
    ↓
LangChain工具层转换 (LLM友好格式)
    ↓
返回给LLM
```

---

## 🚀 扩展指南

### 添加新的MCP工具

1. **在MCP工具层添加函数** (`mcp_tools/tools.py`):
```python
def handle_your_new_tool(settings: Settings, payload: dict) -> dict:
    """你的MCP工具函数"""
    # 实现逻辑
    return {"result": ...}
```

2. **封装为LangChain工具** (`agents/part1_basic_react/tools.py`):
```python
@tool
def your_new_tool(param: str) -> str:
    """
    详细的工具描述（LLM根据这个决定何时使用）
    """
    result = handle_your_new_tool(_settings, {"param": param})
    return result["result"]
```

3. **添加到智能体** (`agents/part1_basic_react/agent.py`):
```python
tools = [
    get_prometheus_metrics_list,
    your_new_tool,  # ← 添加这里
    ...
]
```

### 创建新的专业智能体

1. **定义智能体类** (`agents/part5_multi_agent/sherlock.py`):
```python
class YourSpecialistAgent:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.tools = self._initialize_tools()
    
    def _initialize_tools(self):
        """只包含该智能体需要的工具"""
        return [
            your_specialized_tool,
            ...
        ]
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """处理任务"""
        # 使用self.tools中的工具
        return {"status": "processed", "findings": "..."}
```

2. **添加到Sherlock架构**:
```python
workflow.add_node("your_agent", create_specialist_node(your_agent))
workflow.add_conditional_edges(
    "orchestrator",
    lambda state: route_to_your_agent(state),
    {"your_agent": "your_agent", ...}
)
```

### 集成真实的Prometheus客户端

当前`PrometheusClient`是占位符，需要替换为真实实现：

```python
# mcp_tools/tools.py
from prometheus_client import PrometheusClient  # 替换占位符

class PrometheusClient:
    def __init__(self, endpoint: str):
        self.endpoint = endpoint
    
    def fetch_all_metrics(self):
        """真实实现"""
        import requests
        response = requests.get(f"{self.endpoint}/api/v1/label/__name__/values")
        return [{"name": name} for name in response.json()["data"]]
    
    def query_range(self, query, start, end, step):
        """真实实现"""
        import requests
        params = {
            "query": query,
            "start": start,
            "end": end,
            "step": step,
        }
        response = requests.get(f"{self.endpoint}/api/v1/query_range", params=params)
        return response.json()
```

---

## 📊 总结

### 核心设计原则

1. **分层架构**: 每层职责清晰，易于维护和扩展
2. **MCP标准化**: MCP工具层提供统一的数据接口
3. **工具封装**: LangChain工具层使LLM能够理解和调用
4. **渐进增强**: 从基础到高级，逐步增加能力
5. **结构化输出**: 确保输出可靠、可解析、可自动化

### 关键技术点

- **LangChain @tool**: 将Python函数转换为LLM工具
- **LangGraph**: 构建状态图，实现ReAct循环
- **Pydantic**: 强制结构化输出，保证数据质量
- **RAG**: 知识增强，区分相关性和因果性
- **多智能体**: 专业化分工，提高效率和准确性

### MCP工具的作用

MCP工具是整个系统的**数据基础层**：
- 提供标准化的数据访问接口
- 独立于智能体框架，可单独测试
- 支持多种数据源（Prometheus、K8s、数据库等）
- 便于扩展和维护

通过这种分层设计，我们实现了从"数据收集"到"自主诊断"的完整AIOps RCA智能体框架！

