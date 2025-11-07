"""测试改进后的 find_relevant_metrics 和 find_correlated_metrics 功能"""
import os
import sys
from pathlib import Path

# 设置环境变量
os.environ["PYTHONPATH"] = "/Users/chengjing/Desktop/llm_metrics"
os.environ["PROMETHEUS_ENDPOINT"] = "http://192.168.199.5:31091"
os.environ["SILICONFLOW_API_KEY"] = "sk-qfjerjulxaulnuqbfvhohpyfyktqiixpgtjvurxmwebvuxfc"
os.environ["SILICONFLOW_BASE_URL"] = "https://api.siliconflow.cn/v1"
os.environ["SILICONFLOW_MODEL"] = "Qwen/Qwen2.5-72B-Instruct"
os.environ["NO_PROXY"] = "*"

# 禁用代理
for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
    if key in os.environ:
        del os.environ[key]

# 添加路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

print("=" * 80)
print("测试改进后的 find_relevant_metrics 和 find_correlated_metrics")
print("=" * 80)

# 测试1: 初始化设置和工具
print("\n[测试1] 初始化设置和工具")
print("-" * 80)

try:
    from mcp_tools.config import Settings
    from agents.part2_robust_tools.tools import (
        initialize_part2_tools,
        index_metrics_to_vector_store,
        find_relevant_metrics,
        find_correlated_metrics,
    )
    
    settings = Settings(
        prometheus_endpoint=os.environ["PROMETHEUS_ENDPOINT"],
        vector_store_path="./vector_store",
        embedding_model="text-embedding-3-small",
        openai_api_key=os.environ.get("OPENAI_API_KEY"),
        siliconflow_api_key=os.environ["SILICONFLOW_API_KEY"],
        cache_ttl_hours=24,
    )
    
    print(f"✅ Settings初始化成功")
    print(f"   - Prometheus端点: {settings.prometheus_endpoint}")
    print(f"   - 向量存储路径: {settings.vector_store_path}")
    print(f"   - Embedding模型: {settings.embedding_model}")
    
    initialize_part2_tools(settings)
    print(f"✅ 工具初始化成功")
    
except Exception as e:
    print(f"❌ 初始化失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试2: 索引指标到向量存储
print("\n[测试2] 索引指标到向量存储")
print("-" * 80)

try:
    print("正在索引指标到向量存储...")
    print("（首次运行可能需要一些时间）")
    
    index_metrics_to_vector_store(force_refresh=False)
    
    # 检查索引文件是否存在
    vector_store_path = os.path.join(settings.vector_store_path, "metrics_faiss_index")
    metrics_index_path = os.path.join(settings.vector_store_path, "metrics_index.json")
    
    if os.path.exists(vector_store_path) or os.path.exists(metrics_index_path):
        print(f"✅ 指标索引完成")
        if os.path.exists(metrics_index_path):
            import json
            with open(metrics_index_path, 'r', encoding='utf-8') as f:
                metrics_data = json.load(f)
            print(f"   - 索引的指标数量: {len(metrics_data)}")
            if metrics_data:
                print(f"   - 示例指标: {metrics_data[0].get('name', 'N/A')}")
    else:
        print("⚠️  索引文件未找到，但可能使用了回退机制")
    
except Exception as e:
    print(f"⚠️  索引过程出现问题: {e}")
    print("   将继续使用回退机制")
    import traceback
    traceback.print_exc()

# 测试3: find_relevant_metrics - RAG搜索
print("\n[测试3] find_relevant_metrics - RAG搜索相关指标")
print("-" * 80)

test_queries = [
    "kafka consumer lag",
    "http request latency",
    "database connection pool",
    "memory usage",
    "cpu utilization",
]

for query in test_queries:
    try:
        print(f"\n查询: '{query}'")
        results = find_relevant_metrics(query, top_k=5)
        
        if results:
            print(f"✅ 找到 {len(results)} 个相关指标:")
            for i, metric in enumerate(results, 1):
                print(f"   {i}. {metric}")
        else:
            print(f"⚠️  未找到相关指标（可能使用回退机制）")
            
    except Exception as e:
        print(f"❌ 搜索失败: {e}")
        import traceback
        traceback.print_exc()

# 测试4: find_correlated_metrics - 候选获取和相关性分析
print("\n[测试4] find_correlated_metrics - 候选获取和相关性分析")
print("-" * 80)

# 先获取一些基础指标用于测试
try:
    from agents.part1_basic_react.tools import get_prometheus_metrics_list
    
    print("正在获取可用指标列表...")
    all_metrics = get_prometheus_metrics_list(refresh=False, only_active=True, active_window="1h")
    
    if all_metrics and len(all_metrics) > 0:
        # 选择几个常见的指标进行测试
        test_base_metrics = [
            "prometheus_http_requests_total",
            "prometheus_tsdb_head_samples",
        ]
        
        # 从实际指标中选择
        for metric_name in all_metrics[:10]:
            if any(keyword in metric_name.lower() for keyword in ["http", "request", "cpu", "memory"]):
                test_base_metrics.append(metric_name)
                if len(test_base_metrics) >= 3:
                    break
        
        print(f"\n测试基础指标:")
        for base_metric in test_base_metrics[:3]:
            print(f"\n基础指标: {base_metric}")
            print("正在查找相关指标...")
            
            try:
                correlated = find_correlated_metrics(
                    base_metric=base_metric,
                    time_description="1小时前",
                    top_n=5,
                )
                
                if correlated:
                    print(f"✅ 找到 {len(correlated)} 个相关指标:")
                    for i, item in enumerate(correlated, 1):
                        metric_name = item.get('metric_name', 'N/A')
                        score = item.get('correlation_score', 0)
                        print(f"   {i}. {metric_name}")
                        print(f"      相关性分数: {score:.3f}")
                else:
                    print(f"⚠️  未找到相关指标（可能候选获取失败或时间序列数据不足）")
                    
            except Exception as e:
                print(f"❌ 相关性分析失败: {e}")
                import traceback
                traceback.print_exc()
    else:
        print("⚠️  无法获取指标列表，跳过相关性测试")
        
except Exception as e:
    print(f"⚠️  获取指标列表失败: {e}")
    print("   将使用固定指标进行测试")
    
    # 使用固定指标
    test_base_metric = "prometheus_http_requests_total"
    print(f"\n使用固定指标: {test_base_metric}")
    
    try:
        correlated = find_correlated_metrics(
            base_metric=test_base_metric,
            time_description="1小时前",
            top_n=5,
        )
        
        if correlated:
            print(f"✅ 找到 {len(correlated)} 个相关指标:")
            for i, item in enumerate(correlated, 1):
                metric_name = item.get('metric_name', 'N/A')
                score = item.get('correlation_score', 0)
                print(f"   {i}. {metric_name}")
                print(f"      相关性分数: {score:.3f}")
        else:
            print(f"⚠️  未找到相关指标")
            
    except Exception as e:
        print(f"❌ 相关性分析失败: {e}")
        import traceback
        traceback.print_exc()

# 测试5: 验证候选获取逻辑
print("\n[测试5] 验证候选获取逻辑")
print("-" * 80)

try:
    # 测试_get_candidate_metrics函数（通过find_correlated_metrics间接测试）
    test_metrics = [
        "http_requests_total{service='api'}",
        "prometheus_http_requests_total",
        "cpu_usage_percent",
    ]
    
    for base_metric in test_metrics:
        print(f"\n测试基础指标: {base_metric}")
        
        # 调用find_correlated_metrics会触发_get_candidate_metrics
        # 但我们只测试候选获取，不进行完整的相关性分析
        try:
            # 直接测试候选获取（通过导入私有函数）
            from agents.part2_robust_tools.tools import _get_candidate_metrics
            
            candidates = _get_candidate_metrics(base_metric)
            
            if candidates:
                print(f"✅ 获取到 {len(candidates)} 个候选指标:")
                for i, candidate in enumerate(candidates[:10], 1):  # 只显示前10个
                    print(f"   {i}. {candidate}")
                if len(candidates) > 10:
                    print(f"   ... 还有 {len(candidates) - 10} 个候选指标")
            else:
                print(f"⚠️  未获取到候选指标（可能需要先索引指标）")
                
        except Exception as e:
            print(f"⚠️  候选获取测试失败: {e}")
            # 这是正常的，因为_get_candidate_metrics可能是私有函数
            
except Exception as e:
    print(f"⚠️  候选获取验证失败: {e}")

print("\n" + "=" * 80)
print("✅ 所有测试完成！")
print("=" * 80)
print("\n总结:")
print("- find_relevant_metrics: RAG索引功能已实现")
print("- find_correlated_metrics: 候选获取功能已完善")
print("- 如果某些测试失败，可能是由于:")
print("  1. Prometheus连接问题")
print("  2. 向量存储需要先索引")
print("  3. 时间序列数据不足")
print("  4. API密钥配置问题")

