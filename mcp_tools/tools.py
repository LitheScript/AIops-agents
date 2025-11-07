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
llm_metrics_path = Path(__file__).parent.parent.parent / "llm_metrics"
if str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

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
    params = QueryMetricDataInput(**(payload or {}))
    
    # 解析时间描述（如果提供）
    start_time = params.start
    end_time = params.end
    
    if params.time_description:
        # from src.utils.time_parser import parse_time_description # REMOVE THIS
        try:
            start_time, end_time = parse_time_description(params.time_description, tz_name="Asia/Shanghai")
        except Exception as e:
            raise ValueError(f"无法解析时间描述 '{params.time_description}': {e}") from e
    
    if start_time is None or end_time is None:
        raise ValueError("必须提供 start/end 时间戳或 time_description 时间描述")
    
    client = PrometheusClient(endpoint=settings.prometheus_endpoint)
    
    # 调用 Prometheus query_range API
    result = client.query_range(
        query=params.query,
        start=start_time,
        end=end_time,
        step=params.step,
    )
    
    # 转换数据格式
    data = result.get("data", {})
    result_type = data.get("resultType", "matrix")
    raw_result = data.get("result", [])
    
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
    params = DetectAnomaliesInput(**(payload or {}))

    # 1) Select metrics via three-stage pipeline
    select_payload = {
        "question": params.question,
        "top_k": params.top_k,
        "candidates": params.candidates,
        "label_overrides": None,
    }
    select_result = handle_select_metrics(settings, select_payload, None)
    selected = select_result["selected_metrics"]

    # 2) Resolve time window
    start_time = params.start
    end_time = params.end
    if params.time_description and (start_time is None or end_time is None):
        # from src.utils.time_parser import parse_time_description # REMOVE THIS
        start_time, end_time = parse_time_description(params.time_description, tz_name="Asia/Shanghai")
    if start_time is None or end_time is None:
        raise ValueError("必须提供 start/end 或 time_description")

    prom = PrometheusClient(endpoint=settings.prometheus_endpoint)

    items: list[MetricAnomaly] = []
    for sm in selected:
        metric_name = sm.get("metric_name")
        promql = sm.get("query_example") or metric_name

        data = prom.query_range(query=promql, start=start_time, end=end_time, step=params.step)
        series = data.get("data", {}).get("result", [])
        if not series:
            items.append(MetricAnomaly(metric_name=metric_name, query=promql, anomalies=[], summary="no data").dict())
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
