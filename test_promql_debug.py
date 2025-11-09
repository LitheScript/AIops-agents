"""测试PromQL查询和调试信息"""
import os
import sys
from pathlib import Path
from datetime import datetime

# Set environment variables
os.environ["PYTHONPATH"] = "/Users/chengjing/Desktop/llm_metrics"
os.environ["SILICONFLOW_API_KEY"] = "sk-qfjerjulxaulnuqbfvhohpyfyktqiixpgtjvurxmwebvuxfc"
os.environ["SILICONFLOW_BASE_URL"] = "https://api.siliconflow.cn/v1"
os.environ["SILICONFLOW_MODEL"] = "Qwen/Qwen2.5-72B-Instruct"
os.environ["PROMETHEUS_ENDPOINT"] = "http://192.168.199.5:31091"
os.environ["NO_PROXY"] = "*"

# Add paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

import logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent
from agents.anomaly_detection import AnomalyDetectionAgent
from mcp_tools.prometheus.query import query_metric_data
from mcp_tools.time_parser import extract_time_from_description

settings = Settings(
    prometheus_endpoint=os.environ["PROMETHEUS_ENDPOINT"],
    siliconflow_api_key=os.environ["SILICONFLOW_API_KEY"],
    siliconflow_base_url=os.environ["SILICONFLOW_BASE_URL"],
    siliconflow_model=os.environ["SILICONFLOW_MODEL"],
)

# 测试场景
incident = "API服务在10月22日早上6点到8点期间，响应时间从平均100ms突然飙升到2秒，同时错误率从0.1%增加到5%"

print("=" * 70)
print("PromQL查询调试测试")
print("=" * 70)

# 1. 提取时间
extracted_time = extract_time_from_description(incident, tz_name="Asia/Shanghai")
if extracted_time:
    start_timestamp, end_timestamp = extracted_time
    print(f"\n⏰ 时间范围:")
    print(f"   开始: {datetime.fromtimestamp(start_timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   结束: {datetime.fromtimestamp(end_timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   时间戳: {start_timestamp} 到 {end_timestamp}")
else:
    print("❌ 无法提取时间")
    sys.exit(1)

# 2. 选择指标
print("\n" + "=" * 70)
print("步骤1: 选择指标")
print("=" * 70)

# 创建指标选择Agent
metric_agent = MetricSelectionAgent(settings)

result = metric_agent.select_relevant_metrics(
    question=incident,
    top_k=5,
    candidates=200,
)

print(f"\n✅ 选中了 {len(result.get('selected_metrics', []))} 个指标:")
for i, metric in enumerate(result.get('selected_metrics', []), 1):
    metric_name = metric.get('metric_name')
    query_example = metric.get('query_example')
    print(f"\n{i}. {metric_name}")
    print(f"   query_example: {query_example or '(无)'}")
    print(f"   理由: {metric.get('reason', '')[:100]}...")

# 3. 测试每个指标的查询
print("\n" + "=" * 70)
print("步骤2: 测试每个指标的查询")
print("=" * 70)

for i, metric in enumerate(result.get('selected_metrics', []), 1):
    metric_name = metric.get('metric_name')
    query_example = metric.get('query_example')
    
    print(f"\n{'='*70}")
    print(f"测试指标 {i}: {metric_name}")
    print(f"{'='*70}")
    
    # 尝试不同的PromQL格式
    promql_candidates = []
    if query_example:
        promql_candidates.append(("query_example", query_example))
    
    # 如果query_example不存在，尝试构建
    if not query_example:
        # 检查是否已经是PromQL
        if any(op in metric_name for op in ['(', ')', '[', ']', '{', '}', '+', '-', '*', '/', '=']):
            promql_candidates.append(("metric_name (as PromQL)", metric_name))
        else:
            promql_candidates.append(("{__name__=...}", f'{{__name__="{metric_name}"}}'))
            promql_candidates.append(("direct metric name", metric_name))
    
    # 测试每个候选PromQL
    for label, promql in promql_candidates:
        print(f"\n  尝试: {label}")
        print(f"  PromQL: {promql}")
        
        try:
            query_result = query_metric_data(
                settings=settings,
                query=promql,
                start=start_timestamp,
                end=end_timestamp,
                step="30s",
            )
            
            series_count = len(query_result.get('result', []))
            if series_count > 0:
                total_points = sum(len(s.get('values', [])) for s in query_result.get('result', []))
                print(f"  ✅ 成功! 找到 {series_count} 个时间序列，共 {total_points} 个数据点")
                
                # 显示第一个序列的一些数据点
                if query_result.get('result'):
                    first_series = query_result['result'][0]
                    values = first_series.get('values', [])
                    if values:
                        print(f"  前3个数据点:")
                        for j, point in enumerate(values[:3], 1):
                            # 处理不同的数据格式
                            if isinstance(point, dict):
                                ts = float(point.get('timestamp', 0))
                                val = point.get('value', 'N/A')
                            else:
                                ts = float(point.timestamp)
                                val = point.value
                            ts_dt = datetime.fromtimestamp(ts)
                            print(f"    {j}. {ts_dt.strftime('%Y-%m-%d %H:%M:%S')}: {val}")
                break  # 找到数据就停止尝试其他格式
            else:
                print(f"  ❌ 无数据")
        except Exception as e:
            print(f"  ❌ 查询失败: {e}")

# 4. 测试异常检测
print("\n" + "=" * 70)
print("步骤3: 异常检测（带详细日志）")
print("=" * 70)

try:
    # 创建异常检测Agent
    anomaly_agent = AnomalyDetectionAgent(settings)
    
    anomaly_result = anomaly_agent.detect_anomalies(
        question=incident,
        top_k=3,
        step="30s",
        detector_method="mad",
    )
    
    print(f"\n✅ 异常检测完成!")
    print(f"   检测的指标数: {len(anomaly_result.get('items', []))}")
    
    for i, item in enumerate(anomaly_result.get('items', []), 1):
        print(f"\n   {i}. {item.get('metric_name')}")
        print(f"      查询: {item.get('query')}")
        print(f"      摘要: {item.get('summary')}")
        anomalies = item.get('anomalies', [])
        if anomalies:
            print(f"      ⚠️  发现 {len(anomalies)} 个异常点")
        else:
            if "no data" in item.get('summary', ''):
                print(f"      ❌ 无数据")
            else:
                print(f"      ✅ 未发现异常")
                
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)

