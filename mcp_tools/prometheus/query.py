"""
MCP工具层 - Prometheus时间序列查询

职责：纯数据访问，不包含任何智能决策逻辑
"""
from typing import Optional
from ..config import Settings
from ..schemas import QueryMetricDataInput, QueryMetricDataOutput

# 导入llm_metrics的MCP工具函数（如果可用）
try:
    import sys
    from pathlib import Path
    llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
    if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
        sys.path.insert(0, str(llm_metrics_path))
    
    from mcp_server.tools import handle_query_metric_data as llm_handle_query_metric_data
    from mcp_server.config import Settings as LLMSettings
    _USE_LLM_METRICS = True
except ImportError:
    _USE_LLM_METRICS = False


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
    
    职责：纯数据查询，不包含任何智能决策
    
    Args:
        settings: 配置对象
        query: PromQL查询语句
        start: 开始时间戳（秒）
        end: 结束时间戳（秒）
        time_description: 时间描述（自然语言，如"10月22日早上6点到8点"）
        step: 查询步长（如"15s", "1m"）
        
    Returns:
        时间序列数据字典
    """
    payload = {
        "query": query,
        "start": start,
        "end": end,
        "time_description": time_description,
        "step": step,
    }
    
    # 如果可以使用llm_metrics的MCP工具，直接调用
    if _USE_LLM_METRICS:
        try:
            llm_settings = LLMSettings(
                siliconflow_api_key=settings.siliconflow_api_key or settings.modelscope_api_key,
                siliconflow_base_url=settings.siliconflow_base_url or settings.modelscope_base_url or "https://api.siliconflow.cn/v1",
                siliconflow_model=settings.siliconflow_model or settings.modelscope_model or "Qwen/Qwen2.5-72B-Instruct",
                prometheus_endpoint=settings.prometheus_endpoint,
                cache_ttl_hours=settings.cache_ttl_hours,
            )
            return llm_handle_query_metric_data(llm_settings, payload)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"调用llm_metrics MCP工具失败: {e}")
    
    # 回退到基础实现
    from ..tools import handle_query_metric_data
    return handle_query_metric_data(settings, payload)

