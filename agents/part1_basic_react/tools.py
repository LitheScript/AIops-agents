"""Part 1: LangChain tool wrappers for existing MCP tools."""
from langchain.tools import tool
from typing import List, Dict, Any, Optional
from .config import Settings
from .tools import (
    handle_get_metrics_list,
    handle_list_label_values,
    handle_list_active_series,
)


# Global settings instance (will be initialized by agent)
_settings: Optional[Settings] = None


def initialize_tools(settings: Settings):
    """Initialize tools with settings."""
    global _settings
    _settings = settings


@tool
def get_prometheus_metrics_list(
    refresh: bool = False,
    only_active: bool = False,
    active_window: str = "10m",
    time_description: Optional[str] = None
) -> List[str]:
    """
    检索所有可用的 Prometheus 指标名称的完整列表。
    当需要探索哪些指标可用时，在早期诊断阶段使用此工具。
    
    Args:
        refresh: 是否强制刷新缓存
        only_active: 是否只返回活跃指标
        active_window: 活跃窗口（如 "10m"）
        time_description: 自然语言时间描述（如 "10分钟前"）
    
    Returns:
        指标名称列表
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_tools() first.")
    
    payload = {
        "refresh": refresh,
        "only_active": only_active,
        "active_window": active_window,
        "time_description": time_description,
    }
    result = handle_get_metrics_list(_settings, payload)
    return [m["name"] for m in result["metrics"]]


@tool
def select_topk_and_event_related_metrics(
    event_description: str,
    top_k: int = 10,
    candidates: int = 200,
    label_overrides: Optional[Dict[str, str]] = None
) -> List[Dict[str, Any]]:
    """
    根据事件描述（自然语言）和 'top_k' 参数，选择最相关的指标列表。
    这是一个复杂工具，使用LLM进行三阶段筛选。
    
    Args:
        event_description: 事件的自然语言描述
        top_k: 返回的指标数量
        candidates: 候选指标数量
        label_overrides: 标签覆盖（用于过滤特定服务/实例）
    
    Returns:
        选中的指标列表，每个包含 metric_name, reason, query_example, priority
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_tools() first.")
    
    # 使用新的Agent架构
    try:
        from agents.metric_selection import MetricSelectionAgent
        agent = MetricSelectionAgent(_settings)
        result = agent.select_relevant_metrics(
            question=event_description,
            top_k=top_k,
            candidates=candidates,
            label_overrides=label_overrides,
        )
        return result.get("selected_metrics", [])
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"使用MetricSelectionAgent失败: {e}")
        raise RuntimeError(f"指标选择失败: {e}") from e


@tool
def get_prometheus_timeseries_data(
    metric_name: str,
    start_time_iso: Optional[str] = None,
    end_time_iso: Optional[str] = None,
    time_description: Optional[str] = None,
    step: str = "15s"
) -> Dict[str, Any]:
    """
    在特定时间范围内，为 *单个* Prometheus 指标获取原始时间序列数据。
    仅在确定了要深入研究的特定指标后使用。
    
    Args:
        metric_name: 完整的Prometheus查询字符串 (例如 'cpu_usage{service="api"}')
        start_time_iso: ISO 8601 格式的开始时间 (例如 '2024-10-27T10:00:00Z')
        end_time_iso: ISO 8601 格式的结束时间 (例如 '2024-10-27T10:15:00Z')
        time_description: 自然语言时间描述（如 "10分钟前"），如果提供则优先使用
        step: 查询步长（如 "15s", "1m"）
    
    Returns:
        时间序列数据字典，包含 status, resultType, result 等字段
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_tools() first.")
    
    # Convert ISO strings to timestamps if provided
    start = None
    end = None
    if start_time_iso:
        from datetime import datetime
        start = datetime.fromisoformat(start_time_iso.replace('Z', '+00:00')).timestamp()
    if end_time_iso:
        from datetime import datetime
        end = datetime.fromisoformat(end_time_iso.replace('Z', '+00:00')).timestamp()
    
    # 使用MCP工具层查询数据
    from mcp_tools.prometheus.query import query_metric_data
    
    # 构建PromQL查询
    promql = metric_name
    if '{' not in promql:
        promql = f'{{__name__="{metric_name}"}}'
    
    result = query_metric_data(
        settings=_settings,
        query=promql,
        start=start,
        end=end,
        time_description=time_description,
        step=step,
    )
    return result


@tool
def detect_anomalies_in_metrics(
    question: str,
    top_k: int = 10,
    time_description: Optional[str] = None,
    start: Optional[float] = None,
    end: Optional[float] = None,
    step: str = "60s",
    detector_method: str = "mad",
) -> List[Dict[str, Any]]:
    """
    接受一个指标列表或问题描述，并返回在给定时间范围内哪些指标表现出异常行为。
    使用传统时序异常检测算法（MAD、Z-Score等）检测异常，不使用LLM。
    
    Args:
        question: 问题描述，用于选择相关指标
        top_k: 要检测的指标数量
        time_description: 自然语言时间描述
        start: 开始时间戳
        end: 结束时间戳
        step: 查询步长
        detector_method: 异常检测算法（"mad", "zscore", "isolation_forest", "dbscan", "lstm"）
    
    Returns:
        异常检测结果列表，每个包含 metric_name, query, anomalies, summary
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_tools() first.")
    
    # 使用新的Agent架构
    try:
        from agents.anomaly_detection import AnomalyDetectionAgent
        agent = AnomalyDetectionAgent(_settings)
        result = agent.detect_anomalies(
            question=question,
            top_k=top_k,
            time_description=time_description,
            start=start,
            end=end,
            step=step,
            detector_method=detector_method,
            detector_params={},
        )
        return result.get("items", [])
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"使用AnomalyDetectionAgent失败: {e}")
        raise RuntimeError(f"异常检测失败: {e}") from e


@tool
def list_label_values(
    metric: str,
    label: str,
    time_description: Optional[str] = None,
    step: str = "60s"
) -> List[str]:
    """
    列出指定指标在时间窗口内的特定标签的所有可能值。
    
    Args:
        metric: 指标名称
        label: 标签名称（如 "service", "instance"）
        time_description: 自然语言时间描述
        step: 查询步长
    
    Returns:
        标签值列表
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_tools() first.")
    
    payload = {
        "metric": metric,
        "label": label,
        "time_description": time_description,
        "step": step,
    }
    result = handle_list_label_values(_settings, payload)
    return result["values"]


@tool
def list_active_series(
    metric: str,
    time_description: Optional[str] = None,
    group_by: Optional[List[str]] = None,
    step: str = "60s"
) -> List[Dict[str, str]]:
    """
    列出指定指标在时间窗口内的所有活跃时间序列（标签组合）。
    
    Args:
        metric: 指标名称
        time_description: 自然语言时间描述
        group_by: 可选，只返回这些标签
        step: 查询步长
    
    Returns:
        标签集合列表，每个是一个字典
    """
    if _settings is None:
        raise RuntimeError("Tools not initialized. Call initialize_tools() first.")
    
    payload = {
        "metric": metric,
        "time_description": time_description,
        "group_by": group_by,
        "step": step,
    }
    result = handle_list_active_series(_settings, payload)
    return [s["labels"] for s in result["series"]]


# Export all tools
__all__ = [
    "initialize_tools",
    "get_prometheus_metrics_list",
    "select_topk_and_event_related_metrics",
    "get_prometheus_timeseries_data",
    "detect_anomalies_in_metrics",
    "list_label_values",
    "list_active_series",
]

