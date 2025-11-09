"""
指标选择Agent

职责：使用LLM进行智能指标选择
"""
import logging
from typing import List, Optional, Callable
from mcp_tools.config import Settings
from mcp_tools.prometheus import get_metrics_list

logger = logging.getLogger(__name__)


class MetricSelectionAgent:
    """
    指标选择Agent
    
    职责：使用LLM进行智能指标选择，调用llm_metrics的DiagnosisService
    """
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self._init_llm_service()
    
    def _init_llm_service(self):
        """初始化LLM服务"""
        try:
            import sys
            from pathlib import Path
            llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
            if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
                sys.path.insert(0, str(llm_metrics_path))
            
            from src.services import PrometheusClient, MetricCache, create_llm_client
            from src.services.diagnosis_service import DiagnosisService
            from mcp_server.config import Settings as LLMSettings
            
            # 创建Prometheus客户端和缓存
            prom = PrometheusClient(endpoint=self.settings.prometheus_endpoint)
            cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=self.settings.cache_ttl_hours)
            
            # 创建LLM客户端
            api_key = self.settings.modelscope_api_key or self.settings.siliconflow_api_key
            if not api_key:
                raise ValueError("需要提供MODELSCOPE_API_KEY或SILICONFLOW_API_KEY")
            
            base_url = self.settings.modelscope_base_url if self.settings.modelscope_api_key else self.settings.siliconflow_base_url
            model = self.settings.modelscope_model if self.settings.modelscope_api_key else self.settings.siliconflow_model
            
            llm = create_llm_client(
                provider="openai",
                api_key=api_key,
                base_url=base_url,
                model=model,
                temperature=0.7,
                max_tokens=4096,
            )
            
            self.diagnosis_service = DiagnosisService(
                prometheus_client=prom,
                llm_client=llm,
                cache=cache,
                top_k=5,
            )
            self._has_llm_service = True
            
        except Exception as e:
            logger.warning(f"无法初始化LLM服务: {e}")
            self._has_llm_service = False
    
    def select_relevant_metrics(
        self,
        question: str,
        top_k: int = 5,
        candidates: int = 200,
        label_overrides: Optional[dict] = None,
    ) -> dict:
        """
        选择相关指标
        
        1. 调用MCP工具获取指标列表（如果需要）
        2. 使用LLM进行三阶段选择
        3. 返回选中的指标
        
        Args:
            question: 用户问题/故障描述
            top_k: 返回的指标数量
            candidates: 候选指标数量
            label_overrides: 标签覆盖
            
        Returns:
            选中指标的字典
        """
        if not self._has_llm_service:
            raise RuntimeError("LLM服务未初始化，无法进行指标选择")
        
        try:
            # 使用llm_metrics的DiagnosisService进行三阶段选择
            result = self.diagnosis_service.diagnose_three_stage_selection(
                user_question=question,
                candidates=candidates,
                top_k=top_k,
            )
            
            # 转换为标准格式
            from mcp_tools.schemas import SelectedMetricItem, SelectMetricsOutput
            
            selected_items = []
            for sm in result.selected_metrics:
                selected_items.append(SelectedMetricItem(
                    metric_name=sm.metric_name,
                    reason=sm.reason,
                    query_example=sm.query_example,
                    priority=sm.priority,
                ))
            
            return SelectMetricsOutput(
                selected_metrics=selected_items,
                diagnosis_summary=result.diagnosis_summary,
                llm_model=self.diagnosis_service.llm_client.get_model_name(),
                total_metrics_count=result.total_metrics_count,
            ).dict()
            
        except (ValueError, KeyError) as e:
            error_msg = str(e)
            if "reason" in error_msg or "Failed to parse LLM response" in error_msg:
                logger.warning(f"LLM响应解析失败: {e}, 返回空选择")
                return {
                    "selected_metrics": [],
                    "diagnosis_summary": f"LLM响应解析失败: {error_msg}。请重试或检查LLM配置。",
                    "llm_model": "unknown",
                    "total_metrics_count": 0,
                }
            else:
                raise

