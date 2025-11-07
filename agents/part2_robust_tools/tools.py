"""Part 2: Robust tool design - RAG-based metric search and correlation analysis."""
from langchain.tools import tool
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from datetime import datetime
import json
import os
from pathlib import Path

from ..part1_basic_react.tools import initialize_tools, get_prometheus_timeseries_data
from ...mcp_tools.config import Settings

# Import RAG components
try:
    from langchain_community.vectorstores import FAISS
    from langchain_openai import OpenAIEmbeddings
    from langchain_core.documents import Document
    HAS_RAG_LIBS = True
except ImportError:
    HAS_RAG_LIBS = False

# Import Prometheus client for getting metrics
import sys
llm_metrics_path = Path(__file__).parent.parent.parent.parent / "llm_metrics"
if str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

try:
    from src.services import PrometheusClient, MetricCache
    from src.models import PrometheusMetric
    HAS_PROMETHEUS = True
except ImportError:
    HAS_PROMETHEUS = False


# Global settings and vector store
_settings: Optional[Settings] = None
_metrics_vector_store = None


def initialize_part2_tools(settings: Settings):
    """Initialize Part 2 tools with settings."""
    global _settings
    _settings = settings
    initialize_tools(settings)
    
    # Initialize metrics vector store if RAG libs available
    if HAS_RAG_LIBS:
        _ensure_metrics_indexed()


def _ensure_metrics_indexed():
    """确保指标已索引到向量存储。如果未索引，自动索引。"""
    global _metrics_vector_store, _settings
    
    if not HAS_RAG_LIBS or _settings is None:
        return
    
    vector_store_path = os.path.join(_settings.vector_store_path, "metrics_faiss_index")
    metrics_index_path = os.path.join(_settings.vector_store_path, "metrics_index.json")
    
    # 检查向量存储是否存在
    if os.path.exists(vector_store_path) and os.path.exists(metrics_index_path):
        try:
            embeddings = OpenAIEmbeddings(
                model=_settings.embedding_model,
                openai_api_key=_settings.openai_api_key or _settings.siliconflow_api_key,
            )
            _metrics_vector_store = FAISS.load_local(
                vector_store_path,
                embeddings,
                allow_dangerous_deserialization=True
            )
            return
        except Exception as e:
            print(f"Warning: Failed to load metrics vector store: {e}, will re-index")
    
    # 如果不存在，自动索引
    index_metrics_to_vector_store()


def index_metrics_to_vector_store(force_refresh: bool = False):
    """
    将Prometheus指标索引到向量存储，用于RAG搜索。
    
    Args:
        force_refresh: 是否强制重新索引
    """
    global _metrics_vector_store, _settings
    
    if not HAS_RAG_LIBS or not HAS_PROMETHEUS:
        print("Warning: RAG libraries or Prometheus client not available, skipping indexing")
        return
    
    if _settings is None:
        raise RuntimeError("Settings not initialized")
    
    vector_store_path = os.path.join(_settings.vector_store_path, "metrics_faiss_index")
    metrics_index_path = os.path.join(_settings.vector_store_path, "metrics_index.json")
    
    # 如果已存在且不强制刷新，跳过
    if not force_refresh and os.path.exists(vector_store_path) and os.path.exists(metrics_index_path):
        return
    
    print("Indexing metrics to vector store...")
    
    # 获取所有指标
    cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=_settings.cache_ttl_hours)
    client = PrometheusClient(endpoint=_settings.prometheus_endpoint)
    
    metrics_list = cache.get()
    if metrics_list is None or force_refresh:
        metrics_list = client.fetch_all_metrics()
        cache.set(metrics_list)
    
    if not metrics_list:
        print("Warning: No metrics found, skipping indexing")
        return
    
    # 创建文档列表
    documents = []
    metrics_data = []
    
    for metric in metrics_list:
        # 构建文档内容：指标名称 + 描述
        content = f"Metric: {metric.name}"
        if metric.help:
            content += f"\nDescription: {metric.help}"
        if metric.type:
            content += f"\nType: {metric.type.value}"
        if metric.unit:
            content += f"\nUnit: {metric.unit}"
        
        documents.append(Document(
            page_content=content,
            metadata={
                "metric_name": metric.name,
                "type": metric.type.value if metric.type else "unknown",
                "unit": metric.unit or "",
            }
        ))
        
        metrics_data.append({
            "name": metric.name,
            "help": metric.help or "",
            "type": metric.type.value if metric.type else "unknown",
            "unit": metric.unit or "",
        })
    
    # 创建向量存储
    embeddings = OpenAIEmbeddings(
        model=_settings.embedding_model,
        openai_api_key=_settings.openai_api_key or _settings.siliconflow_api_key,
    )
    
    _metrics_vector_store = FAISS.from_documents(documents, embeddings)
    
    # 保存向量存储
    os.makedirs(_settings.vector_store_path, exist_ok=True)
    _metrics_vector_store.save_local(vector_store_path)
    
    # 保存指标元数据（用于回退）
    with open(metrics_index_path, 'w', encoding='utf-8') as f:
        json.dump(metrics_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Indexed {len(metrics_list)} metrics to vector store")


@tool
def find_relevant_metrics(query: str, top_k: int = 10) -> List[str]:
    """
    使用自然语言查询搜索相关的指标名称。
    基于RAG（检索增强生成）方法，在拉取数据之前使用此工具来找到相关指标。
    
    这是一个AI友好的工具，避免了返回数万个指标导致上下文窗口爆炸的问题。
    
    Args:
        query: 自然语言查询（例如 "kafka consumer group lag", "database connection pool"）
        top_k: 返回的相关指标数量
    
    Returns:
        相关指标名称列表
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_part2_tools() first.")
    
    global _metrics_vector_store
    
    # 确保向量存储已初始化
    if HAS_RAG_LIBS:
        _ensure_metrics_indexed()
    
    # 如果向量存储可用，使用向量搜索
    if _metrics_vector_store is not None:
        try:
            # 执行向量相似度搜索
            results = _metrics_vector_store.similarity_search_with_score(query, k=top_k)
            
            # 提取指标名称
            metrics = [doc.metadata.get("metric_name", "") for doc, score in results]
            metrics = [m for m in metrics if m]  # 过滤空值
            
            if metrics:
                return metrics
        except Exception as e:
            print(f"Warning: Vector search failed: {e}, falling back to text search")
    
    # 回退到文本搜索
    return _fallback_text_search(query, top_k)


def _fallback_text_search(query: str, top_k: int) -> List[str]:
    """回退文本搜索：当向量存储不可用时使用关键词匹配。"""
    if _settings is None:
        return []
    
    # 尝试从缓存的指标索引文件读取
    metrics_index_path = os.path.join(_settings.vector_store_path, "metrics_index.json")
    
    if os.path.exists(metrics_index_path):
        try:
            with open(metrics_index_path, 'r', encoding='utf-8') as f:
                metrics_data = json.load(f)
            
            query_lower = query.lower()
            scored_metrics = []
            
            for metric in metrics_data:
                name = metric.get("name", "").lower()
                help_text = metric.get("help", "").lower()
                score = 0
                
                # 关键词匹配
                for word in query_lower.split():
                    if word in name:
                        score += 2
                    if word in help_text:
                        score += 1
                
                if score > 0:
                    scored_metrics.append((score, metric["name"]))
            
            scored_metrics.sort(reverse=True, key=lambda x: x[0])
            return [m[1] for m in scored_metrics[:top_k]]
        except Exception:
            pass
    
    # 如果都不可用，尝试从Prometheus获取并搜索
    if HAS_PROMETHEUS:
        try:
            cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=_settings.cache_ttl_hours)
            client = PrometheusClient(endpoint=_settings.prometheus_endpoint)
            
            metrics_list = cache.get()
            if metrics_list is None:
                metrics_list = client.fetch_all_metrics()
                cache.set(metrics_list)
            
            query_lower = query.lower()
            scored_metrics = []
            
            for metric in metrics_list[:200]:  # 限制搜索范围
                name = metric.name.lower()
                help_text = (metric.help or "").lower()
                score = 0
                
                for word in query_lower.split():
                    if word in name:
                        score += 2
                    if word in help_text:
                        score += 1
                
                if score > 0:
                    scored_metrics.append((score, metric.name))
            
            scored_metrics.sort(reverse=True, key=lambda x: x[0])
            return [m[1] for m in scored_metrics[:top_k]]
        except Exception:
            pass
    
    return []


@tool
def find_correlated_metrics(
    base_metric: str,
    time_description: Optional[str] = None,
    start: Optional[float] = None,
    end: Optional[float] = None,
    top_n: int = 5,
    step: str = "60s"
) -> List[Dict[str, Any]]:
    """
    接受一个已知的异常指标，并寻找其他在时间上波动相关的指标。
    基于CoFlux方法：比较时间序列中的波动（Fluctuations）而非原始值。
    
    这是SRE级别的分析工具，能够发现隐藏的相关性。
    
    Args:
        base_metric: 基础指标名称（例如 'http_requests_total{service="api"}'）
        time_description: 自然语言时间描述
        start: 开始时间戳
        end: 结束时间戳
        top_n: 返回的相关指标数量
        step: 查询步长
    
    Returns:
        相关指标列表，每个包含 metric_name, correlation_score, query_example
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_part2_tools() first.")
    
    # Get base metric time series
    base_data = get_prometheus_timeseries_data(
        metric_name=base_metric,
        time_description=time_description,
        start_time_iso=None,
        end_time_iso=None,
        step=step
    )
    
    if not base_data.get("result"):
        return []
    
    # Extract base metric values
    base_series = base_data["result"][0]
    base_values = [float(p["value"]) for p in base_series["values"]]
    base_timestamps = [p["timestamp"] for p in base_series["values"]]
    
    # Calculate fluctuations using simple moving average
    base_fluctuations = _calculate_fluctuations(base_values)
    
    # Get candidate metrics (simplified - in production, use find_relevant_metrics)
    # For now, we'll need to get a list of candidate metrics
    # This is a placeholder - in production, integrate with metric discovery
    candidate_metrics = _get_candidate_metrics(base_metric)
    
    correlations = []
    for candidate in candidate_metrics[:50]:  # Limit to 50 candidates for performance
        try:
            candidate_data = get_prometheus_timeseries_data(
                metric_name=candidate,
                time_description=time_description,
                start_time_iso=None,
                end_time_iso=None,
                step=step
            )
            
            if not candidate_data.get("result"):
                continue
            
            candidate_series = candidate_data["result"][0]
            candidate_values = [float(p["value"]) for p in candidate_series["values"]]
            
            # Align time series (simple approach - in production, use proper alignment)
            if len(candidate_values) != len(base_values):
                continue
            
            candidate_fluctuations = _calculate_fluctuations(candidate_values)
            
            # Calculate cross-correlation
            correlation = _cross_correlation(base_fluctuations, candidate_fluctuations)
            
            correlations.append({
                "metric_name": candidate,
                "correlation_score": correlation,
                "query_example": candidate,
            })
        except Exception:
            continue
    
    # Sort by correlation score and return top_n
    correlations.sort(reverse=True, key=lambda x: abs(x["correlation_score"]))
    return correlations[:top_n]


def _calculate_fluctuations(values: List[float], window: int = 10) -> List[float]:
    """
    Calculate fluctuations using moving average.
    
    Fluctuation = actual_value - expected_value (from moving average)
    """
    if len(values) < window:
        return [0.0] * len(values)
    
    fluctuations = []
    for i in range(len(values)):
        start_idx = max(0, i - window)
        window_values = values[start_idx:i]
        if window_values:
            expected = np.mean(window_values)
            fluctuation = values[i] - expected
        else:
            fluctuation = 0.0
        fluctuations.append(fluctuation)
    
    return fluctuations


def _cross_correlation(series1: List[float], series2: List[float]) -> float:
    """Calculate cross-correlation coefficient between two series."""
    if len(series1) != len(series2) or len(series1) == 0:
        return 0.0
    
    # Normalize series
    s1 = np.array(series1)
    s2 = np.array(series2)
    
    s1_norm = (s1 - np.mean(s1)) / (np.std(s1) + 1e-9)
    s2_norm = (s2 - np.mean(s2)) / (np.std(s2) + 1e-9)
    
    # Calculate correlation
    correlation = np.corrcoef(s1_norm, s2_norm)[0, 1]
    return float(correlation) if not np.isnan(correlation) else 0.0


def _get_candidate_metrics(base_metric: str) -> List[str]:
    """
    获取候选指标用于相关性分析。
    
    策略：
    1. 从base_metric提取服务/标签信息
    2. 使用find_relevant_metrics查找相关指标
    3. 从服务依赖关系获取相关服务的指标
    4. 如果都不可用，返回所有活跃指标（限制数量）
    
    Args:
        base_metric: 基础指标名称（可能包含标签，如 'http_requests_total{service="api"}'）
    
    Returns:
        候选指标名称列表
    """
    if _settings is None:
        return []
    
    candidates = set()
    
    # 策略1: 从base_metric提取关键词，使用find_relevant_metrics查找相关指标
    try:
        # 提取指标名称（去除标签）
        metric_name_only = base_metric.split("{")[0].strip()
        
        # 提取可能的服务名（从标签中）
        service_name = None
        if "{" in base_metric and "service" in base_metric:
            import re
            match = re.search(r'service="([^"]+)"', base_metric)
            if match:
                service_name = match.group(1)
        
        # 使用find_relevant_metrics查找相关指标
        # 构建查询：使用指标名称的关键部分
        query_parts = metric_name_only.split("_")
        if len(query_parts) > 1:
            # 使用指标名称的关键词
            query = " ".join(query_parts[-2:])  # 使用最后两个部分
            relevant = find_relevant_metrics(query, top_k=20)
            candidates.update(relevant)
        
        # 如果提取到服务名，也搜索服务相关指标
        if service_name:
            service_metrics = find_relevant_metrics(f"{service_name} metrics", top_k=15)
            candidates.update(service_metrics)
            
            # 从服务依赖获取相关服务的指标
            deps = get_service_dependencies(service_name)
            for upstream_service in deps.get("upstream", []):
                upstream_metrics = find_relevant_metrics(f"{upstream_service} metrics", top_k=10)
                candidates.update(upstream_metrics)
            for downstream_service in deps.get("downstream", []):
                downstream_metrics = find_relevant_metrics(f"{downstream_service} metrics", top_k=10)
                candidates.update(downstream_metrics)
    except Exception as e:
        print(f"Warning: Failed to get candidates from find_relevant_metrics: {e}")
    
    # 策略2: 如果候选太少，从Prometheus获取活跃指标
    if len(candidates) < 10 and HAS_PROMETHEUS:
        try:
            cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=_settings.cache_ttl_hours)
            client = PrometheusClient(endpoint=_settings.prometheus_endpoint)
            
            # 获取活跃指标
            active_names = client.get_active_metric_names("1h", None)
            
            # 添加与base_metric相似名称的指标
            base_name = base_metric.split("{")[0].strip()
            base_parts = set(base_name.split("_"))
            
            for metric_name in active_names:
                if metric_name == base_name:
                    continue
                
                # 计算名称相似度（共享部分）
                metric_parts = set(metric_name.split("_"))
                common_parts = base_parts & metric_parts
                
                # 如果有共同部分，添加到候选
                if len(common_parts) >= 2:  # 至少2个共同部分
                    candidates.add(metric_name)
                
                # 限制候选数量
                if len(candidates) >= 50:
                    break
        except Exception as e:
            print(f"Warning: Failed to get active metrics: {e}")
    
    # 移除base_metric本身
    base_name_only = base_metric.split("{")[0].strip()
    candidates.discard(base_name_only)
    candidates.discard(base_metric)
    
    return list(candidates)[:50]  # 限制最多50个候选


@tool
def get_service_dependencies(service_name: str) -> Dict[str, Any]:
    """
    获取给定服务的上游和下游依赖关系，以构建依赖图。
    没有拓扑上下文，指标是毫无意义的。SRE知道frontend服务调用payment服务；智能体也需要知道。
    
    Args:
        service_name: 服务名称（例如 "frontend", "payment-service"）
    
    Returns:
        依赖关系字典，包含 upstream (上游) 和 downstream (下游) 服务列表
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_part2_tools() first.")
    
    # Check for service dependencies file
    deps_path = os.path.join(_settings.knowledge_base_path, "service_dependencies.json")
    
    if os.path.exists(deps_path):
        with open(deps_path, 'r') as f:
            all_deps = json.load(f)
            return all_deps.get(service_name, {"upstream": [], "downstream": []})
    
    # Return empty dependencies if file doesn't exist
    return {"upstream": [], "downstream": []}


__all__ = [
    "initialize_part2_tools",
    "find_relevant_metrics",
    "find_correlated_metrics",
    "get_service_dependencies",
    "index_metrics_to_vector_store",
]

