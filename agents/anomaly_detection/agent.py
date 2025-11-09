"""
异常检测Agent

职责：检测指标异常，使用传统时序异常检测算法
"""
import logging
from typing import List, Optional
from mcp_tools.config import Settings
from mcp_tools.prometheus.query import query_metric_data
from agents.metric_selection.agent import MetricSelectionAgent
from mcp_tools.schemas import DetectAnomaliesInput, DetectAnomaliesOutput, MetricAnomaly, AnomalyPoint
from mcp_tools.time_parser import extract_time_from_description, parse_time_description
from datetime import datetime
from .detectors import detect_anomalies, DETECTORS

logger = logging.getLogger(__name__)


class AnomalyDetectionAgent:
    """
    异常检测Agent
    
    职责：检测指标异常
    """
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.metric_selection_agent = MetricSelectionAgent(settings)
    
    def detect_anomalies(
        self,
        question: str,
        top_k: int = 10,
        candidates: int = 200,
        time_description: Optional[str] = None,
        start: Optional[float] = None,
        end: Optional[float] = None,
        step: str = "60s",
        detector_method: str = "mad",
        detector_params: Optional[dict] = None,
    ) -> dict:
        """
        检测异常
        
        1. 调用指标选择Agent选择指标
        2. 调用MCP工具查询数据
        3. 应用传统时序异常检测算法
        
        Args:
            question: 用户问题/故障描述（可能包含时间信息）
            top_k: 检测的指标数量
            candidates: 候选指标数量
            time_description: 时间描述（自然语言）
            start: 开始时间戳
            end: 结束时间戳
            step: 查询步长
            detector_method: 异常检测算法（"mad", "isolation_forest", "zscore", "dbscan", "lstm"）
            detector_params: 检测算法特定参数
            
        Returns:
            异常检测结果字典
        """
        if detector_method not in DETECTORS:
            logger.warning(f"未知的检测方法: {detector_method}，使用MAD")
            detector_method = "mad"
        
        if detector_params is None:
            detector_params = {}
        
        # 1. 选择指标
        select_result = self.metric_selection_agent.select_relevant_metrics(
            question=question,
            top_k=top_k,
            candidates=candidates,
        )
        selected = select_result.get("selected_metrics", [])
        
        # 2. 解析时间范围
        if time_description:
            # 尝试使用LLM解析时间描述
            api_key = self.settings.modelscope_api_key or self.settings.siliconflow_api_key
            llm_client = None
            if api_key:
                try:
                    import sys
                    from pathlib import Path
                    llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
                    if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
                        sys.path.insert(0, str(llm_metrics_path))
                    
                    from src.services import create_llm_client
                    llm_client = create_llm_client(
                        provider="openai",
                        api_key=api_key,
                        base_url=self.settings.modelscope_base_url if self.settings.modelscope_api_key else self.settings.siliconflow_base_url,
                        model=self.settings.modelscope_model if self.settings.modelscope_api_key else self.settings.siliconflow_model,
                        temperature=0.1,
                        max_tokens=200,
                    )
                except Exception as e:
                    logger.warning(f"创建LLM客户端失败，使用正则表达式解析时间: {e}")
            
            start, end = parse_time_description(time_description, tz_name="Asia/Shanghai", llm_client=llm_client)
        elif start is None or end is None:
            # 尝试从question中提取时间
            extracted_time = extract_time_from_description(question, tz_name="Asia/Shanghai")
            if extracted_time:
                start, end = extracted_time
                logger.info(f"从问题描述中提取时间范围: {start} 到 {end}")
        
        if start is None or end is None:
            raise ValueError("必须提供 start/end、time_description 或在question中包含时间信息")
        
        # 3. 查询数据并检测异常
        items: List[dict] = []
        for sm in selected:
            metric_name = sm.get("metric_name")
            query_example = sm.get("query_example")
            
            # 构建PromQL查询
            promql = query_example or metric_name
            
            logger.info(f"查询指标: {metric_name}")
            logger.info(f"  PromQL: {promql}")
            logger.info(f"  检测算法: {detector_method}")
            logger.info(f"  时间范围: {datetime.fromtimestamp(start).strftime('%Y-%m-%d %H:%M:%S')} 到 {datetime.fromtimestamp(end).strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 查询数据
            data_result = query_metric_data(
                self.settings,
                query=promql,
                start=start,
                end=end,
                step=step,
            )
            
            series = data_result.get("result", [])
            if not series:
                logger.warning(f"  ❌ 指标 {metric_name} 在指定时间范围内无数据")
                items.append(MetricAnomaly(
                    metric_name=metric_name,
                    query=promql,
                    anomalies=[],
                    summary=f"no data (query: {promql})"
                ).dict())
                continue
            
            # 合并多个时间序列
            merged_values: List[float] = []
            timestamps: List[float] = []
            
            # 获取第一个序列的长度作为参考
            first_series_values = series[0].get("values", [])
            for idx in range(len(first_series_values)):
                point = first_series_values[idx]
                # 处理字典格式或对象格式的数据点
                if isinstance(point, dict):
                    ts = float(point.get("timestamp", 0))
                else:
                    ts = float(point.timestamp)
                sum_val = 0.0
                
                for s in series:
                    s_values = s.get("values", [])
                    if idx < len(s_values):
                        val_point = s_values[idx]
                        # 处理字典格式或对象格式的数据点
                        if isinstance(val_point, dict):
                            val = val_point.get("value", "0")
                        else:
                            val = val_point.value
                        try:
                            sum_val += float(val) if val not in ("NaN", "Inf", "-Inf") else 0.0
                        except Exception:
                            sum_val += 0.0
                
                merged_values.append(sum_val)
                timestamps.append(ts)
            
            logger.info(f"指标 {metric_name}: 找到 {len(series)} 个时间序列，共 {len(merged_values)} 个数据点")
            
            # 使用传统异常检测算法检测异常
            anomaly_points = detect_anomalies(
                values=merged_values,
                timestamps=timestamps,
                method=detector_method,
                **detector_params
            )
            
            # 转换为AnomalyPoint格式
            anomalies: List[dict] = []
            for ts, val, score in anomaly_points:
                anomalies.append(AnomalyPoint(
                    timestamp=ts,
                    value=str(val),
                    score=float(score)
                ).dict())
            
            summary = f"points={len(merged_values)}, anomalies={len(anomalies)}, method={detector_method}"
            
            items.append(MetricAnomaly(
                metric_name=metric_name,
                query=promql,
                anomalies=anomalies,
                summary=summary
            ).dict())
        
        return DetectAnomaliesOutput(items=items).dict()

