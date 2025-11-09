from __future__ import annotations

import time
import logging
from typing import Callable

from .config import Settings
from .schemas import (
    GetMetricsListInput,
    GetMetricsListOutput,
    MetricItem,
    SelectMetricsInput,
    SelectMetricsOutput,
    SelectedMetricItem,
    QueryMetricDataInput,
    QueryMetricDataOutput,
    TimeSeries,
    TimeSeriesPoint,
    DetectAnomaliesInput,
    DetectAnomaliesOutput,
    MetricAnomaly,
    AnomalyPoint,
    ListLabelValuesInput,
    ListLabelValuesOutput,
    ListActiveSeriesInput,
    ListActiveSeriesOutput,
    LabelSet,
)

# Import real services from llm_metrics
import sys
from pathlib import Path

# Add llm_metrics to path if not already there
llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

# 优先使用llm_metrics的MCP工具函数
try:
    from mcp_server.tools import (
        handle_get_metrics_list as llm_handle_get_metrics_list,
        handle_select_metrics as llm_handle_select_metrics,
        handle_query_metric_data as llm_handle_query_metric_data,
        handle_detect_anomalies as llm_handle_detect_anomalies,
    )
    from mcp_server.config import Settings as LLMSettings
    from src.services import PrometheusClient, MetricCache, create_llm_client
    from src.services.diagnosis_service import DiagnosisService
    _USE_LLM_METRICS_MCP = True
    _USE_REAL_SERVICES = True
except ImportError as e:
    import logging
    logger_temp = logging.getLogger(__name__)
    logger_temp.warning(f"无法导入llm_metrics MCP工具: {e}")
    _USE_LLM_METRICS_MCP = False
    try:
        from src.services import PrometheusClient, MetricCache, create_llm_client
        from src.services.diagnosis_service import DiagnosisService
        _USE_REAL_SERVICES = True
    except ImportError:
        # Fallback to placeholders if llm_metrics not available
        _USE_REAL_SERVICES = False
        
        class PrometheusClient: # Placeholder
            def __init__(self, endpoint: str):
                pass
            def fetch_all_metrics(self):
                return []
            def get_active_metric_names(self, window, at_time):
                return []
            def query_range(self, query, start, end, step):
                return {}

        class MetricCache: # Placeholder
            def __init__(self, cache_file: str, ttl_hours: int):
                pass
            def invalidate(self):
                pass
            def get(self):
                return None
            def set(self, metrics_list):
                pass

        def create_llm_client(provider, api_key, base_url, model, temperature, max_tokens):
            pass

        class DiagnosisService: # Placeholder
            def __init__(self, prometheus_client, llm_client, cache, top_k):
                pass
            def diagnose_three_stage_selection(self, user_question, candidates, top_k):
                return {"selected_metrics": [], "diagnosis_summary": "", "total_metrics_count": 0}

import logging
from datetime import datetime
from .time_parser import parse_time_description
from .rate_limiter import TokenBucket


_rate_limiter = TokenBucket(rate_per_sec=3.0, capacity=6)
logger = logging.getLogger(__name__)


def handle_get_metrics_list(settings: Settings, payload: dict) -> dict:
    params = GetMetricsListInput(**(payload or {}))

    cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=settings.cache_ttl_hours)
    client = PrometheusClient(endpoint=settings.prometheus_endpoint)

    metrics_list = None
    source = "cache"

    if params.refresh:
        cache.invalidate()

    metrics_list = cache.get()
    if metrics_list is None:
        metrics_list = client.fetch_all_metrics()
        cache.set(metrics_list)
        source = "prometheus"

    # 可选：仅返回最近窗口内（或指定时刻）活跃的指标
    if params.only_active:
        # 解析评估时刻
        at_time = None
        if params.at_time is not None:
            at_time = float(params.at_time)
        elif params.time_description:
            try:
                # from src.utils.time_parser import parse_time_description # REMOVE THIS
                start_ts, end_ts = parse_time_description(params.time_description, tz_name="Asia/Shanghai")
                # 使用窗口中点作为评估时刻
                at_time = (start_ts + end_ts) / 2.0
            except Exception:
                at_time = None

        active_names = client.get_active_metric_names(params.active_window or "10m", at_time)
        metrics_list = [m for m in metrics_list if m.name in active_names]

    out = GetMetricsListOutput(
        metrics=[
            MetricItem(name=m.name, help=m.help, type=m.type.value, unit=m.unit)
            for m in metrics_list
        ],
        source=source,
        count=len(metrics_list),
    )
    return out.dict()


def _apply_label_overrides(promql: str | None, overrides: dict[str, str] | None) -> str | None:
    if not promql or not overrides:
        return promql
    # naive injection: convert {label="value"} if exists, otherwise add
    # For safety, just append label matchers if not present
    parts = promql.split("{")
    if len(parts) == 1:
        # no selectors, add one
        labels = ",".join([f'{k}="{v}"' for k, v in overrides.items()])
        return promql.replace(")", f"{{{labels}}})", 1) if ")" in promql else f"{promql}{{{labels}}}"
    head, rest = parts[0], "{".join(parts[1:])
    inside, *tail = rest.split("}")
    existing = inside.strip()
    for k, v in overrides.items():
        if f"{k}=" not in existing:
            existing += f",{k}=\"{v}\""
    rebuilt = head + "{" + existing + "}" + "}".join(tail)
    return rebuilt


def handle_select_metrics(settings: Settings, payload: dict, get_credential: Callable[[str], str | None] | None) -> dict:
    """
    指标选择处理函数（已弃用，建议使用 agents.metric_selection.MetricSelectionAgent）
    
    为了保持向后兼容性，此函数仍然可用，但内部会委托给 MetricSelectionAgent。
    """
    import warnings
    warnings.warn(
        "handle_select_metrics 已弃用，请使用 agents.metric_selection.MetricSelectionAgent",
        DeprecationWarning,
        stacklevel=2
    )
    
    # 优先使用新的Agent架构
    try:
        from agents.metric_selection import MetricSelectionAgent
        agent = MetricSelectionAgent(settings)
        params = SelectMetricsInput(**(payload or {}))
        result = agent.select_relevant_metrics(
            question=params.question,
            top_k=params.top_k,
            candidates=params.candidates,
            label_overrides=params.label_overrides,
        )
        return result
    except Exception as e:
        logger.warning(f"使用MetricSelectionAgent失败，回退到旧实现: {e}")
    
    # 如果可以使用llm_metrics的MCP工具，直接调用
    if _USE_LLM_METRICS_MCP:
        try:
            # 将我们的Settings转换为llm_metrics的Settings
            llm_settings = LLMSettings(
                siliconflow_api_key=settings.siliconflow_api_key or settings.modelscope_api_key,
                siliconflow_base_url=settings.siliconflow_base_url or settings.modelscope_base_url or "https://api.siliconflow.cn/v1",
                siliconflow_model=settings.siliconflow_model or settings.modelscope_model or "Qwen/Qwen2.5-72B-Instruct",
                prometheus_endpoint=settings.prometheus_endpoint,
                cache_ttl_hours=settings.cache_ttl_hours,
            )
            return llm_handle_select_metrics(llm_settings, payload, get_credential)
        except Exception as e:
            logger.warning(f"调用llm_metrics MCP工具失败，使用本地实现: {e}")
    
    # 回退到本地实现
    if not _rate_limiter.consume():
        raise RuntimeError("rate_limited: please retry later")

    params = SelectMetricsInput(**(payload or {}))

    api_key = None
    if get_credential:
        api_key = get_credential("MODELSCOPE_API_KEY") or get_credential("SILICONFLOW_API_KEY") or get_credential("OPENAI_API_KEY")
    api_key = api_key or settings.modelscope_api_key or settings.siliconflow_api_key
    if not api_key:
        raise RuntimeError("missing_api_key: MODELSCOPE_API_KEY/SILICONFLOW_API_KEY/OPENAI_API_KEY not provided")

    prom = PrometheusClient(endpoint=settings.prometheus_endpoint)
    cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=settings.cache_ttl_hours)
    
    # Determine provider and base_url
    if settings.modelscope_api_key or (get_credential and get_credential("MODELSCOPE_API_KEY")):
        provider = "modelscope"
        base_url = settings.modelscope_base_url
        model = settings.modelscope_model
    else:
        provider = "siliconflow"
        base_url = settings.siliconflow_base_url
        model = settings.siliconflow_model
    
    llm = create_llm_client(
        provider="openai",  # ModelScope uses OpenAI-compatible API
        api_key=api_key,
        base_url=base_url,
        model=model,
        temperature=0.7,
        max_tokens=4096,
    )

    service = DiagnosisService(
        prometheus_client=prom,
        llm_client=llm,
        cache=cache,
        top_k=params.top_k,
    )

    try:
        result = service.diagnose_three_stage_selection(
            user_question=params.question,
            candidates=params.candidates,
            top_k=params.top_k,
        )
    except (ValueError, KeyError) as e:
        # Handle LLM response parsing errors gracefully
        error_msg = str(e)
        if "reason" in error_msg or "Failed to parse LLM response" in error_msg:
            # Fallback: return empty selection with error message
            logger.warning(f"LLM response parsing failed: {e}, returning empty selection")
            # Create a mock result object with empty metrics
            class MockResult:
                def __init__(self):
                    self.selected_metrics = []
                    self.diagnosis_summary = f"LLM响应解析失败: {error_msg}。请重试或检查LLM配置。"
                    self.total_metrics_count = 0
            
            result = MockResult()
        else:
            raise

    # apply label overrides to PromQL examples
    out_items: list[SelectedMetricItem] = []
    for sm in result.selected_metrics:
        out_items.append(
            SelectedMetricItem(
                metric_name=sm.metric_name,
                reason=sm.reason,
                query_example=_apply_label_overrides(sm.query_example, params.label_overrides),
                priority=sm.priority,
            )
        )

    out = SelectMetricsOutput(
        selected_metrics=out_items,
        diagnosis_summary=result.diagnosis_summary,
        llm_model=llm.get_model_name(),
        total_metrics_count=result.total_metrics_count,
    )
    return out.dict()


def handle_query_metric_data(settings: Settings, payload: dict) -> dict:
    """
    查询指定时间段的指标数据
    
    Args:
        settings: 配置对象
        payload: 包含 query, start, end, step, time_description 的字典
        
    Returns:
        查询结果字典
    """
    # 如果可以使用llm_metrics的MCP工具，直接调用
    if _USE_LLM_METRICS_MCP:
        try:
            # 将我们的Settings转换为llm_metrics的Settings
            llm_settings = LLMSettings(
                siliconflow_api_key=settings.siliconflow_api_key or settings.modelscope_api_key,
                siliconflow_base_url=settings.siliconflow_base_url or settings.modelscope_base_url or "https://api.siliconflow.cn/v1",
                siliconflow_model=settings.siliconflow_model or settings.modelscope_model or "Qwen/Qwen2.5-72B-Instruct",
                prometheus_endpoint=settings.prometheus_endpoint,
                cache_ttl_hours=settings.cache_ttl_hours,
            )
            return llm_handle_query_metric_data(llm_settings, payload)
        except Exception as e:
            logger.warning(f"调用llm_metrics MCP工具失败，使用本地实现: {e}")
    
    # 回退到本地实现
    params = QueryMetricDataInput(**(payload or {}))
    
    # 解析时间范围 - 如果提供了time_description，使用LLM解析
    start_time = params.start
    end_time = params.end
    
    if params.time_description:
        # 尝试使用LLM解析时间描述
        api_key = settings.modelscope_api_key or settings.siliconflow_api_key
        llm_client = None
        if api_key:
            try:
                llm_client = create_llm_client(
                    provider="openai",
                    api_key=api_key,
                    base_url=settings.modelscope_base_url if settings.modelscope_api_key else settings.siliconflow_base_url,
                    model=settings.modelscope_model if settings.modelscope_api_key else settings.siliconflow_model,
                    temperature=0.1,
                    max_tokens=200,
                )
            except Exception as e:
                logger.warning(f"创建LLM客户端失败，使用正则表达式解析时间: {e}")
        
        start_time, end_time = parse_time_description(params.time_description, tz_name="Asia/Shanghai", llm_client=llm_client)
    
    if start_time is None or end_time is None:
        raise ValueError("必须提供 start/end 时间戳或 time_description 时间描述")
    
    client = PrometheusClient(endpoint=settings.prometheus_endpoint)
    
    # 添加调试信息
    logger.info(f"查询指标数据: query={params.query}, start={start_time}, end={end_time}, step={params.step}")
    logger.info(f"时间范围: {datetime.fromtimestamp(start_time).strftime('%Y-%m-%d %H:%M:%S')} 到 {datetime.fromtimestamp(end_time).strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 调用 Prometheus query_range API
    result = client.query_range(
        query=params.query,
        start=start_time,
        end=end_time,
        step=params.step,
    )
    
    # 添加调试信息
    logger.debug(f"查询结果: status={result.get('status')}, resultType={result.get('data', {}).get('resultType')}")
    
    # 转换数据格式
    data = result.get("data", {})
    result_type = data.get("resultType", "matrix")
    raw_result = data.get("result", [])
    
    logger.info(f"查询返回 {len(raw_result)} 个时间序列")
    
    # 转换时间序列数据
    time_series_list = []
    for series in raw_result:
        metric = series.get("metric", {})
        raw_values = series.get("values", [])
        
        # 转换 [timestamp, value] 对
        values = [
            TimeSeriesPoint(timestamp=float(ts), value=str(val))
            for ts, val in raw_values
        ]
        
        time_series_list.append(
            TimeSeries(
                metric=metric,
                values=values,
            )
        )
    
    out = QueryMetricDataOutput(
        status=result.get("status", "success"),
        resultType=result_type,
        result=time_series_list,
        query=params.query,
        start_time=start_time,
        end_time=end_time,
        step=params.step,
    )
    return out.dict()



def _robust_mad_scores(values: list[float], window: int = 30) -> list[float]:
    if not values:
        return []
    n = len(values)
    scores = [0.0] * n
    eps = 1e-9
    for i in range(n):
        start = max(0, i - window)
        end = i  # past-only window
        segment = values[start:end] if end > start else values[:1]
        med = sorted(segment)[len(segment)//2]
        abs_dev = [abs(v - med) for v in segment]
        mad = sorted(abs_dev)[len(abs_dev)//2] if abs_dev else 0.0
        denom = max(1.4826 * mad, eps)
        scores[i] = abs(values[i] - med) / denom
    return scores


def handle_detect_anomalies(settings: Settings, payload: dict) -> dict:
    """
    异常检测处理函数（已弃用，建议使用 agents.anomaly_detection.AnomalyDetectionAgent）
    
    为了保持向后兼容性，此函数仍然可用，但内部会委托给 AnomalyDetectionAgent。
    """
    import warnings
    warnings.warn(
        "handle_detect_anomalies 已弃用，请使用 agents.anomaly_detection.AnomalyDetectionAgent",
        DeprecationWarning,
        stacklevel=2
    )
    
    params = DetectAnomaliesInput(**(payload or {}))
    
    # 优先使用新的Agent架构
    try:
        from agents.anomaly_detection import AnomalyDetectionAgent
        agent = AnomalyDetectionAgent(settings)
        result = agent.detect_anomalies(
            question=params.question,
            top_k=params.top_k,
            candidates=params.candidates,
            time_description=params.time_description,
            start=params.start,
            end=params.end,
            step=params.step,
            detector_method="mad",  # 默认使用MAD算法
            detector_params={},
        )
        return result
    except Exception as e:
        logger.warning(f"使用AnomalyDetectionAgent失败，回退到旧实现: {e}")
    
    # 如果可以使用llm_metrics的MCP工具，直接调用
    if _USE_LLM_METRICS_MCP:
        try:
            # 将我们的Settings转换为llm_metrics的Settings
            llm_settings = LLMSettings(
                siliconflow_api_key=settings.siliconflow_api_key or settings.modelscope_api_key,
                siliconflow_base_url=settings.siliconflow_base_url or settings.modelscope_base_url or "https://api.siliconflow.cn/v1",
                siliconflow_model=settings.siliconflow_model or settings.modelscope_model or "Qwen/Qwen2.5-72B-Instruct",
                prometheus_endpoint=settings.prometheus_endpoint,
                cache_ttl_hours=settings.cache_ttl_hours,
            )
            return llm_handle_detect_anomalies(llm_settings, payload)
        except Exception as e:
            logger.warning(f"调用llm_metrics MCP工具失败，使用本地实现: {e}")
    
    # 回退到本地实现

    # 1) Select metrics via three-stage pipeline
    select_payload = {
        "question": params.question,
        "top_k": params.top_k,
        "candidates": params.candidates,
        "label_overrides": None,
    }
    select_result = handle_select_metrics(settings, select_payload, None)
    selected = select_result["selected_metrics"]

    # 2) Resolve time window - 优先从question中提取时间，否则使用提供的参数
    start_time = params.start
    end_time = params.end
    
    # 如果提供了time_description，优先使用（使用LLM解析）
    if params.time_description:
        # 创建LLM客户端用于时间解析
        api_key = settings.modelscope_api_key or settings.siliconflow_api_key
        llm_client = None
        if api_key:
            try:
                llm_client = create_llm_client(
                    provider="openai",
                    api_key=api_key,
                    base_url=settings.modelscope_base_url if settings.modelscope_api_key else settings.siliconflow_base_url,
                    model=settings.modelscope_model if settings.modelscope_api_key else settings.siliconflow_model,
                    temperature=0.1,  # 低温度确保准确性
                    max_tokens=200,
                )
            except Exception as e:
                logger.warning(f"创建LLM客户端失败，使用正则表达式解析时间: {e}")
        
        start_time, end_time = parse_time_description(params.time_description, tz_name="Asia/Shanghai", llm_client=llm_client)
    # 如果没有提供时间参数，尝试从question中提取（使用LLM）
    elif start_time is None or end_time is None:
        from .time_parser import extract_time_from_description
        
        # 创建LLM客户端用于时间解析
        api_key = settings.modelscope_api_key or settings.siliconflow_api_key
        if api_key:
            try:
                llm_client = create_llm_client(
                    provider="openai",
                    api_key=api_key,
                    base_url=settings.modelscope_base_url if settings.modelscope_api_key else settings.siliconflow_base_url,
                    model=settings.modelscope_model if settings.modelscope_api_key else settings.siliconflow_model,
                    temperature=0.1,  # 低温度确保准确性
                    max_tokens=200,
                )
                extracted_time = extract_time_from_description(params.question, tz_name="Asia/Shanghai", llm_client=llm_client)
            except Exception as e:
                logger.warning(f"LLM时间提取失败，使用正则表达式: {e}")
                extracted_time = extract_time_from_description(params.question, tz_name="Asia/Shanghai", llm_client=None)
        else:
            extracted_time = extract_time_from_description(params.question, tz_name="Asia/Shanghai", llm_client=None)
        
        if extracted_time:
            start_time, end_time = extracted_time
            logger.info(f"从问题描述中提取时间范围: {start_time} 到 {end_time}")
    
    if start_time is None or end_time is None:
        raise ValueError("必须提供 start/end、time_description 或在question中包含时间信息")

    prom = PrometheusClient(endpoint=settings.prometheus_endpoint)
    
    # 获取所有指标用于修正PromQL
    cache = MetricCache(cache_file=".metric_cache.json", ttl_hours=settings.cache_ttl_hours)
    all_metrics = cache.get()
    if all_metrics is None:
        all_metrics = prom.fetch_all_metrics()
        cache.set(all_metrics)
    
    # 导入llm_metrics中的PromQL修正方法
    try:
        from src.services.diagnosis_service import DiagnosisService
        fix_promql = DiagnosisService._fix_promql_metric_names
        match_metric = DiagnosisService._match_metric_name
    except ImportError:
        fix_promql = None
        match_metric = None
        logger.warning("无法导入PromQL修正方法，将使用基础查询逻辑")

    items: list[MetricAnomaly] = []
    for sm in selected:
        metric_name = sm.get("metric_name")
        query_example = sm.get("query_example")
        
        # 构建PromQL查询
        if query_example:
            promql = query_example
            # 使用llm_metrics的方法修正PromQL中的指标名称
            if fix_promql and all_metrics:
                try:
                    promql = fix_promql(promql, all_metrics)
                    logger.debug(f"  修正后的PromQL: {promql}")
                except Exception as e:
                    logger.warning(f"  PromQL修正失败: {e}")
        else:
            # 如果没有query_example，先尝试匹配指标名称
            if match_metric and all_metrics:
                matched_name = match_metric(metric_name, all_metrics)
                if matched_name:
                    metric_name = matched_name
                    logger.info(f"  匹配到指标: {matched_name}")
            
            # 检查metric_name是否已经是有效的PromQL
            if any(op in metric_name for op in ['(', ')', '[', ']', '{', '}', '+', '-', '*', '/', '=']):
                promql = metric_name
            else:
                # 使用__name__标签选择器
                promql = f'{{__name__="{metric_name}"}}'
        
        logger.info(f"查询指标: {metric_name}")
        logger.info(f"  PromQL: {promql}")
        logger.info(f"  时间范围: {datetime.fromtimestamp(start_time).strftime('%Y-%m-%d %H:%M:%S')} 到 {datetime.fromtimestamp(end_time).strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 尝试查询
        data = prom.query_range(query=promql, start=start_time, end=end_time, step=params.step)
        series = data.get("data", {}).get("result", [])
        
        # 如果没有数据，尝试其他PromQL格式
        if not series and not query_example:
            # 尝试直接使用指标名称（不带标签）
            logger.warning(f"  查询无数据，尝试直接使用指标名称: {metric_name}")
            try:
                data = prom.query_range(query=metric_name, start=start_time, end=end_time, step=params.step)
                series = data.get("data", {}).get("result", [])
                if series:
                    promql = metric_name
                    logger.info(f"  ✅ 使用直接指标名称成功")
            except Exception as e:
                logger.debug(f"  直接指标名称查询失败: {e}")
        
        if not series:
            logger.warning(f"  ❌ 指标 {metric_name} 在指定时间范围内无数据")
            items.append(MetricAnomaly(metric_name=metric_name, query=promql, anomalies=[], summary=f"no data (query: {promql})").dict())
            continue
        # Merge series by summing values if multiple time series
        # Align by index (Prometheus ensures uniform step)
        merged_values: list[float] = []
        timestamps: list[float] = []
        for idx, point in enumerate(series[0].get("values", [])):
            ts = float(point[0])
            sum_val = 0.0
            for s in series:
                v = s.get("values", [])[idx][1]
                try:
                    sum_val += float(v) if v not in ("NaN", "Inf", "-Inf") else 0.0
                except Exception:
                    sum_val += 0.0
            merged_values.append(sum_val)
            timestamps.append(ts)

        # 打印调试信息
        logger.info(f"指标 {metric_name}: 找到 {len(series)} 个时间序列，共 {len(merged_values)} 个数据点")
        
        scores = _robust_mad_scores(merged_values, window=30)
        # Flag anomalies with score > 3.5
        anomalies: list[AnomalyPoint] = []
        for ts, val, sc in zip(timestamps, merged_values, scores):
            if sc > 3.5:
                anomalies.append(AnomalyPoint(timestamp=ts, value=str(val), score=sc))

        summary = f"points={len(merged_values)}, anomalies={len(anomalies)}, threshold=3.5"
        items.append(MetricAnomaly(metric_name=metric_name, query=promql, anomalies=anomalies, summary=summary).dict())

    out = DetectAnomaliesOutput(items=items)
    return out.dict()


def handle_list_label_values(settings: Settings, payload: dict) -> dict:
    params = ListLabelValuesInput(**(payload or {}))
    # Resolve time window
    start_time = params.start
    end_time = params.end
    if params.time_description and (start_time is None or end_time is None):
        # from src.utils.time_parser import parse_time_description # REMOVE THIS
        start_time, end_time = parse_time_description(params.time_description, tz_name="Asia/Shanghai")
    if start_time is None or end_time is None:
        # fallback: last 10 minutes
        import time as _t
        end_time = _t.time()
        start_time = end_time - 600

    client = PrometheusClient(endpoint=settings.prometheus_endpoint)
    data = client.query_range(query=params.metric, start=start_time, end=end_time, step=params.step)
    series = data.get("data", {}).get("result", [])
    values: set[str] = set()
    for s in series:
        metric_labels = s.get("metric", {})
        if params.label in metric_labels:
            values.add(metric_labels[params.label])
    out = ListLabelValuesOutput(metric=params.metric, label=params.label, values=sorted(values))
    return out.dict()


def handle_list_active_series(settings: Settings, payload: dict) -> dict:
    params = ListActiveSeriesInput(**(payload or {}))
    # Resolve time window
    start_time = params.start
    end_time = params.end
    if params.time_description and (start_time is None or end_time is None):
        # from src.utils.time_parser import parse_time_description # REMOVE THIS
        start_time, end_time = parse_time_description(params.time_description, tz_name="Asia/Shanghai")
    if start_time is None or end_time is None:
        raise ValueError("必须提供 start/end 或 time_description")

    client = PrometheusClient(endpoint=settings.prometheus_endpoint)
    data = client.query_range(query=params.metric, start=start_time, end=end_time, step=params.step)
    series = data.get("data", {}).get("result", [])
    uniq: set[tuple[tuple[str,str], ...]] = set()
    out_series: list[LabelSet] = []
    for s in series:
        labels: dict[str, str] = dict(s.get("metric", {}))
        # Optionally reduce to group_by keys
        if params.group_by:
            labels = {k: v for k, v in labels.items() if k in params.group_by}
        key = tuple(sorted(labels.items()))
        if key not in uniq:
            uniq.add(key)
            out_series.append(LabelSet(labels=labels))
    out = ListActiveSeriesOutput(metric=params.metric, series=out_series)
    return out.dict()
