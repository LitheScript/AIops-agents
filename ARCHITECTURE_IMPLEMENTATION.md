# AIOps RCA Agents 完整架构与实现文档

## 📋 目录

1. [项目概述](#项目概述)
2. [架构设计](#架构设计)
3. [模块详细说明](#模块详细说明)
4. [数据模型](#数据模型)
5. [API接口文档](#api接口文档)
6. [数据流图](#数据流图)
7. [扩展指南](#扩展指南)

---

## 项目概述

### 项目简介

AIOps RCA Agents 是一个基于大语言模型的 Prometheus 指标智能诊断系统，用于自动化的根因分析（Root Cause Analysis）。系统采用分层架构设计，清晰分离数据访问层（MCP工具层）和智能决策层（Agents层）。

### 核心特性

- ✅ **智能指标选择**：使用LLM从大量指标中选择最相关的指标
- ✅ **异常检测**：使用传统时序异常检测算法（MAD、Z-Score等）
- ✅ **时间解析**：支持自然语言时间描述解析
- ✅ **架构清晰**：MCP工具层和Agents层职责分离
- ✅ **易于扩展**：模块化设计，易于添加新功能

### 技术栈

- **语言**: Python 3.8+
- **框架**: LangChain, LangGraph
- **数据模型**: Pydantic
- **LLM**: OpenAI API, SiliconFlow API, ModelScope API
- **数据源**: Prometheus

---

## 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                    应用层 (Application Layer)                  │
│  - demo_usage.py                                             │
│  - test_agent_scenarios.py                                   │
│  - rca_diagnosis_service.py                                 │
└─────────────────────────────────────────────────────────────┘
                          ↓ 调用
┌─────────────────────────────────────────────────────────────┐
│                    Agents层 (Intelligence Layer)               │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  MetricSelectionAgent                               │    │
│  │  - select_relevant_metrics()                        │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  AnomalyDetectionAgent                              │    │
│  │  - detect_anomalies()                               │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Part1-6 Agents (保留的旧架构)                      │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                          ↓ 调用
┌─────────────────────────────────────────────────────────────┐
│                    MCP工具层 (Data Access Layer)              │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Prometheus Tools                                    │    │
│  │  - get_metrics_list()                                │    │
│  │  - query_metric_data()                               │    │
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
│                    数据源层 (Data Source Layer)               │
│  - Prometheus API                                           │
│  - llm_metrics MCP Server (可选)                             │
└─────────────────────────────────────────────────────────────┘
```

### 目录结构

```
AIOps_agents/
├── mcp_tools/                    # MCP工具层（纯数据访问）
│   ├── __init__.py
│   ├── config.py                 # 配置管理
│   ├── schemas.py                # Pydantic数据模型
│   ├── tools.py                  # 旧API（向后兼容）
│   ├── time_parser.py            # 时间解析工具
│   ├── rate_limiter.py           # 速率限制器
│   └── prometheus/               # Prometheus相关工具
│       ├── __init__.py
│       ├── metrics.py            # 指标列表查询
│       └── query.py              # 时间序列查询
│
├── agents/                       # Agents层（智能决策）
│   ├── __init__.py
│   ├── metric_selection/         # 指标选择Agent
│   │   ├── __init__.py
│   │   └── agent.py             # MetricSelectionAgent
│   ├── anomaly_detection/        # 异常检测Agent
│   │   ├── __init__.py
│   │   ├── agent.py             # AnomalyDetectionAgent
│   │   └── detectors.py         # 异常检测算法
│   ├── part1_basic_react/       # 基础ReAct（保留）
│   ├── part2_robust_tools/      # 健壮工具（保留）
│   ├── part3_rag/               # RAG知识库（保留）
│   ├── part4_advanced_reasoning/ # 高级推理（保留）
│   ├── part5_multi_agent/       # 多智能体（保留）
│   └── part6_structured_output/ # 结构化输出（保留）
│
├── examples/                     # 使用示例
├── demo_usage.py                 # 演示脚本
├── test_agent_scenarios.py       # 场景测试
├── rca_diagnosis_service.py      # RCA诊断服务
└── requirements.txt              # 依赖列表
```

---

## 模块详细说明

### 1. MCP工具层 (`mcp_tools/`)

#### 1.1 配置模块 (`mcp_tools/config.py`)

**功能**: 管理应用配置，支持环境变量和`.env`文件

**接口**:

```python
class Settings(BaseSettings):
    # Prometheus配置
    prometheus_endpoint: str = "http://localhost:9090"
    
    # LLM配置
    siliconflow_api_key: Optional[str] = None
    siliconflow_base_url: str = "https://api.siliconflow.cn/v1"
    siliconflow_model: str = "deepseek-ai/DeepSeek-V2.5"
    openai_api_key: Optional[str] = None
    modelscope_api_key: Optional[str] = None
    
    # 缓存配置
    cache_ttl_hours: int = 24
    
    # 向量存储配置
    vector_store_path: str = "./vector_store"
    embedding_model: str = "text-embedding-3-small"
    
    # RAG配置
    knowledge_base_path: str = "./knowledge_base"
    
    # Agent配置
    max_iterations: int = 20
    temperature: float = 0.7
    max_tokens: int = 4096
```

**使用示例**:

```python
from mcp_tools.config import Settings

# 从环境变量加载
settings = Settings()

# 或手动指定
settings = Settings(
    prometheus_endpoint="http://192.168.199.5:31091",
    siliconflow_api_key="your-api-key",
)
```

#### 1.2 Prometheus指标查询 (`mcp_tools/prometheus/metrics.py`)

**功能**: 获取Prometheus指标列表

**接口**:

```python
def get_metrics_list(
    settings: Settings,
    refresh: bool = False,
    only_active: bool = False,
    active_window: str = "10m",
    at_time: Optional[float] = None,
    time_description: Optional[str] = None,
) -> dict:
    """
    获取Prometheus指标列表
    
    Args:
        settings: 配置对象
        refresh: 是否刷新缓存
        only_active: 是否只返回活跃指标
        active_window: 活跃窗口（如"10m"）
        at_time: 评估时刻（Unix时间戳）
        time_description: 自然语言时间描述
        
    Returns:
        {
            "metrics": [{"name": "...", "help": "...", ...}, ...],
            "source": "cache" | "prometheus",
            "count": 177
        }
    """
```

**使用示例**:

```python
from mcp_tools.prometheus import get_metrics_list
from mcp_tools.config import Settings

settings = Settings()
result = get_metrics_list(settings, refresh=False)
print(f"共 {result['count']} 个指标")
```

#### 1.3 Prometheus时间序列查询 (`mcp_tools/prometheus/query.py`)

**功能**: 查询Prometheus时间序列数据

**接口**:

```python
def query_metric_data(
    settings: Settings,
    query: str,
    start: Optional[float] = None,
    end: Optional[float] = None,
    time_description: Optional[str] = None,
    step: str = "15s",
) -> dict:
    """
    查询Prometheus时间序列数据
    
    Args:
        settings: 配置对象
        query: PromQL查询语句
        start: 开始时间戳（秒）
        end: 结束时间戳（秒）
        time_description: 自然语言时间描述（如"10月22日早上6点到8点"）
        step: 查询步长（如"15s", "1m"）
        
    Returns:
        {
            "status": "success",
            "resultType": "matrix",
            "result": [
                {
                    "metric": {"__name__": "...", ...},
                    "values": [
                        {"timestamp": 1729548000.0, "value": "123.45"},
                        ...
                    ]
                },
                ...
            ],
            "query": "...",
            "start_time": 1729548000.0,
            "end_time": 1729555200.0,
            "step": "15s"
        }
    """
```

**使用示例**:

```python
from mcp_tools.prometheus.query import query_metric_data
from mcp_tools.config import Settings
import time

settings = Settings()
end_time = time.time()
start_time = end_time - 3600  # 最近1小时

result = query_metric_data(
    settings=settings,
    query='{__name__="prometheus_http_requests_total"}',
    start=start_time,
    end=end_time,
    step="30s",
)

for series in result['result']:
    print(f"指标: {series['metric']}")
    print(f"数据点: {len(series['values'])}")
```

#### 1.4 时间解析工具 (`mcp_tools/time_parser.py`)

**功能**: 解析自然语言时间描述为Unix时间戳

**接口**:

```python
def parse_time_description(
    time_desc: str,
    tz_name: str = "Asia/Shanghai",
    llm_client=None,
) -> Tuple[float, float]:
    """
    解析自然语言时间描述
    
    Args:
        time_desc: 时间描述（如"10月22日早上6点到8点"）
        tz_name: 时区名称
        llm_client: LLM客户端（可选，用于更准确的解析）
        
    Returns:
        (start_timestamp, end_timestamp)
    """

def extract_time_from_description(
    description: str,
    tz_name: str = "Asia/Shanghai",
    llm_client=None,
) -> Optional[Tuple[float, float]]:
    """
    从问题描述中提取时间信息
    
    Args:
        description: 问题描述（可能包含时间信息）
        tz_name: 时区名称
        llm_client: LLM客户端（可选）
        
    Returns:
        (start_timestamp, end_timestamp) 或 None
    """
```

**使用示例**:

```python
from mcp_tools.time_parser import parse_time_description, extract_time_from_description
from datetime import datetime

# 解析时间描述
start, end = parse_time_description("10月22日早上6点到8点", tz_name="Asia/Shanghai")
print(f"开始: {datetime.fromtimestamp(start)}")
print(f"结束: {datetime.fromtimestamp(end)}")

# 从描述中提取时间
incident = "API服务在10月22日早上6点到8点期间响应时间飙升"
extracted = extract_time_from_description(incident)
if extracted:
    start, end = extracted
    print(f"提取的时间范围: {datetime.fromtimestamp(start)} 到 {datetime.fromtimestamp(end)}")
```

#### 1.5 数据模型 (`mcp_tools/schemas.py`)

**功能**: 定义所有数据模型（Pydantic）

**主要模型**:

- `MetricItem`: 指标项
- `GetMetricsListInput/Output`: 指标列表查询输入/输出
- `SelectedMetricItem`: 选中的指标项
- `SelectMetricsInput/Output`: 指标选择输入/输出
- `TimeSeriesPoint`: 时间序列数据点
- `TimeSeries`: 时间序列
- `QueryMetricDataInput/Output`: 时间序列查询输入/输出
- `AnomalyPoint`: 异常点
- `MetricAnomaly`: 指标异常
- `DetectAnomaliesInput/Output`: 异常检测输入/输出

---

### 2. Agents层 (`agents/`)

#### 2.1 指标选择Agent (`agents/metric_selection/`)

**功能**: 使用LLM从大量指标中选择最相关的指标

**接口**:

```python
class MetricSelectionAgent:
    """
    指标选择Agent
    
    职责：使用LLM进行智能指标选择
    """
    
    def __init__(self, settings: Settings):
        """
        初始化Agent
        
        Args:
            settings: 配置对象
        """
    
    def select_relevant_metrics(
        self,
        question: str,
        top_k: int = 5,
        candidates: int = 200,
        label_overrides: Optional[dict] = None,
    ) -> dict:
        """
        选择相关指标
        
        Args:
            question: 用户问题/故障描述
            top_k: 返回的指标数量
            candidates: 候选指标数量
            label_overrides: 标签覆盖（用于过滤特定服务/实例）
            
        Returns:
            {
                "selected_metrics": [
                    {
                        "metric_name": "...",
                        "reason": "...",
                        "query_example": "...",
                        "priority": 1
                    },
                    ...
                ],
                "diagnosis_summary": "...",
                "llm_model": "...",
                "total_metrics_count": 177
            }
        """
```

**使用示例**:

```python
from agents.metric_selection import MetricSelectionAgent
from mcp_tools.config import Settings

settings = Settings()
agent = MetricSelectionAgent(settings)

result = agent.select_relevant_metrics(
    question="API服务响应时间飙升",
    top_k=5,
    candidates=200,
)

for metric in result['selected_metrics']:
    print(f"{metric['metric_name']}: {metric['reason']}")
```

**内部实现**:

1. 调用 `llm_metrics` 的 `DiagnosisService` 进行三阶段选择
2. 三阶段选择流程：
   - Stage 1: 从所有指标中筛选候选指标
   - Stage 2: 使用LLM对候选指标进行排序
   - Stage 3: 选择Top-K指标并生成理由

#### 2.2 异常检测Agent (`agents/anomaly_detection/`)

**功能**: 检测指标中的异常点，使用传统时序异常检测算法

**接口**:

```python
class AnomalyDetectionAgent:
    """
    异常检测Agent
    
    职责：检测指标异常
    """
    
    def __init__(self, settings: Settings):
        """
        初始化Agent
        
        Args:
            settings: 配置对象
        """
    
    def detect_anomalies(
        self,
        question: str,
        top_k: int = 10,
        candidates: int = 200,
        time_description: Optional[str] = None,
        start: Optional[float] = None,
        end: Optional[float] = None,
        step: str = "60s",
        detector_method: str = "mad",
        detector_params: Optional[dict] = None,
    ) -> dict:
        """
        检测异常
        
        Args:
            question: 用户问题/故障描述（可能包含时间信息）
            top_k: 检测的指标数量
            candidates: 候选指标数量
            time_description: 自然语言时间描述
            start: 开始时间戳（秒）
            end: 结束时间戳（秒）
            step: 查询步长
            detector_method: 检测算法（"mad", "zscore", "isolation_forest", "dbscan", "lstm"）
            detector_params: 算法特定参数
            
        Returns:
            {
                "items": [
                    {
                        "metric_name": "...",
                        "query": "...",
                        "anomalies": [
                            {
                                "timestamp": 1729548000.0,
                                "value": "123.45",
                                "score": 3.5
                            },
                            ...
                        ],
                        "summary": "..."
                    },
                    ...
                ]
            }
        """
```

**使用示例**:

```python
from agents.anomaly_detection import AnomalyDetectionAgent
from mcp_tools.config import Settings

settings = Settings()
agent = AnomalyDetectionAgent(settings)

result = agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=3,
    detector_method="mad",
    detector_params={"threshold": 3.5},
)

for item in result['items']:
    print(f"{item['metric_name']}: {len(item['anomalies'])} 个异常点")
```

**异常检测算法** (`agents/anomaly_detection/detectors.py`):

1. **MAD (Median Absolute Deviation)**
   - 函数: `detect_anomalies_mad()`
   - 参数: `window=30`, `threshold=3.5`
   - 特点: 对异常值鲁棒，默认算法

2. **Z-Score**
   - 函数: `detect_anomalies_zscore()`
   - 参数: `window=30`, `threshold=3.0`
   - 特点: 基于统计标准差

3. **Isolation Forest**
   - 函数: `detect_anomalies_isolation_forest()`
   - 参数: `contamination=0.1`, `n_estimators=100`
   - 特点: 适合高维数据，需要scikit-learn

4. **DBSCAN**
   - 函数: `detect_anomalies_dbscan()`
   - 参数: `eps=0.5`, `min_samples=5`
   - 特点: 基于密度的聚类，需要scikit-learn

5. **LSTM Autoencoder**
   - 函数: `detect_anomalies_lstm()`
   - 参数: `hidden_size=64`, `threshold=0.1`
   - 特点: 深度学习算法，需要torch

**统一接口**:

```python
def detect_anomalies(
    values: List[float],
    timestamps: List[float],
    method: str = "mad",
    **kwargs
) -> List[Tuple[float, float, float]]:
    """
    统一的异常检测接口
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        method: 检测方法（"mad", "zscore", "isolation_forest", "dbscan", "lstm"）
        **kwargs: 算法特定参数
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
```

---

### 3. 应用层

#### 3.1 RCA诊断服务 (`rca_diagnosis_service.py`)

**功能**: 完整的RCA诊断流程，生成详细的根因分析报告

**接口**:

```python
class RCADiagnosisService:
    """
    完整的RCA诊断服务
    
    执行完整的根因分析流程：
    1. 指标选择：使用LLM选择相关指标
    2. 数据收集：查询指标的时间序列数据
    3. 异常检测：检测指标中的异常点
    4. 相关性分析：分析指标之间的相关性
    5. 根因分析：使用LLM进行根因推理
    6. 生成报告：生成详细的RCA报告
    """
    
    def __init__(self, settings: Settings):
        """
        初始化服务
        
        Args:
            settings: 配置对象
        """
    
    def diagnose(
        self,
        incident_description: str,
        incident_id: str = None
    ) -> RootCauseReport:
        """
        执行完整的RCA诊断流程
        
        Args:
            incident_description: 事件描述
            incident_id: 事件ID（可选）
            
        Returns:
            详细的根因分析报告
        """
```

**使用示例**:

```python
from rca_diagnosis_service import RCADiagnosisService, generate_rca_report
from mcp_tools.config import Settings

settings = Settings()
service = RCADiagnosisService(settings)

incident = "API服务响应时间从平均100ms突然飙升到2秒"
report = service.diagnose(incident, incident_id="INC-2024-001")

print(f"根因: {report.primary_root_cause}")
print(f"置信度: {report.confidence_score}")
```

---

## 数据模型

### 核心数据模型

#### MetricItem
```python
class MetricItem(BaseModel):
    name: str                    # 指标名称
    help: Optional[str] = None   # 指标说明
    type: Optional[str] = None  # 指标类型（counter, gauge, histogram, summary）
    unit: Optional[str] = None  # 单位
```

#### SelectedMetricItem
```python
class SelectedMetricItem(BaseModel):
    metric_name: str             # 指标名称
    reason: str                 # 选择理由
    query_example: Optional[str] = None  # PromQL查询示例
    priority: Optional[int] = None       # 优先级
```

#### TimeSeriesPoint
```python
class TimeSeriesPoint(BaseModel):
    timestamp: float             # Unix时间戳（秒）
    value: str                  # 指标值（字符串格式）
```

#### TimeSeries
```python
class TimeSeries(BaseModel):
    metric: Dict[str, str]      # 指标标签
    values: List[TimeSeriesPoint]  # 数据点列表
```

#### AnomalyPoint
```python
class AnomalyPoint(BaseModel):
    timestamp: float             # 异常时间戳
    value: str                  # 异常值
    score: float                # 异常分数
```

#### MetricAnomaly
```python
class MetricAnomaly(BaseModel):
    metric_name: str            # 指标名称
    query: str                  # 查询语句
    anomalies: List[AnomalyPoint]  # 异常点列表
    summary: str                # 摘要
```

---

## API接口文档

### MCP工具层API

#### get_metrics_list
- **模块**: `mcp_tools.prometheus.metrics`
- **功能**: 获取Prometheus指标列表
- **参数**: `settings`, `refresh=False`, `only_active=False`, `active_window="10m"`, `at_time=None`, `time_description=None`
- **返回**: `GetMetricsListOutput`

#### query_metric_data
- **模块**: `mcp_tools.prometheus.query`
- **功能**: 查询Prometheus时间序列数据
- **参数**: `settings`, `query`, `start=None`, `end=None`, `time_description=None`, `step="15s"`
- **返回**: `QueryMetricDataOutput`

#### parse_time_description
- **模块**: `mcp_tools.time_parser`
- **功能**: 解析自然语言时间描述
- **参数**: `time_desc`, `tz_name="Asia/Shanghai"`, `llm_client=None`
- **返回**: `Tuple[float, float]` (start_timestamp, end_timestamp)

#### extract_time_from_description
- **模块**: `mcp_tools.time_parser`
- **功能**: 从问题描述中提取时间信息
- **参数**: `description`, `tz_name="Asia/Shanghai"`, `llm_client=None`
- **返回**: `Optional[Tuple[float, float]]`

### Agents层API

#### MetricSelectionAgent.select_relevant_metrics
- **模块**: `agents.metric_selection`
- **功能**: 选择相关指标
- **参数**: `question`, `top_k=5`, `candidates=200`, `label_overrides=None`
- **返回**: `SelectMetricsOutput`

#### AnomalyDetectionAgent.detect_anomalies
- **模块**: `agents.anomaly_detection`
- **功能**: 检测异常
- **参数**: `question`, `top_k=10`, `candidates=200`, `time_description=None`, `start=None`, `end=None`, `step="60s"`, `detector_method="mad"`, `detector_params=None`
- **返回**: `DetectAnomaliesOutput`

---

## 数据流图

### 指标选择流程

```
用户问题
    ↓
MetricSelectionAgent.select_relevant_metrics()
    ↓ 1. 调用MCP工具获取指标列表
mcp_tools.prometheus.metrics.get_metrics_list()
    ↓ 2. 调用llm_metrics（可选）
llm_metrics MCP Server
    ↓ 3. 调用Prometheus API
Prometheus API
    ↓ 返回指标列表
MetricSelectionAgent
    ↓ 4. 使用LLM进行三阶段选择
llm_metrics.DiagnosisService.diagnose_three_stage_selection()
    ↓ 返回选中指标
用户
```

### 异常检测流程

```
用户问题 + 时间范围
    ↓
AnomalyDetectionAgent.detect_anomalies()
    ↓ 1. 调用指标选择Agent
MetricSelectionAgent.select_relevant_metrics()
    ↓ 返回选中指标
AnomalyDetectionAgent
    ↓ 2. 对每个指标调用MCP工具查询数据
mcp_tools.prometheus.query.query_metric_data()
    ↓ 返回时间序列数据
AnomalyDetectionAgent
    ↓ 3. 应用异常检测算法
detectors.detect_anomalies() (MAD/Z-Score/...)
    ↓ 返回异常点
AnomalyDetectionAgent
    ↓ 4. 组装结果
返回异常检测结果
```

---

## 扩展指南

### 添加新的异常检测算法

1. 在 `agents/anomaly_detection/detectors.py` 中添加新函数：

```python
def detect_anomalies_new_algorithm(
    values: List[float],
    timestamps: List[float],
    param1: float = 1.0,
    param2: int = 10,
) -> List[Tuple[float, float, float]]:
    """
    新的异常检测算法
    
    Args:
        values: 时间序列值列表
        timestamps: 时间戳列表
        param1: 参数1
        param2: 参数2
        
    Returns:
        [(timestamp, value, score), ...] 异常点列表
    """
    # 实现算法逻辑
    anomalies = []
    # ...
    return anomalies
```

2. 在 `DETECTORS` 字典中注册：

```python
DETECTORS = {
    "mad": detect_anomalies_mad,
    "zscore": detect_anomalies_zscore,
    # ... 其他算法
    "new_algorithm": detect_anomalies_new_algorithm,  # 新增
}
```

3. 使用新算法：

```python
agent = AnomalyDetectionAgent(settings)
result = agent.detect_anomalies(
    question="...",
    detector_method="new_algorithm",
    detector_params={"param1": 1.5, "param2": 20},
)
```

### 添加新的MCP工具

1. 在 `mcp_tools/` 下创建新模块
2. 实现纯数据访问函数（不包含智能决策）
3. 在 `__init__.py` 中导出

### 添加新的Agent

1. 在 `agents/` 下创建新目录
2. 创建 `agent.py` 实现Agent类
3. 在 `__init__.py` 中导出
4. Agent应该：
   - 使用MCP工具进行数据访问
   - 包含智能决策逻辑
   - 提供清晰的接口

---

## 总结

本文档详细说明了AIOps RCA Agents项目的架构和实现细节。系统采用分层架构设计，清晰分离数据访问层和智能决策层，便于维护和扩展。

### 关键设计原则

1. **职责分离**: MCP工具层只负责数据访问，Agents层负责智能决策
2. **接口清晰**: 每个模块都有明确的接口和职责
3. **易于扩展**: 模块化设计，易于添加新功能
4. **向后兼容**: 保留旧API，但推荐使用新API

### 下一步

- 参考 `demo_usage.py` 查看使用示例
- 参考 `USAGE_EXAMPLES.md` 查看更多示例
- 参考 `ARCHITECTURE_DESIGN.md` 了解架构设计
- 参考 `ANOMALY_DETECTION.md` 了解异常检测算法

