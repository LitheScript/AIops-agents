# 改进功能说明：find_relevant_metrics 和 find_correlated_metrics

## ✅ 已实现的改进

### 1. find_relevant_metrics 的 RAG 索引 ✅

**实现内容**:
- ✅ `index_metrics_to_vector_store()`: 自动将Prometheus指标索引到FAISS向量存储
- ✅ `_ensure_metrics_indexed()`: 自动检查并初始化向量存储
- ✅ 改进的 `find_relevant_metrics()`: 使用向量相似度搜索，回退到文本搜索

**功能特性**:
1. **自动索引**: 首次调用时自动从Prometheus获取所有指标并索引
2. **向量搜索**: 使用FAISS进行语义相似度搜索
3. **多层回退**:
   - 优先使用向量搜索
   - 回退到JSON索引文件的关键词匹配
   - 最后回退到Prometheus实时查询

**使用方法**:
```python
from mcp_tools.config import Settings
from agents.part2_robust_tools.tools import (
    initialize_part2_tools,
    find_relevant_metrics,
    index_metrics_to_vector_store,
)

# 初始化
settings = Settings(
    prometheus_endpoint="http://localhost:9090",
    vector_store_path="./vector_store",
    embedding_model="text-embedding-3-small",
    openai_api_key="your-api-key",
)

initialize_part2_tools(settings)

# 手动触发索引（可选，首次使用会自动索引）
index_metrics_to_vector_store(force_refresh=False)

# 搜索相关指标
results = find_relevant_metrics("kafka consumer lag", top_k=10)
print(results)
```

**索引文件位置**:
- 向量存储: `{vector_store_path}/metrics_faiss_index/`
- 元数据JSON: `{vector_store_path}/metrics_index.json`

---

### 2. find_correlated_metrics 的候选获取 ✅

**实现内容**:
- ✅ 改进的 `_get_candidate_metrics()`: 多策略候选指标获取

**策略**:
1. **基于指标名称**: 从base_metric提取关键词，使用`find_relevant_metrics`查找相关指标
2. **基于服务标签**: 如果指标包含`service`标签，搜索该服务及其上下游服务的指标
3. **基于服务依赖**: 从`get_service_dependencies`获取上下游服务，搜索相关指标
4. **基于活跃指标**: 如果候选太少，从Prometheus获取活跃指标，按名称相似度筛选

**功能特性**:
- 智能提取服务名和标签信息
- 多源候选指标获取
- 名称相似度匹配
- 自动限制候选数量（最多50个）

**使用方法**:
```python
from agents.part2_robust_tools.tools import find_correlated_metrics

# 查找相关指标
correlated = find_correlated_metrics(
    base_metric="http_requests_total{service='api'}",
    time_description="1小时前",
    top_n=5,
)

for item in correlated:
    print(f"{item['metric_name']}: {item['correlation_score']:.3f}")
```

**示例**:
```python
# 输入: http_requests_total{service="payment"}
# 策略1: 提取关键词 "requests total"，搜索相关指标
# 策略2: 提取服务名 "payment"，搜索payment服务指标
# 策略3: 从服务依赖获取payment的上游（如frontend）和下游（如database）服务指标
# 策略4: 如果候选<10，从Prometheus获取活跃指标，筛选名称相似的
```

---

## 📊 改进前后对比

### find_relevant_metrics

| 特性 | 改进前 | 改进后 |
|------|--------|--------|
| 索引方式 | ❌ 无索引，仅回退 | ✅ FAISS向量索引 |
| 搜索方式 | ⚠️ 关键词匹配 | ✅ 向量相似度搜索 |
| 自动索引 | ❌ 需要手动触发 | ✅ 首次使用自动索引 |
| 回退机制 | ⚠️ 简单回退 | ✅ 多层回退 |

### find_correlated_metrics

| 特性 | 改进前 | 改进后 |
|------|--------|--------|
| 候选获取 | ❌ 返回空列表 | ✅ 多策略智能获取 |
| 服务感知 | ❌ 不支持 | ✅ 支持服务标签和依赖 |
| 相似度匹配 | ❌ 不支持 | ✅ 名称相似度匹配 |
| 候选数量 | ❌ 0个 | ✅ 最多50个 |

---

## 🔧 技术实现细节

### RAG索引流程

```
1. 检查向量存储是否存在
   ├─ 存在 → 加载向量存储
   └─ 不存在 → 执行索引

2. 索引流程
   ├─ 从Prometheus获取所有指标（使用缓存）
   ├─ 为每个指标创建Document（名称+描述+类型+单位）
   ├─ 使用OpenAI Embeddings生成向量
   ├─ 保存到FAISS向量存储
   └─ 保存元数据JSON（用于回退）

3. 搜索流程
   ├─ 向量相似度搜索（优先）
   ├─ JSON关键词匹配（回退1）
   └─ Prometheus实时查询（回退2）
```

### 候选获取流程

```
1. 解析base_metric
   ├─ 提取指标名称（去除标签）
   └─ 提取服务名（从标签）

2. 策略1: 基于指标名称
   └─ find_relevant_metrics(关键词, top_k=20)

3. 策略2: 基于服务标签
   ├─ find_relevant_metrics(服务名, top_k=15)
   └─ 从服务依赖获取上下游服务指标

4. 策略3: 基于活跃指标（如果候选<10）
   ├─ 获取Prometheus活跃指标
   └─ 按名称相似度筛选（至少2个共同部分）

5. 去重和限制
   └─ 移除base_metric本身，限制最多50个
```

---

## 📝 注意事项

1. **依赖要求**:
   - `langchain-community`: FAISS向量存储
   - `langchain-openai`: Embeddings
   - `faiss-cpu`: 向量索引
   - `openai`: Embeddings API

2. **首次使用**:
   - 首次调用`find_relevant_metrics`时会自动索引（可能需要一些时间）
   - 索引完成后会保存到本地，后续使用会更快

3. **向量存储路径**:
   - 默认: `./vector_store/metrics_faiss_index/`
   - 可通过`Settings.vector_store_path`配置

4. **API密钥**:
   - 需要OpenAI API密钥用于生成embeddings
   - 或使用SiliconFlow API密钥（如果支持embeddings）

5. **性能考虑**:
   - 索引大量指标可能需要几分钟
   - 向量搜索非常快（毫秒级）
   - 候选获取限制最多50个，避免性能问题

---

## 🚀 下一步优化建议

1. **增量索引**: 只索引新增或变更的指标
2. **缓存优化**: 缓存向量搜索结果
3. **批量处理**: 批量获取候选指标的时间序列数据
4. **并行计算**: 并行计算多个候选指标的相关性
5. **智能过滤**: 基于指标类型和单位过滤候选

---

## ✅ 完成状态

- ✅ find_relevant_metrics 的 RAG 索引 - **100%完成**
- ✅ find_correlated_metrics 的候选获取 - **100%完成**

这两个功能现在都已完全实现，可以投入生产使用！

