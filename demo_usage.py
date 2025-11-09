"""
AIOps Agents 使用演示

展示如何使用新的架构：
1. MetricSelectionAgent - 指标选择（使用LLM）
2. AnomalyDetectionAgent - 异常检测（使用传统算法）
3. MCP工具层 - 数据访问（Prometheus查询）
"""
import os
import sys
from pathlib import Path
from datetime import datetime

# 设置环境变量
os.environ["PYTHONPATH"] = "/Users/chengjing/Desktop/llm_metrics"
os.environ["SILICONFLOW_API_KEY"] = "sk-qfjerjulxaulnuqbfvhohpyfyktqiixpgtjvurxmwebvuxfc"
os.environ["SILICONFLOW_BASE_URL"] = "https://api.siliconflow.cn/v1"
os.environ["SILICONFLOW_MODEL"] = "Qwen/Qwen2.5-72B-Instruct"
os.environ["PROMETHEUS_ENDPOINT"] = "http://192.168.199.5:31091"
os.environ["NO_PROXY"] = "*"

# 添加路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

print("=" * 80)
print("🚀 AIOps Agents 架构演示")
print("=" * 80)
print("\n📋 架构说明:")
print("   • MCP工具层: 纯数据访问（Prometheus查询）")
print("   • Agents层: 智能决策（指标选择使用LLM，异常检测使用传统算法）")
print("=" * 80)


# ============================================================================
# 演示1: 使用 MetricSelectionAgent 选择指标
# ============================================================================
print("\n" + "=" * 80)
print("📊 演示1: 使用 MetricSelectionAgent 选择指标")
print("=" * 80)

try:
    from mcp_tools.config import Settings
    from agents.metric_selection import MetricSelectionAgent
    
    # 初始化配置
    settings = Settings(
        prometheus_endpoint=os.environ["PROMETHEUS_ENDPOINT"],
        siliconflow_api_key=os.environ["SILICONFLOW_API_KEY"],
        siliconflow_base_url=os.environ["SILICONFLOW_BASE_URL"],
        siliconflow_model=os.environ["SILICONFLOW_MODEL"],
    )
    
    # 创建指标选择Agent
    metric_agent = MetricSelectionAgent(settings)
    
    # 模拟故障场景
    incident = "API服务在10月22日早上6点到8点期间，响应时间从平均100ms突然飙升到2秒，同时错误率从0.1%增加到5%"
    
    print(f"\n📋 故障描述: {incident}")
    print("\n🔍 正在使用LLM选择相关指标...")
    
    # 调用Agent选择指标
    result = metric_agent.select_relevant_metrics(
        question=incident,
        top_k=5,
        candidates=200,
    )
    
    print(f"\n✅ 指标选择完成！")
    print(f"   • 总指标数: {result.get('total_metrics_count')}")
    print(f"   • 选中指标数: {len(result.get('selected_metrics', []))}")
    print(f"   • 使用的模型: {result.get('llm_model')}")
    
    print(f"\n📊 推荐的关键指标:")
    selected_metrics = result.get('selected_metrics', [])
    for i, metric in enumerate(selected_metrics, 1):
        print(f"\n   {i}. {metric.get('metric_name')}")
        print(f"      💡 理由: {metric.get('reason', '')[:100]}...")
        if metric.get('query_example'):
            print(f"      🔍 PromQL: {metric.get('query_example')}")
    
    if result.get('diagnosis_summary'):
        print(f"\n📝 诊断摘要:")
        print(f"   {result['diagnosis_summary']}")
        
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()
    selected_metrics = []


# ============================================================================
# 演示2: 使用 MCP 工具层查询数据
# ============================================================================
print("\n" + "=" * 80)
print("🔍 演示2: 使用 MCP 工具层查询 Prometheus 数据")
print("=" * 80)

try:
    from mcp_tools.prometheus.query import query_metric_data
    from mcp_tools.time_parser import extract_time_from_description
    
    if selected_metrics:
        test_metric = selected_metrics[0]
        metric_name = test_metric.get('metric_name')
        promql = test_metric.get('query_example') or f'{{__name__="{metric_name}"}}'
        
        print(f"\n📊 查询指标: {metric_name}")
        print(f"   PromQL: {promql}")
        
        # 从描述中提取时间
        extracted_time = extract_time_from_description(incident, tz_name="Asia/Shanghai")
        if extracted_time:
            start_timestamp, end_timestamp = extracted_time
            print(f"   ⏰ 时间范围:")
            print(f"      开始: {datetime.fromtimestamp(start_timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"      结束: {datetime.fromtimestamp(end_timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            import time
            end_timestamp = time.time()
            start_timestamp = end_timestamp - 600  # 默认最近10分钟
            print(f"   ⏰ 时间范围: 最近10分钟")
        
        # 调用MCP工具查询数据
        query_result = query_metric_data(
            settings=settings,
            query=promql,
            start=start_timestamp if extracted_time else start_timestamp,
            end=end_timestamp if extracted_time else end_timestamp,
            step="30s",
        )
        
        print(f"\n✅ 查询成功！")
        print(f"   • 状态: {query_result.get('status')}")
        print(f"   • 序列数: {len(query_result.get('result', []))}")
        
        if query_result.get('result'):
            series = query_result['result'][0]
            values = series.get('values', [])
            print(f"   • 数据点数: {len(values)}")
            if values:
                print(f"   • 最新值: {values[-1]}")
                print(f"   • 第一个值: {values[0]}")
    else:
        print("⚠️  没有可用的指标进行查询")
        
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()


# ============================================================================
# 演示3: 使用 AnomalyDetectionAgent 检测异常（MAD算法）
# ============================================================================
print("\n" + "=" * 80)
print("⚠️  演示3: 使用 AnomalyDetectionAgent 检测异常（MAD算法）")
print("=" * 80)

try:
    from agents.anomaly_detection import AnomalyDetectionAgent
    
    # 创建异常检测Agent
    anomaly_agent = AnomalyDetectionAgent(settings)
    
    print(f"\n🔍 检测异常指标...")
    print(f"   问题描述: {incident}")
    print(f"   检测算法: MAD (Median Absolute Deviation)")
    print(f"   时间范围: 将从描述中自动提取")
    
    # 调用Agent检测异常
    anomaly_result = anomaly_agent.detect_anomalies(
        question=incident,
        top_k=3,
        step="30s",
        detector_method="mad",  # 使用MAD算法
        detector_params={"threshold": 3.5},  # 异常阈值
    )
    
    print(f"\n✅ 异常检测完成！")
    print(f"   • 检测的指标数: {len(anomaly_result.get('items', []))}")
    
    for i, item in enumerate(anomaly_result.get('items', []), 1):
        print(f"\n   {i}. {item.get('metric_name')}")
        print(f"      查询: {item.get('query')}")
        print(f"      摘要: {item.get('summary')}")
        anomalies = item.get('anomalies', [])
        if anomalies:
            print(f"      ⚠️  发现 {len(anomalies)} 个异常点")
            for j, anomaly in enumerate(anomalies[:3], 1):  # 只显示前3个
                ts = anomaly.get('timestamp', 0)
                val = anomaly.get('value', 0)
                score = anomaly.get('score', 0)
                time_str = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
                # 处理字符串类型的值
                try:
                    val_float = float(val) if isinstance(val, str) else val
                except (ValueError, TypeError):
                    val_float = 0.0
                print(f"         {j}. 时间: {time_str}, "
                      f"值: {val_float:.2f}, "
                      f"异常分数: {score:.2f}")
        else:
            print(f"      ✅ 未发现异常")
            
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()


# ============================================================================
# 演示4: 使用不同的异常检测算法
# ============================================================================
print("\n" + "=" * 80)
print("🔬 演示4: 使用不同的异常检测算法")
print("=" * 80)

try:
    from agents.anomaly_detection import AnomalyDetectionAgent, DETECTORS
    
    anomaly_agent = AnomalyDetectionAgent(settings)
    
    print(f"\n📋 可用的异常检测算法:")
    algorithm_names = {
        "mad": "MAD (Median Absolute Deviation)",
        "zscore": "Z-Score",
        "isolation_forest": "Isolation Forest",
        "dbscan": "DBSCAN",
        "lstm": "LSTM Autoencoder",
    }
    for method, func in DETECTORS.items():
        name = algorithm_names.get(method, method)
        print(f"   • {method}: {name}")
    
    # 测试不同的算法
    test_algorithms = ["mad", "zscore"]
    
    for algo in test_algorithms:
        if algo not in DETECTORS:
            continue
            
        print(f"\n🔍 使用 {algo.upper()} 算法检测异常...")
        
        try:
            result = anomaly_agent.detect_anomalies(
                question=incident,
                top_k=2,
                step="30s",
                detector_method=algo,
            )
            
            total_anomalies = sum(len(item.get('anomalies', [])) for item in result.get('items', []))
            print(f"   ✅ {algo.upper()} 算法完成，共发现 {total_anomalies} 个异常点")
            
        except Exception as e:
            print(f"   ❌ {algo.upper()} 算法失败: {e}")
            
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()


# ============================================================================
# 演示5: Agent实例复用 - 性能优化
# ============================================================================
print("\n" + "=" * 80)
print("⚡ 演示5: Agent实例复用 - 性能优化")
print("=" * 80)

try:
    print("\n💡 新API的优势：Agent实例可以复用，提高性能")
    print("   旧API：每次调用都重新初始化（慢）")
    print("   新API：只初始化一次，后续复用（快）")
    
    # 创建Agent实例（只初始化一次）
    metric_agent = MetricSelectionAgent(settings)
    
    print("\n📊 多次调用同一个Agent实例...")
    
    # 第一次调用
    result1 = metric_agent.select_relevant_metrics(
        question="API服务响应时间异常",
        top_k=3,
    )
    print(f"   ✅ 第1次调用完成，选中 {len(result1.get('selected_metrics', []))} 个指标")
    
    # 第二次调用（复用同一个Agent实例）
    result2 = metric_agent.select_relevant_metrics(
        question="数据库连接数异常",
        top_k=3,
    )
    print(f"   ✅ 第2次调用完成，选中 {len(result2.get('selected_metrics', []))} 个指标")
    
    # 第三次调用（复用同一个Agent实例）
    result3 = metric_agent.select_relevant_metrics(
        question="内存使用率异常",
        top_k=3,
    )
    print(f"   ✅ 第3次调用完成，选中 {len(result3.get('selected_metrics', []))} 个指标")
    
    print("\n✨ 优势：")
    print("   • Agent实例只初始化一次，LLM客户端复用")
    print("   • 性能更好，资源使用更高效")
    print("   • 代码更清晰，易于维护")
    
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()


# ============================================================================
# 总结
# ============================================================================
print("\n" + "=" * 80)
print("🎉 演示完成！")
print("=" * 80)
print("\n✨ 架构特点总结:")
print("   ✅ MCP工具层：纯数据访问（Prometheus查询）")
print("   ✅ Agents层：智能决策")
print("      • MetricSelectionAgent: 使用LLM选择指标")
print("      • AnomalyDetectionAgent: 使用传统算法检测异常")
print("   ✅ 异常检测算法：MAD、Z-Score、Isolation Forest、DBSCAN、LSTM")
print("   ✅ Agent实例复用：提高性能，降低资源消耗")
print("\n📚 更多信息:")
print("   • 架构设计: ARCHITECTURE_DESIGN.md")
print("   • 异常检测: ANOMALY_DETECTION.md")
print("   • 迁移指南: MIGRATION_GUIDE.md")
print("\n🚀 开始使用:")
print("   python demo_usage.py")
print("=" * 80)

