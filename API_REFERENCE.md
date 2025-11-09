# API参考文档

## 📋 目录

1. [MCP工具层API](#mcp工具层api)
2. [Agents层API](#agents层api)
3. [数据模型API](#数据模型api)
4. [工具函数API](#工具函数api)

---

## MCP工具层API

### Prometheus工具

#### `get_metrics_list`

获取Prometheus指标列表。

**模块**: `mcp_tools.prometheus.metrics`

**函数签名**:
```python
def get_metrics_list(
    settings: Settings,
    refresh: bool = False,
    only_active: bool = False,
    active_window: str = "10m",
    at_time: Optional[float] = None,
    time_description: Optional[str] = None,
) -> dict
```

**参数说明**:
- `settings` (Settings): 配置对象，必需
- `refresh` (bool): 是否刷新缓存，默认False
- `only_active` (bool): 是否只返回活跃指标，默认False
- `active_window` (str): 活跃窗口（如"10m", "1h"），默认"10m"
- `at_time` (Optional[float]): 评估时刻（Unix时间戳），默认None
- `time_description` (Optional[str]): 自然语言时间描述，默认None

**返回值**:
```python
{
    "metrics": [
        {
            "name": "prometheus_http_requests_total",
            "help": "Total number of HTTP requests",
            "type": "counter",
            "unit": None
        },
        ...
    ],
    "source": "cache" | "prometheus",
    "count": 177
}
```

**使用示例**:
```python
from mcp_tools.prometheus import get_metrics_list
from mcp_tools.config import Settings

settings = Settings()
result = get_metrics_list(settings, refresh=False)
print(f"共 {result['count']} 个指标")
```

---

#### `query_metric_data`

查询Prometheus时间序列数据。

**模块**: `mcp_tools.prometheus.query`

**函数签名**:
```python
def query_metric_data(
    settings: Settings,
    query: str,
    start: Optional[float] = None,
    end: Optional[float] = None,
    time_description: Optional[str] = None,
    step: str = "15s",
) -> dict
```

**参数说明**:
- `settings` (Settings): 配置对象，必需
- `query` (str): PromQL查询语句，必需
- `start` (Optional[float]): 开始时间戳（秒），可选
- `end` (Optional[float]): 结束时间戳（秒），可选
- `time_description` (Optional[str]): 自然语言时间描述，可选
- `step` (str): 查询步长（如"15s", "1m"），默认"15s"

**返回值**:
```python
{
    "status": "success",
    "resultType": "matrix",
    "result": [
        {
            "metric": {
                "__name__": "prometheus_http_requests_total",
                "job": "prometheus",
                ...
            },
            "values": [
                {"timestamp": 1729548000.0, "value": "123.45"},
                {"timestamp": 1729548015.0, "value": "124.56"},
                ...
            ]
        },
        ...
    ],
    "query": "{__name__=\"prometheus_http_requests_total\"}",
    "start_time": 1729548000.0,
    "end_time": 1729555200.0,
    "step": "15s"
}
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

---

### 时间解析工具

#### `parse_time_description`

解析自然语言时间描述为Unix时间戳。

**模块**: `mcp_tools.time_parser`

**函数签名**:
```python
def parse_time_description(
    time_desc: str,
    tz_name: str = "Asia/Shanghai",
    llm_client=None,
) -> Tuple[float, float]
```

**参数说明**:
- `time_desc` (str): 时间描述（如"10月22日早上6点到8点"），必需
- `tz_name` (str): 时区名称，默认"Asia/Shanghai"
- `llm_client`: LLM客户端（可选，用于更准确的解析），默认None

**返回值**:
```python
(start_timestamp: float, end_timestamp: float)
```

**使用示例**:
```python
from mcp_tools.time_parser import parse_time_description
from datetime import datetime

start, end = parse_time_description("10月22日早上6点到8点", tz_name="Asia/Shanghai")
print(f"开始: {datetime.fromtimestamp(start)}")
print(f"结束: {datetime.fromtimestamp(end)}")
```

---

#### `extract_time_from_description`

从问题描述中提取时间信息。

**模块**: `mcp_tools.time_parser`

**函数签名**:
```python
def extract_time_from_description(
    description: str,
    tz_name: str = "Asia/Shanghai",
    llm_client=None,
) -> Optional[Tuple[float, float]]
```

**参数说明**:
- `description` (str): 问题描述（可能包含时间信息），必需
- `tz_name` (str): 时区名称，默认"Asia/Shanghai"
- `llm_client`: LLM客户端（可选），默认None

**返回值**:
```python
Optional[Tuple[float, float]]  # (start_timestamp, end_timestamp) 或 None
```

**使用示例**:
```python
from mcp_tools.time_parser import extract_time_from_description
from datetime import datetime

incident = "API服务在10月22日早上6点到8点期间响应时间飙升"
extracted = extract_time_from_description(incident)
if extracted:
    start, end = extracted
    print(f"提取的时间范围: {datetime.fromtimestamp(start)} 到 {datetime.fromtimestamp(end)}")
```

---

## Agents层API

### MetricSelectionAgent

指标选择Agent，使用LLM进行智能指标选择。

**模块**: `agents.metric_selection`

**类定义**:
```python
class MetricSelectionAgent:
    def __init__(self, settings: Settings)
    def select_relevant_metrics(
        self,
        question: str,
        top_k: int = 5,
        candidates: int = 200,
        label_overrides: Optional[dict] = None,
    ) -> dict
```

#### `__init__`

初始化Agent。

**参数**:
- `settings` (Settings): 配置对象，必需

**使用示例**:
```python
from agents.metric_selection import MetricSelectionAgent
from mcp_tools.config import Settings

settings = Settings()
agent = MetricSelectionAgent(settings)
```

---

#### `select_relevant_metrics`

选择相关指标。

**参数说明**:
- `question` (str): 用户问题/故障描述，必需
- `top_k` (int): 返回的指标数量，默认5
- `candidates` (int): 候选指标数量，默认200
- `label_overrides` (Optional[dict]): 标签覆盖（用于过滤特定服务/实例），默认None

**返回值**:
```python
{
    "selected_metrics": [
        {
            "metric_name": "prometheus_http_request_duration_seconds",
            "reason": "该指标直接反映了HTTP请求的延迟情况...",
            "query_example": "histogram_quantile(0.99, sum(rate(...)) by (...))",
            "priority": 1
        },
        ...
    ],
    "diagnosis_summary": "通过对上述指标的分析，可以首先确认...",
    "llm_model": "Qwen/Qwen2.5-72B-Instruct",
    "total_metrics_count": 177
}
```

**使用示例**:
```python
result = agent.select_relevant_metrics(
    question="API服务响应时间飙升",
    top_k=5,
    candidates=200,
)

for metric in result['selected_metrics']:
    print(f"{metric['metric_name']}: {metric['reason']}")
```

---

### AnomalyDetectionAgent

异常检测Agent，检测指标中的异常点。

**模块**: `agents.anomaly_detection`

**类定义**:
```python
class AnomalyDetectionAgent:
    def __init__(self, settings: Settings)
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
    ) -> dict
```

#### `__init__`

初始化Agent。

**参数**:
- `settings` (Settings): 配置对象，必需

**使用示例**:
```python
from agents.anomaly_detection import AnomalyDetectionAgent
from mcp_tools.config import Settings

settings = Settings()
agent = AnomalyDetectionAgent(settings)
```

---

#### `detect_anomalies`

检测异常。

**参数说明**:
- `question` (str): 用户问题/故障描述（可能包含时间信息），必需
- `top_k` (int): 检测的指标数量，默认10
- `candidates` (int): 候选指标数量，默认200
- `time_description` (Optional[str]): 自然语言时间描述，默认None
- `start` (Optional[float]): 开始时间戳（秒），默认None
- `end` (Optional[float]): 结束时间戳（秒），默认None
- `step` (str): 查询步长，默认"60s"
- `detector_method` (str): 检测算法（"mad", "zscore", "isolation_forest", "dbscan", "lstm"），默认"mad"
- `detector_params` (Optional[dict]): 算法特定参数，默认None

**返回值**:
```python
{
    "items": [
        {
            "metric_name": "prometheus_http_requests_total",
            "query": "rate(prometheus_http_requests_total[5m])",
            "anomalies": [
                {
                    "timestamp": 1729548000.0,
                    "value": "123.45",
                    "score": 3.5
                },
                ...
            ],
            "summary": "points=241, anomalies=15, method=mad"
        },
        ...
    ]
}
```

**使用示例**:
```python
result = agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=3,
    detector_method="mad",
    detector_params={"threshold": 3.5},
)

for item in result['items']:
    print(f"{item['metric_name']}: {len(item['anomalies'])} 个异常点")
    for anomaly in item['anomalies'][:3]:
        print(f"  时间: {anomaly['timestamp']}, 值: {anomaly['value']}, 分数: {anomaly['score']}")
```

---

## 数据模型API

### Settings

配置对象。

**模块**: `mcp_tools.config`

**类定义**:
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

---

### MetricItem

指标项。

**模块**: `mcp_tools.schemas`

**类定义**:
```python
class MetricItem(BaseModel):
    name: str                    # 指标名称
    help: Optional[str] = None   # 指标说明
    type: Optional[str] = None  # 指标类型
    unit: Optional[str] = None  # 单位
```

---

### SelectedMetricItem

选中的指标项。

**模块**: `mcp_tools.schemas`

**类定义**:
```python
class SelectedMetricItem(BaseModel):
    metric_name: str             # 指标名称
    reason: str                 # 选择理由
    query_example: Optional[str] = None  # PromQL查询示例
    priority: Optional[int] = None       # 优先级
```

---

### TimeSeriesPoint

时间序列数据点。

**模块**: `mcp_tools.schemas`

**类定义**:
```python
class TimeSeriesPoint(BaseModel):
    timestamp: float             # Unix时间戳（秒）
    value: str                  # 指标值（字符串格式）
```

---

### AnomalyPoint

异常点。

**模块**: `mcp_tools.schemas`

**类定义**:
```python
class AnomalyPoint(BaseModel):
    timestamp: float             # 异常时间戳
    value: str                  # 异常值
    score: float                # 异常分数
```

---

## 工具函数API

### 异常检测算法

#### `detect_anomalies`

统一的异常检测接口。

**模块**: `agents.anomaly_detection.detectors`

**函数签名**:
```python
def detect_anomalies(
    values: List[float],
    timestamps: List[float],
    method: str = "mad",
    **kwargs
) -> List[Tuple[float, float, float]]
```

**参数说明**:
- `values` (List[float]): 时间序列值列表，必需
- `timestamps` (List[float]): 时间戳列表，必需
- `method` (str): 检测方法（"mad", "zscore", "isolation_forest", "dbscan", "lstm"），默认"mad"
- `**kwargs`: 算法特定参数

**返回值**:
```python
List[Tuple[float, float, float]]  # [(timestamp, value, score), ...]
```

**使用示例**:
```python
from agents.anomaly_detection.detectors import detect_anomalies

values = [1.0, 2.0, 3.0, 100.0, 2.5, 3.1]  # 100.0是异常值
timestamps = [1729548000.0, 1729548015.0, 1729548030.0, 1729548045.0, 1729548060.0, 1729548075.0]

anomalies = detect_anomalies(
    values=values,
    timestamps=timestamps,
    method="mad",
    threshold=3.5,
)

for ts, val, score in anomalies:
    print(f"异常点: 时间={ts}, 值={val}, 分数={score}")
```

---

#### `detect_anomalies_mad`

MAD算法异常检测。

**模块**: `agents.anomaly_detection.detectors`

**函数签名**:
```python
def detect_anomalies_mad(
    values: List[float],
    timestamps: List[float],
    window: int = 30,
    threshold: float = 3.5
) -> List[Tuple[float, float, float]]
```

**参数说明**:
- `values` (List[float]): 时间序列值列表，必需
- `timestamps` (List[float]): 时间戳列表，必需
- `window` (int): 滑动窗口大小，默认30
- `threshold` (float): 异常阈值（MAD分数的倍数），默认3.5

**返回值**:
```python
List[Tuple[float, float, float]]  # [(timestamp, value, score), ...]
```

---

#### `detect_anomalies_zscore`

Z-Score算法异常检测。

**模块**: `agents.anomaly_detection.detectors`

**函数签名**:
```python
def detect_anomalies_zscore(
    values: List[float],
    timestamps: List[float],
    window: int = 30,
    threshold: float = 3.0
) -> List[Tuple[float, float, float]]
```

**参数说明**:
- `values` (List[float]): 时间序列值列表，必需
- `timestamps` (List[float]): 时间戳列表，必需
- `window` (int): 滑动窗口大小，默认30
- `threshold` (float): Z-Score阈值，默认3.0

**返回值**:
```python
List[Tuple[float, float, float]]  # [(timestamp, value, score), ...]
```

---

#### `detect_anomalies_isolation_forest`

Isolation Forest算法异常检测。

**模块**: `agents.anomaly_detection.detectors`

**函数签名**:
```python
def detect_anomalies_isolation_forest(
    values: List[float],
    timestamps: List[float],
    contamination: float = 0.1,
    n_estimators: int = 100
) -> List[Tuple[float, float, float]]
```

**参数说明**:
- `values` (List[float]): 时间序列值列表，必需
- `timestamps` (List[float]): 时间戳列表，必需
- `contamination` (float): 异常比例（0-1），默认0.1
- `n_estimators` (int): 树的数量，默认100

**返回值**:
```python
List[Tuple[float, float, float]]  # [(timestamp, value, score), ...]
```

**依赖**: scikit-learn

---

#### `detect_anomalies_dbscan`

DBSCAN算法异常检测。

**模块**: `agents.anomaly_detection.detectors`

**函数签名**:
```python
def detect_anomalies_dbscan(
    values: List[float],
    timestamps: List[float],
    eps: float = 0.5,
    min_samples: int = 5
) -> List[Tuple[float, float, float]]
```

**参数说明**:
- `values` (List[float]): 时间序列值列表，必需
- `timestamps` (List[float]): 时间戳列表，必需
- `eps` (float): 邻域半径，默认0.5
- `min_samples` (int): 最小样本数，默认5

**返回值**:
```python
List[Tuple[float, float, float]]  # [(timestamp, value, score), ...]
```

**依赖**: scikit-learn

---

#### `detect_anomalies_lstm`

LSTM Autoencoder算法异常检测。

**模块**: `agents.anomaly_detection.detectors`

**函数签名**:
```python
def detect_anomalies_lstm(
    values: List[float],
    timestamps: List[float],
    hidden_size: int = 64,
    threshold: float = 0.1,
    epochs: int = 50
) -> List[Tuple[float, float, float]]
```

**参数说明**:
- `values` (List[float]): 时间序列值列表，必需
- `timestamps` (List[float]): 时间戳列表，必需
- `hidden_size` (int): LSTM隐藏层大小，默认64
- `threshold` (float): 重构误差阈值，默认0.1
- `epochs` (int): 训练轮数，默认50

**返回值**:
```python
List[Tuple[float, float, float]]  # [(timestamp, value, score), ...]
```

**依赖**: torch

---

## 完整使用示例

### 示例1: 指标选择

```python
from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent

# 初始化配置
settings = Settings(
    prometheus_endpoint="http://192.168.199.5:31091",
    siliconflow_api_key="your-api-key",
)

# 创建Agent
agent = MetricSelectionAgent(settings)

# 选择指标
result = agent.select_relevant_metrics(
    question="API服务响应时间飙升",
    top_k=5,
    candidates=200,
)

# 处理结果
for metric in result['selected_metrics']:
    print(f"{metric['metric_name']}: {metric['reason']}")
```

### 示例2: 异常检测

```python
from mcp_tools.config import Settings
from agents.anomaly_detection import AnomalyDetectionAgent

# 初始化配置
settings = Settings(
    prometheus_endpoint="http://192.168.199.5:31091",
    siliconflow_api_key="your-api-key",
)

# 创建Agent
agent = AnomalyDetectionAgent(settings)

# 检测异常
result = agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=3,
    detector_method="mad",
    detector_params={"threshold": 3.5},
)

# 处理结果
for item in result['items']:
    print(f"{item['metric_name']}: {len(item['anomalies'])} 个异常点")
```

### 示例3: 完整工作流程

```python
from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent
from agents.anomaly_detection import AnomalyDetectionAgent
from mcp_tools.prometheus.query import query_metric_data

# 初始化配置
settings = Settings(...)

# 1. 选择指标
metric_agent = MetricSelectionAgent(settings)
selected = metric_agent.select_relevant_metrics(
    question="API服务响应时间异常",
    top_k=5,
)

# 2. 查询数据
for metric in selected['selected_metrics']:
    data = query_metric_data(
        settings=settings,
        query=metric['query_example'] or metric['metric_name'],
        time_description="最近1小时",
        step="30s",
    )
    print(f"{metric['metric_name']}: {len(data['result'])} 个时间序列")

# 3. 检测异常
anomaly_agent = AnomalyDetectionAgent(settings)
anomalies = anomaly_agent.detect_anomalies(
    question="API服务响应时间异常",
    top_k=3,
    detector_method="mad",
)

# 4. 分析结果
total_anomalies = sum(len(item['anomalies']) for item in anomalies['items'])
print(f"共发现 {total_anomalies} 个异常点")
```

---

## 总结

本文档提供了AIOps RCA Agents项目的完整API参考。所有API都遵循清晰的设计原则：

1. **MCP工具层**: 纯数据访问，不包含智能决策
2. **Agents层**: 智能决策，使用MCP工具进行数据访问
3. **数据模型**: 使用Pydantic定义，类型安全
4. **异常检测**: 多种算法可选，统一接口

更多信息请参考：
- `ARCHITECTURE_IMPLEMENTATION.md` - 完整架构文档
- `demo_usage.py` - 使用演示
- `USAGE_EXAMPLES.md` - 更多示例

