"""Pydantic schemas for AIOps tools."""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal


# Metric List Schemas
class MetricItem(BaseModel):
    name: str
    help: Optional[str] = None
    type: Optional[str] = None
    unit: Optional[str] = None


class GetMetricsListInput(BaseModel):
    refresh: bool = False
    only_active: bool = False
    active_window: Optional[str] = "10m"
    at_time: Optional[float] = None
    time_description: Optional[str] = None


class GetMetricsListOutput(BaseModel):
    metrics: List[MetricItem]
    source: str
    count: int


# Select Metrics Schemas
class SelectedMetricItem(BaseModel):
    metric_name: str
    reason: str
    query_example: Optional[str] = None
    priority: Optional[int] = None


class SelectMetricsInput(BaseModel):
    question: str
    top_k: int = 10
    candidates: Optional[int] = 200
    label_overrides: Optional[Dict[str, str]] = None


class SelectMetricsOutput(BaseModel):
    selected_metrics: List[SelectedMetricItem]
    diagnosis_summary: str
    llm_model: Optional[str] = None
    total_metrics_count: int


# Query Metric Data Schemas
class TimeSeriesPoint(BaseModel):
    timestamp: float
    value: str


class TimeSeries(BaseModel):
    metric: Dict[str, str]
    values: List[TimeSeriesPoint]


class QueryMetricDataInput(BaseModel):
    query: str
    start: Optional[float] = None
    end: Optional[float] = None
    step: str = "15s"
    time_description: Optional[str] = None


class QueryMetricDataOutput(BaseModel):
    status: str
    resultType: str
    result: List[TimeSeries]
    query: str
    start_time: float
    end_time: float
    step: str


# Detect Anomalies Schemas
class AnomalyPoint(BaseModel):
    timestamp: float
    value: str
    score: float


class MetricAnomaly(BaseModel):
    metric_name: str
    query: str
    anomalies: List[AnomalyPoint]
    summary: str


class DetectAnomaliesInput(BaseModel):
    question: str
    top_k: int = 10
    candidates: Optional[int] = 200
    start: Optional[float] = None
    end: Optional[float] = None
    step: str = "60s"
    time_description: Optional[str] = None


class DetectAnomaliesOutput(BaseModel):
    items: List[MetricAnomaly]


# List Label Values Schemas
class ListLabelValuesInput(BaseModel):
    metric: str
    label: str
    start: Optional[float] = None
    end: Optional[float] = None
    step: str = "60s"
    time_description: Optional[str] = None


class ListLabelValuesOutput(BaseModel):
    metric: str
    label: str
    values: List[str]


# List Active Series Schemas
class LabelSet(BaseModel):
    labels: Dict[str, str]


class ListActiveSeriesInput(BaseModel):
    metric: str
    start: Optional[float] = None
    end: Optional[float] = None
    step: str = "60s"
    time_description: Optional[str] = None
    group_by: Optional[List[str]] = None


class ListActiveSeriesOutput(BaseModel):
    metric: str
    series: List[LabelSet]

