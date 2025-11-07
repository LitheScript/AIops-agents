"""Test script for improved find_relevant_metrics and find_correlated_metrics."""
import os
import sys
from pathlib import Path

# Set environment variables
os.environ["PYTHONPATH"] = "/Users/chengjing/Desktop/llm_metrics"
os.environ["PROMETHEUS_ENDPOINT"] = "http://192.168.199.5:31091"
os.environ["SILICONFLOW_API_KEY"] = "sk-qfjerjulxaulnuqbfvhohpyfyktqiixpgtjvurxmwebvuxfc"
os.environ["SILICONFLOW_BASE_URL"] = "https://api.siliconflow.cn/v1"
os.environ["SILICONFLOW_MODEL"] = "Qwen/Qwen2.5-72B-Instruct"
os.environ["NO_PROXY"] = "*"

# Add paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

print("=" * 70)
print("测试改进后的 find_relevant_metrics 和 find_correlated_metrics")
print("=" * 70)

# Test 1: Index metrics to vector store
print("\n[测试1] 索引指标到向量存储")
print("-" * 70)

try:
    from mcp_tools.config import Settings
    from agents.part2_robust_tools.tools import (
        initialize_part2_tools,
        index_metrics_to_vector_store,
    )
    
    settings = Settings(
        prometheus_endpoint=os.environ["PROMETHEUS_ENDPOINT"],
        vector_store_path="./vector_store",
        embedding_model="text-embedding-3-small",
        openai_api_key=os.environ.get("OPENAI_API_KEY"),
        siliconflow_api_key=os.environ["SILICONFLOW_API_KEY"],
    )
    
    initialize_part2_tools(settings)
    
    # 索引指标
    print("正在索引指标到向量存储...")
    index_metrics_to_vector_store(force_refresh=False)
    print("✅ 指标索引完成")
    
except Exception as e:
    print(f"❌ 索引失败: {e}")
    import traceback
    traceback.print_exc()

# Test 2: find_relevant_metrics with RAG
print("\n[测试2] 使用RAG搜索相关指标")
print("-" * 70)

try:
    from agents.part2_robust_tools.tools import find_relevant_metrics
    
    queries = [
        "kafka consumer lag",
        "database connection pool",
        "http request latency",
        "memory usage",
    ]
    
    for query in queries:
        print(f"\n查询: {query}")
        results = find_relevant_metrics(query, top_k=5)
        print(f"找到 {len(results)} 个相关指标:")
        for i, metric in enumerate(results, 1):
            print(f"  {i}. {metric}")
    
except Exception as e:
    print(f"❌ 搜索失败: {e}")
    import traceback
    traceback.print_exc()

# Test 3: find_correlated_metrics with improved candidate selection
print("\n[测试3] 查找相关指标（改进的候选获取）")
print("-" * 70)

try:
    from agents.part2_robust_tools.tools import find_correlated_metrics
    
    # 测试基础指标
    base_metric = "prometheus_http_requests_total"
    
    print(f"基础指标: {base_metric}")
    print("正在查找相关指标...")
    
    correlated = find_correlated_metrics(
        base_metric=base_metric,
        time_description="1小时前",
        top_n=5,
    )
    
    print(f"\n✅ 找到 {len(correlated)} 个相关指标:")
    for i, item in enumerate(correlated, 1):
        print(f"\n  {i}. {item.get('metric_name')}")
        print(f"     相关性分数: {item.get('correlation_score', 0):.3f}")
        print(f"     查询示例: {item.get('query_example', 'N/A')}")
    
except Exception as e:
    print(f"❌ 相关性分析失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("✅ 所有测试完成！")
print("=" * 70)

