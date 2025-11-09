"""Test script to verify Prometheus MCP tools integration."""
import os
import sys
from pathlib import Path

# Set environment variables from MCP config
os.environ["PYTHONPATH"] = "/Users/chengjing/Desktop/llm_metrics"
os.environ["SILICONFLOW_API_KEY"] = "sk-qfjerjulxaulnuqbfvhohpyfyktqiixpgtjvurxmwebvuxfc"
os.environ["SILICONFLOW_BASE_URL"] = "https://api.siliconflow.cn/v1"
os.environ["SILICONFLOW_MODEL"] = "Qwen/Qwen2.5-72B-Instruct"
os.environ["PROMETHEUS_ENDPOINT"] = "http://192.168.199.5:31091"
os.environ["NO_PROXY"] = "*"

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Add llm_metrics path (try both locations)
llm_metrics_paths = [
    Path("/Users/chengjing/Desktop/llm_metrics"),
    project_root / "llm_metrics",
]
for path in llm_metrics_paths:
    if path.exists() and str(path) not in sys.path:
        sys.path.insert(0, str(path))

print("=" * 70)
print("Prometheus MCP Tools Integration Test")
print("=" * 70)
print(f"\n📋 Configuration:")
print(f"  PYTHONPATH: {os.environ.get('PYTHONPATH')}")
print(f"  PROMETHEUS_ENDPOINT: {os.environ.get('PROMETHEUS_ENDPOINT')}")
print(f"  SILICONFLOW_MODEL: {os.environ.get('SILICONFLOW_MODEL')}")
print(f"  SILICONFLOW_BASE_URL: {os.environ.get('SILICONFLOW_BASE_URL')}")

# Test 1: Check if we can import services
print("\n" + "=" * 70)
print("Test 1: Import Check")
print("=" * 70)
try:
    from src.services import PrometheusClient, MetricCache, create_llm_client
    from src.services.diagnosis_service import DiagnosisService
    print("✅ Successfully imported services from llm_metrics")
    print(f"   PrometheusClient: {PrometheusClient}")
    print(f"   MetricCache: {MetricCache}")
    print(f"   create_llm_client: {create_llm_client}")
except ImportError as e:
    print(f"❌ Failed to import services: {e}")
    print("   Trying alternative import path...")
    try:
        # Try importing from mcp_tools
        from mcp_tools.tools import PrometheusClient, MetricCache, create_llm_client, DiagnosisService
        print("✅ Successfully imported from mcp_tools")
    except ImportError as e2:
        print(f"❌ Failed: {e2}")
        sys.exit(1)

# Test 2: Initialize PrometheusClient
print("\n" + "=" * 70)
print("Test 2: PrometheusClient Initialization")
print("=" * 70)
try:
    prometheus_endpoint = os.environ.get("PROMETHEUS_ENDPOINT")
    client = PrometheusClient(endpoint=prometheus_endpoint)
    print(f"✅ PrometheusClient initialized")
    print(f"   Endpoint: {prometheus_endpoint}")
    
    # Test health check
    print("\n   Testing health check...")
    is_healthy = client.health_check()
    if is_healthy:
        print("   ✅ Prometheus is healthy")
    else:
        print("   ⚠️  Prometheus health check failed (may still work)")
except Exception as e:
    print(f"❌ Failed to initialize PrometheusClient: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 3: Get metrics list
print("\n" + "=" * 70)
print("Test 3: Get Metrics List")
print("=" * 70)
try:
    from mcp_tools.config import Settings
    from mcp_tools.tools import handle_get_metrics_list
    
    settings = Settings(
        prometheus_endpoint=prometheus_endpoint,
        cache_ttl_hours=24,
    )
    
    print("   Calling handle_get_metrics_list...")
    result = handle_get_metrics_list(settings, {"refresh": False})
    
    print(f"✅ Success!")
    print(f"   Total metrics: {result.get('count', 0)}")
    print(f"   Source: {result.get('source', 'unknown')}")
    
    if result.get('metrics'):
        print(f"\n   Sample metrics (first 5):")
        for i, metric in enumerate(result['metrics'][:5], 1):
            print(f"     {i}. {metric.get('name', 'unknown')}")
            if metric.get('help'):
                help_text = metric['help'][:60] + "..." if len(metric['help']) > 60 else metric['help']
                print(f"        Help: {help_text}")
except Exception as e:
    print(f"❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 4: Select metrics using LLM
print("\n" + "=" * 70)
print("Test 4: Select Metrics using LLM")
print("=" * 70)
try:
    from agents.metric_selection import MetricSelectionAgent
    
    settings = Settings(
        prometheus_endpoint=prometheus_endpoint,
        siliconflow_api_key=os.environ.get("SILICONFLOW_API_KEY"),
        siliconflow_base_url=os.environ.get("SILICONFLOW_BASE_URL"),
        siliconflow_model=os.environ.get("SILICONFLOW_MODEL"),
        cache_ttl_hours=24,
    )
    
    # 创建指标选择Agent
    metric_agent = MetricSelectionAgent(settings)
    
    question = "payment服务延迟飙升，请分析根因"
    print(f"   Question: {question}")
    print("   Calling MetricSelectionAgent.select_relevant_metrics...")
    
    result = metric_agent.select_relevant_metrics(
        question=question,
        top_k=5,
        candidates=200,
    )
    
    print(f"\n✅ Success!")
    print(f"   LLM Model: {result.get('llm_model', 'unknown')}")
    print(f"   Total Metrics: {result.get('total_metrics_count', 0)}")
    print(f"   Selected Metrics: {len(result.get('selected_metrics', []))}")
    
    if result.get('selected_metrics'):
        print(f"\n   Selected Metrics:")
        for i, metric in enumerate(result['selected_metrics'], 1):
            print(f"\n   {i}. {metric.get('metric_name', 'unknown')}")
            print(f"      Reason: {metric.get('reason', 'N/A')[:100]}...")
            if metric.get('query_example'):
                print(f"      Query: {metric.get('query_example')}")
    
    if result.get('diagnosis_summary'):
        print(f"\n   Diagnosis Summary:")
        print(f"   {result['diagnosis_summary'][:200]}...")
        
except Exception as e:
    print(f"❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Query metric data
print("\n" + "=" * 70)
print("Test 5: Query Metric Data")
print("=" * 70)
try:
    from mcp_tools.prometheus.query import query_metric_data
    import time
    
    settings = Settings(prometheus_endpoint=prometheus_endpoint)
    
    # Use a simple query
    test_query = "up"
    end_time = time.time()
    start_time = end_time - 300  # Last 5 minutes
    
    print(f"   Query: {test_query}")
    print(f"   Time range: {start_time} to {end_time}")
    
    result = query_metric_data(
        settings=settings,
        query=test_query,
        start=start_time,
        end=end_time,
        step="15s",
    )
    
    print(f"\n✅ Success!")
    print(f"   Status: {result.get('status', 'unknown')}")
    print(f"   Result Type: {result.get('resultType', 'unknown')}")
    print(f"   Series Count: {len(result.get('result', []))}")
    
    if result.get('result'):
        series = result['result'][0]
        print(f"   Sample series:")
        print(f"     Metric: {series.get('metric', {})}")
        print(f"     Values count: {len(series.get('values', []))}")
        if series.get('values'):
            print(f"     First value: {series['values'][0]}")
            print(f"     Last value: {series['values'][-1]}")
            
except Exception as e:
    print(f"❌ Failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("Test Summary")
print("=" * 70)
print("✅ All tests completed!")
print("\nIf all tests passed, the integration is working correctly.")
print("You can now use the Prometheus MCP tools in your AIOps agents.")

