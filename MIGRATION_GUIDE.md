# 架构迁移指南

## 📋 概述

为了清晰分离MCP工具层和Agents层，我们重构了架构。现在：
- **MCP工具层**：只负责数据访问（Prometheus查询等）
- **Agents层**：负责智能决策（指标选择、异常检测等）

## 🔄 API变更

### 1. 指标选择

**旧方式（已弃用）**：
```python
from mcp_tools.tools import handle_select_metrics

result = handle_select_metrics(settings, {
    "question": "API服务响应时间飙升",
    "top_k": 5,
    "candidates": 200,
}, None)
```

**新方式（推荐）**：
```python
from agents.metric_selection import MetricSelectionAgent

agent = MetricSelectionAgent(settings)
result = agent.select_relevant_metrics(
    question="API服务响应时间飙升",
    top_k=5,
    candidates=200,
)
```

### 2. 异常检测

**旧方式（已弃用）**：
```python
from mcp_tools.tools import handle_detect_anomalies

result = handle_detect_anomalies(settings, {
    "question": "API服务响应时间飙升",
    "top_k": 10,
    "time_description": "10月22日早上6点到8点",
})
```

**新方式（推荐）**：
```python
from agents.anomaly_detection import AnomalyDetectionAgent

agent = AnomalyDetectionAgent(settings)
result = agent.detect_anomalies(
    question="API服务响应时间飙升",
    top_k=10,
    time_description="10月22日早上6点到8点",
    detector_method="mad",  # 使用传统算法，不使用LLM
    detector_params={"threshold": 3.5},
)
```

## 📊 新架构优势

1. **职责清晰**：MCP工具只负责数据访问，Agents负责智能决策
2. **易于测试**：可以独立测试MCP工具和Agents
3. **易于扩展**：新增Agent或MCP工具都很简单
4. **符合MCP协议**：MCP工具层符合MCP协议设计原则
5. **异常检测不使用LLM**：使用传统时序异常检测算法

## 🎯 支持的异常检测算法

| 算法 | 方法名 | 依赖 | 特点 |
|------|--------|------|------|
| MAD | `"mad"` | numpy | 默认，对异常值鲁棒 |
| Z-Score | `"zscore"` | numpy | 基于统计标准差 |
| Isolation Forest | `"isolation_forest"` | scikit-learn | 适合高维数据 |
| DBSCAN | `"dbscan"` | scikit-learn | 基于密度聚类 |
| LSTM | `"lstm"` | torch | 深度学习（可选） |

## 📝 完整示例

```python
from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent
from agents.anomaly_detection import AnomalyDetectionAgent

# 初始化设置
settings = Settings(
    prometheus_endpoint="http://localhost:9090",
    modelscope_api_key="your-key",
)

# 1. 指标选择（使用LLM）
metric_agent = MetricSelectionAgent(settings)
selected = metric_agent.select_relevant_metrics(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=5,
)

# 2. 异常检测（使用传统算法）
anomaly_agent = AnomalyDetectionAgent(settings)
anomalies = anomaly_agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=5,
    detector_method="mad",
    detector_params={"threshold": 3.5},
)

# 查看结果
for item in anomalies["items"]:
    print(f"指标: {item['metric_name']}")
    print(f"异常点数: {len(item['anomalies'])}")
```

## ⚠️ 向后兼容性

为了保持向后兼容性，旧的 `handle_select_metrics` 和 `handle_detect_anomalies` 函数仍然可用，但会：
1. 显示弃用警告
2. 内部委托给新的Agents
3. 如果新Agents失败，回退到旧实现

## 🚀 迁移步骤

1. **更新导入**：从 `mcp_tools.tools` 改为 `agents.metric_selection` 和 `agents.anomaly_detection`
2. **创建Agent实例**：使用 `MetricSelectionAgent(settings)` 和 `AnomalyDetectionAgent(settings)`
3. **调用新API**：使用Agent的方法而不是直接调用handle函数
4. **测试**：确保功能正常

## 📚 相关文档

- `ARCHITECTURE_DESIGN.md`：架构设计文档
- `ANOMALY_DETECTION.md`：异常检测算法详细说明


