"""Part 2: Robust tool design - RAG-based metric search and correlation analysis."""
from langchain.tools import tool
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from datetime import datetime
import json
import os

from ..part1_basic_react.tools import initialize_tools, get_prometheus_timeseries_data
from ...mcp_tools.config import Settings


# Global settings
_settings: Optional[Settings] = None


def initialize_part2_tools(settings: Settings):
    """Initialize Part 2 tools with settings."""
    global _settings
    _settings = settings
    initialize_tools(settings)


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
    
    # Check if vector store exists
    vector_store_path = _settings.vector_store_path
    metrics_index_path = os.path.join(vector_store_path, "metrics_index.json")
    
    if not os.path.exists(metrics_index_path):
        # If index doesn't exist, fallback to simple text matching
        # In production, this should trigger an indexing pipeline
        return _fallback_text_search(query, top_k)
    
    # Load metrics index
    with open(metrics_index_path, 'r') as f:
        metrics_data = json.load(f)
    
    # Simple semantic search (in production, use proper vector DB)
    # For now, use keyword matching as placeholder
    query_lower = query.lower()
    scored_metrics = []
    
    for metric in metrics_data:
        name = metric.get("name", "").lower()
        help_text = metric.get("help", "").lower()
        score = 0
        
        # Simple keyword matching
        for word in query_lower.split():
            if word in name:
                score += 2
            if word in help_text:
                score += 1
        
        if score > 0:
            scored_metrics.append((score, metric["name"]))
    
    # Sort by score and return top_k
    scored_metrics.sort(reverse=True, key=lambda x: x[0])
    return [m[1] for m in scored_metrics[:top_k]]


def _fallback_text_search(query: str, top_k: int) -> List[str]:
    """Fallback text search when vector store is not available."""
    # This is a placeholder - in production, this should query Prometheus
    # For now, return empty list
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
    Get candidate metrics for correlation analysis.
    In production, this should use find_relevant_metrics or a metric discovery service.
    """
    # Extract service/label from base_metric if possible
    # This is a placeholder - in production, implement proper metric discovery
    return []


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
]

