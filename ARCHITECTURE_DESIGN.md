# AIOps RCA Agents 架构设计

## 🎯 设计原则

1. **MCP工具层**：只提供基础的数据访问能力，不包含任何智能决策逻辑
2. **Agents层**：包含所有智能决策能力，使用MCP工具进行数据访问
3. **清晰分层**：每层职责单一，便于维护和扩展

## 📐 架构分层

```
┌─────────────────────────────────────────────────────────────┐
│                    Agents层 (智能决策)                         │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  MetricSelectionAgent (指标选择)                    │    │
│  │  - select_relevant_metrics()                        │    │
│  │  - 使用LLM进行三阶段选择                             │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  AnomalyDetectionAgent (异常检测)                    │    │
│  │  - detect_anomalies()                               │    │
│  │  - 使用MAD算法进行异常检测                            │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  RCADiagnosisAgent (根因分析)                        │    │
│  │  - diagnose_root_cause()                            │    │
│  │  - 生成结构化RCA报告                                 │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                          ↓ 调用
┌─────────────────────────────────────────────────────────────┐
│                    MCP工具层 (数据访问)                       │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Prometheus Tools                                    │    │
│  │  - get_metrics_list()                                │    │
│  │  - query_metric_data()                               │    │
│  │  - get_active_series()                                │    │
│  │  - list_label_values()                               │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Time Tools                                          │    │
│  │  - parse_time_description()                          │    │
│  │  - extract_time_from_description()                   │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                          ↓ 调用
┌─────────────────────────────────────────────────────────────┐
│                    数据源层                                    │
│  - Prometheus API                                           │
│  - llm_metrics MCP Server (可选)                             │
└─────────────────────────────────────────────────────────────┘
```

## 📁 目录结构

```
AIOps_agents/
├── mcp_tools/                    # MCP工具层（纯数据访问）
│   ├── __init__.py
│   ├── config.py                 # 配置管理
│   ├── schemas.py                # 数据模型
│   ├── prometheus/               # Prometheus相关工具
│   │   ├── __init__.py
│   │   ├── client.py             # PrometheusClient封装
│   │   ├── metrics.py             # 指标列表查询
│   │   ├── query.py               # 时间序列查询
│   │   └── labels.py              # 标签相关查询
│   ├── time/                      # 时间解析工具
│   │   ├── __init__.py
│   │   └── parser.py              # 时间解析
│   └── rate_limiter.py           # 速率限制
│
├── agents/                       # Agents层（智能决策）
│   ├── __init__.py
│   ├── core/                     # 核心Agent基类
│   │   ├── __init__.py
│   │   ├── base_agent.py          # Agent基类
│   │   └── tools.py               # Agent工具封装
│   ├── metric_selection/         # 指标选择Agent
│   │   ├── __init__.py
│   │   ├── agent.py               # MetricSelectionAgent
│   │   └── strategies.py         # 选择策略（三阶段等）
│   ├── anomaly_detection/        # 异常检测Agent
│   │   ├── __init__.py
│   │   ├── agent.py               # AnomalyDetectionAgent
│   │   └── detectors.py          # 检测算法（MAD等）
│   ├── rca_diagnosis/            # RCA诊断Agent
│   │   ├── __init__.py
│   │   ├── agent.py               # RCADiagnosisAgent
│   │   └── report.py              # 报告生成
│   ├── part1_basic_react/        # 基础ReAct（保留）
│   ├── part2_robust_tools/       # 健壮工具（保留）
│   ├── part3_rag/                # RAG知识库（保留）
│   ├── part4_advanced_reasoning/ # 高级推理（保留）
│   ├── part5_multi_agent/        # 多智能体（保留）
│   └── part6_structured_output/ # 结构化输出（保留）
│
└── examples/                     # 使用示例
```

## 🔄 数据流向

### 指标选择流程

```
用户问题
    ↓
MetricSelectionAgent.select_relevant_metrics()
    ↓ 调用MCP工具
mcp_tools.prometheus.metrics.get_metrics_list()
    ↓ 调用llm_metrics（可选）
llm_metrics MCP Server
    ↓
Prometheus API
    ↓ 返回
MetricSelectionAgent（使用LLM进行选择）
    ↓
返回选中的指标列表
```

### 异常检测流程

```
用户问题 + 时间范围
    ↓
AnomalyDetectionAgent.detect_anomalies()
    ↓ 1. 调用指标选择Agent
MetricSelectionAgent.select_relevant_metrics()
    ↓ 2. 调用MCP工具查询数据
mcp_tools.prometheus.query.query_metric_data()
    ↓ 3. 应用异常检测算法
AnomalyDetectionAgent（MAD算法）
    ↓
返回异常检测结果
```

## 📝 代码示例

### MCP工具层（纯数据访问）

```python
# mcp_tools/prometheus/metrics.py
def get_metrics_list(
    settings: Settings,
    refresh: bool = False,
    only_active: bool = False,
    active_window: str = "10m",
    time_description: str | None = None,
) -> dict:
    """
    获取Prometheus指标列表
    
    职责：纯数据访问，不包含任何智能决策
    """
    # 调用llm_metrics MCP工具或直接调用Prometheus
    pass

# mcp_tools/prometheus/query.py
def query_metric_data(
    settings: Settings,
    query: str,
    start: float | None = None,
    end: float | None = None,
    time_description: str | None = None,
    step: str = "15s",
) -> dict:
    """
    查询Prometheus时间序列数据
    
    职责：纯数据查询，不包含任何智能决策
    """
    pass
```

### Agents层（智能决策）

```python
# agents/metric_selection/agent.py
class MetricSelectionAgent:
    """
    指标选择Agent
    
    职责：使用LLM进行智能指标选择
    """
    def __init__(self, settings: Settings):
        self.settings = settings
        self.llm_client = create_llm_client(...)
    
    def select_relevant_metrics(
        self,
        question: str,
        top_k: int = 5,
        candidates: int = 200,
    ) -> List[SelectedMetric]:
        """
        选择相关指标
        
        1. 调用MCP工具获取指标列表
        2. 使用LLM进行三阶段选择
        3. 返回选中的指标
        """
        # 调用MCP工具
        metrics_list = mcp_tools.prometheus.metrics.get_metrics_list(
            self.settings, refresh=False
        )
        
        # 使用LLM进行选择（调用llm_metrics的DiagnosisService）
        result = self._llm_select_metrics(question, metrics_list, top_k)
        
        return result

# agents/anomaly_detection/agent.py
class AnomalyDetectionAgent:
    """
    异常检测Agent
    
    职责：检测指标异常
    """
    def __init__(self, settings: Settings):
        self.settings = settings
        self.metric_selection_agent = MetricSelectionAgent(settings)
    
    def detect_anomalies(
        self,
        question: str,
        time_description: str | None = None,
        start: float | None = None,
        end: float | None = None,
        top_k: int = 10,
    ) -> List[MetricAnomaly]:
        """
        检测异常
        
        1. 调用指标选择Agent选择指标
        2. 调用MCP工具查询数据
        3. 应用异常检测算法
        """
        # 1. 选择指标
        selected_metrics = self.metric_selection_agent.select_relevant_metrics(
            question, top_k=top_k
        )
        
        # 2. 查询数据
        anomalies = []
        for metric in selected_metrics:
            data = mcp_tools.prometheus.query.query_metric_data(
                self.settings,
                query=metric.query_example or metric.metric_name,
                time_description=time_description,
                start=start,
                end=end,
            )
            
            # 3. 检测异常
            anomaly_points = self._detect_anomalies_in_data(data)
            anomalies.append(MetricAnomaly(
                metric_name=metric.metric_name,
                anomalies=anomaly_points,
            ))
        
        return anomalies
```

## ✅ 迁移计划

### 阶段1：重构MCP工具层
1. 创建 `mcp_tools/prometheus/` 目录结构
2. 将纯数据访问功能移到MCP工具层
3. 移除MCP工具层中的智能决策逻辑

### 阶段2：创建Agents层
1. 创建 `agents/metric_selection/` Agent
2. 创建 `agents/anomaly_detection/` Agent
3. 将智能决策逻辑移到Agents层

### 阶段3：更新调用链
1. 更新所有agents使用新的MCP工具
2. 更新示例代码
3. 更新文档

## 🎯 优势

1. **职责清晰**：MCP工具只负责数据访问，Agents负责智能决策
2. **易于测试**：可以独立测试MCP工具和Agents
3. **易于扩展**：新增Agent或MCP工具都很简单
4. **符合MCP协议**：MCP工具层符合MCP协议设计原则
5. **复用性好**：MCP工具可以被多个Agent复用

