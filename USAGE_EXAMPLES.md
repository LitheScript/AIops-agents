# AIOps Agents 使用指南

## 快速开始

### 1. 安装依赖

```bash
# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件或设置环境变量：

```bash
export PROMETHEUS_ENDPOINT="http://192.168.199.5:31091"
export SILICONFLOW_API_KEY="your-api-key"
export SILICONFLOW_BASE_URL="https://api.siliconflow.cn/v1"
export SILICONFLOW_MODEL="Qwen/Qwen2.5-72B-Instruct"
```

## 使用示例

### 示例1: 指标选择（使用LLM）

```python
from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent

# 初始化配置
settings = Settings(
    prometheus_endpoint="http://192.168.199.5:31091",
    siliconflow_api_key="your-api-key",
)

# 创建指标选择Agent
metric_agent = MetricSelectionAgent(settings)

# 选择相关指标
result = metric_agent.select_relevant_metrics(
    question="API服务响应时间飙升",
    top_k=5,
    candidates=200,
)

# 查看结果
for metric in result['selected_metrics']:
    print(f"{metric['metric_name']}: {metric['reason']}")
```

### 示例2: 异常检测（使用传统算法）

```python
from agents.anomaly_detection import AnomalyDetectionAgent

# 创建异常检测Agent
anomaly_agent = AnomalyDetectionAgent(settings)

# 检测异常
result = anomaly_agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=3,
    detector_method="mad",  # 使用MAD算法
    detector_params={"threshold": 3.5},
)

# 查看异常点
for item in result['items']:
    print(f"{item['metric_name']}: {len(item['anomalies'])} 个异常点")
    for anomaly in item['anomalies']:
        print(f"  时间: {anomaly['timestamp']}, 值: {anomaly['value']}, 分数: {anomaly['score']}")
```

### 示例3: 查询Prometheus数据（MCP工具层）

```python
from mcp_tools.prometheus.query import query_metric_data
import time

# 查询指标数据
result = query_metric_data(
    query='{__name__="prometheus_http_requests_total"}',
    start=time.time() - 3600,  # 1小时前
    end=time.time(),
    step="30s",
    prometheus_endpoint="http://192.168.199.5:31091",
)

# 查看数据
for series in result['result']:
    print(f"指标: {series['metric']}")
    print(f"数据点: {len(series['values'])}")
```

### 示例4: 从描述中提取时间

```python
from mcp_tools.time_parser import extract_time_from_description
from datetime import datetime

# 从描述中提取时间
incident = "API服务在10月22日早上6点到8点期间响应时间飙升"
extracted_time = extract_time_from_description(incident, tz_name="Asia/Shanghai")

if extracted_time:
    start_timestamp, end_timestamp = extracted_time
    print(f"开始时间: {datetime.fromtimestamp(start_timestamp)}")
    print(f"结束时间: {datetime.fromtimestamp(end_timestamp)}")
```

### 示例5: 使用不同的异常检测算法

```python
from agents.anomaly_detection import AnomalyDetectionAgent, DETECTORS

anomaly_agent = AnomalyDetectionAgent(settings)

# 查看可用的算法
print("可用的异常检测算法:")
for method, info in DETECTORS.items():
    print(f"  {method}: {info['name']}")

# 使用MAD算法
result_mad = anomaly_agent.detect_anomalies(
    question="API服务响应时间异常",
    detector_method="mad",
)

# 使用Z-Score算法
result_zscore = anomaly_agent.detect_anomalies(
    question="API服务响应时间异常",
    detector_method="zscore",
)

# 使用Isolation Forest算法（需要scikit-learn）
result_if = anomaly_agent.detect_anomalies(
    question="API服务响应时间异常",
    detector_method="isolation_forest",
)
```

## 完整工作流程示例

```python
from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent
from agents.anomaly_detection import AnomalyDetectionAgent

# 1. 初始化配置
settings = Settings(
    prometheus_endpoint="http://192.168.199.5:31091",
    siliconflow_api_key="your-api-key",
)

# 2. 选择相关指标
metric_agent = MetricSelectionAgent(settings)
selected = metric_agent.select_relevant_metrics(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=5,
)

# 3. 检测异常
anomaly_agent = AnomalyDetectionAgent(settings)
anomalies = anomaly_agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=3,
    detector_method="mad",
)

# 4. 分析结果
print(f"选中了 {len(selected['selected_metrics'])} 个指标")
print(f"发现了 {sum(len(item['anomalies']) for item in anomalies['items'])} 个异常点")
```

## 运行演示脚本

```bash
# 运行完整演示
python demo_usage.py
```

演示脚本会展示：
1. ✅ 使用 MetricSelectionAgent 选择指标
2. ✅ 使用 MCP 工具层查询 Prometheus 数据
3. ✅ 使用 AnomalyDetectionAgent 检测异常
4. ✅ 使用不同的异常检测算法
5. ✅ 向后兼容性演示

## 架构说明

```
AIOps_agents/
├── mcp_tools/              # MCP工具层（纯数据访问）
│   ├── prometheus/        # Prometheus查询工具
│   └── time_parser.py     # 时间解析工具
│
├── agents/                # Agents层（智能决策）
│   ├── metric_selection/  # 指标选择Agent（使用LLM）
│   └── anomaly_detection/ # 异常检测Agent（使用传统算法）
│
└── demo_usage.py          # 使用演示脚本
```

## 更多文档

- **架构设计**: `ARCHITECTURE_DESIGN.md`
- **异常检测算法**: `ANOMALY_DETECTION.md`
- **迁移指南**: `MIGRATION_GUIDE.md`

