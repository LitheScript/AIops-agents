"""
MCP工具层 - Prometheus指标列表查询

职责：纯数据访问，不包含任何智能决策逻辑
"""
from typing import Optional
from ..config import Settings

# 导入llm_metrics的MCP工具函数（如果可用）
try:
    import sys
    from pathlib import Path
    llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
    if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
        sys.path.insert(0, str(llm_metrics_path))
    
    from mcp_server.tools import handle_get_metrics_list as llm_handle_get_metrics_list
    from mcp_server.config import Settings as LLMSettings
    _USE_LLM_METRICS = True
except ImportError:
    _USE_LLM_METRICS = False


def get_metrics_list(
    settings: Settings,
    refresh: bool = False,
    only_active: bool = False,
    active_window: str = "10m",
    time_description: Optional[str] = None,
    at_time: Optional[float] = None,
) -> dict:
    """
    获取Prometheus指标列表
    
    职责：纯数据访问，不包含任何智能决策
    
    Args:
        settings: 配置对象
        refresh: 是否刷新缓存
        only_active: 是否只返回活跃指标
        active_window: 活跃窗口（如"10m"）
        time_description: 时间描述（自然语言）
        at_time: 指定时间戳
        
    Returns:
        指标列表字典
    """
    payload = {
        "refresh": refresh,
        "only_active": only_active,
        "active_window": active_window,
        "time_description": time_description,
        "at_time": at_time,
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
            return llm_handle_get_metrics_list(llm_settings, payload)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"调用llm_metrics MCP工具失败: {e}")
    
    # 回退到基础实现
    from ..tools import handle_get_metrics_list
    return handle_get_metrics_list(settings, payload)

