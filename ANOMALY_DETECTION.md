# AIOps RCA Agents 异常检测算法说明

## 📊 支持的异常检测算法

异常检测Agent现在支持多种传统时序异常检测算法，**不使用大模型**进行异常检测。

### 1. MAD (Median Absolute Deviation) - 默认算法 ✅

**特点**：
- 无需额外依赖（只需要numpy）
- 对异常值鲁棒
- 适合大多数时序数据

**参数**：
- `window`: 滑动窗口大小（默认30）
- `threshold`: 异常阈值（默认3.5）

**使用示例**：
```python
from agents.anomaly_detection import AnomalyDetectionAgent

agent = AnomalyDetectionAgent(settings)
result = agent.detect_anomalies(
    question="API服务响应时间飙升",
    detector_method="mad",
    detector_params={"window": 30, "threshold": 3.5}
)
```

### 2. Z-Score ✅

**特点**：
- 无需额外依赖（只需要numpy）
- 基于统计标准差
- 适合正态分布的数据

**参数**：
- `window`: 滑动窗口大小（默认30）
- `threshold`: Z-Score阈值（默认3.0）

**使用示例**：
```python
result = agent.detect_anomalies(
    question="...",
    detector_method="zscore",
    detector_params={"window": 30, "threshold": 3.0}
)
```

### 3. Isolation Forest ⚠️ 需要scikit-learn

**特点**：
- 基于随机森林的异常检测
- 适合高维数据
- 不需要标签数据

**依赖**：
```bash
pip install scikit-learn
```

**参数**：
- `contamination`: 异常比例（默认0.1）
- `n_estimators`: 树的数量（默认100）

**使用示例**：
```python
result = agent.detect_anomalies(
    question="...",
    detector_method="isolation_forest",
    detector_params={"contamination": 0.1, "n_estimators": 100}
)
```

### 4. DBSCAN ⚠️ 需要scikit-learn

**特点**：
- 基于密度的聚类算法
- 可以检测任意形状的异常
- 适合多变量时序数据

**依赖**：
```bash
pip install scikit-learn
```

**参数**：
- `eps`: DBSCAN的eps参数（默认0.5）
- `min_samples`: 最小样本数（默认5）

**使用示例**：
```python
result = agent.detect_anomalies(
    question="...",
    detector_method="dbscan",
    detector_params={"eps": 0.5, "min_samples": 5}
)
```

### 5. LSTM Autoencoder ⚠️ 需要torch（可选）

**特点**：
- 基于深度学习的异常检测
- 可以学习复杂的时序模式
- 适合长期依赖的时序数据

**依赖**：
```bash
pip install torch
```

**参数**：
- `window_size`: LSTM窗口大小（默认10）
- `threshold_percentile`: 重构误差的百分位数阈值（默认95.0）

**使用示例**：
```python
result = agent.detect_anomalies(
    question="...",
    detector_method="lstm",
    detector_params={"window_size": 10, "threshold_percentile": 95.0}
)
```

## 🎯 算法选择建议

| 场景 | 推荐算法 | 原因 |
|------|---------|------|
| 一般时序数据 | MAD | 鲁棒性好，无需额外依赖 |
| 正态分布数据 | Z-Score | 简单高效 |
| 高维数据 | Isolation Forest | 适合多维特征 |
| 复杂模式 | LSTM | 可以学习长期依赖 |
| 密度异常 | DBSCAN | 适合聚类异常 |

## 📝 完整使用示例

```python
from mcp_tools.config import Settings
from agents.anomaly_detection import AnomalyDetectionAgent

# 初始化设置
settings = Settings(
    prometheus_endpoint="http://localhost:9090",
    modelscope_api_key="your-key",  # 用于指标选择，不用于异常检测
)

# 创建异常检测Agent
agent = AnomalyDetectionAgent(settings)

# 检测异常（使用MAD算法）
result = agent.detect_anomalies(
    question="API服务在10月22日早上6点到8点期间响应时间飙升",
    top_k=5,
    detector_method="mad",  # 使用传统算法，不使用LLM
    detector_params={
        "window": 30,
        "threshold": 3.5
    }
)

# 查看结果
for item in result["items"]:
    print(f"指标: {item['metric_name']}")
    print(f"异常点数: {len(item['anomalies'])}")
    for anomaly in item['anomalies'][:3]:  # 显示前3个异常点
        print(f"  时间: {anomaly['timestamp']}, 值: {anomaly['value']}, 分数: {anomaly['score']:.2f}")
```

## ⚠️ 重要说明

1. **异常检测不使用LLM**：所有异常检测算法都是传统的统计/机器学习算法
2. **LLM仅用于指标选择**：LLM只用于从大量指标中选择相关指标，不用于异常检测本身
3. **算法可扩展**：可以轻松添加新的异常检测算法到`detectors.py`


