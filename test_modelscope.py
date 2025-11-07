"""Test script for ModelScope integration."""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mcp_tools.config import Settings
from mcp_tools.tools import handle_select_metrics, handle_get_metrics_list

def test_modelscope():
    """Test ModelScope integration."""
    print("=" * 60)
    print("Testing ModelScope Integration")
    print("=" * 60)
    
    # Create settings with ModelScope config
    settings = Settings(
        modelscope_api_key="ms-43dbfb8b-60e9-4fae-88d0-83a58aab1d6b",
        modelscope_base_url="https://api-inference.modelscope.cn/v1/chat/completions",
        modelscope_model="Qwen/Qwen3-Next-80B-A3B-Thinking",
        prometheus_endpoint=os.getenv("PROMETHEUS_ENDPOINT", "http://localhost:9090"),
    )
    
    print(f"\n📋 Configuration:")
    print(f"  ModelScope API URL: {settings.modelscope_base_url}")
    print(f"  Model: {settings.modelscope_model}")
    print(f"  Prometheus Endpoint: {settings.prometheus_endpoint}")
    
    # Test 1: Get metrics list
    print("\n" + "=" * 60)
    print("Test 1: Get Metrics List")
    print("=" * 60)
    try:
        result = handle_get_metrics_list(settings, {"refresh": False})
        print(f"✅ Success! Found {result['count']} metrics")
        print(f"   Source: {result['source']}")
        if result['metrics']:
            print(f"   Sample metrics:")
            for metric in result['metrics'][:5]:
                print(f"     - {metric['name']}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 2: Select metrics using ModelScope
    print("\n" + "=" * 60)
    print("Test 2: Select Metrics using ModelScope")
    print("=" * 60)
    try:
        question = "payment服务延迟飙升，请分析根因"
        print(f"Question: {question}")
        
        result = handle_select_metrics(
            settings,
            {
                "question": question,
                "top_k": 5,
                "candidates": 200,
            },
            None
        )
        
        print(f"\n✅ Success!")
        print(f"   LLM Model: {result.get('llm_model', 'unknown')}")
        print(f"   Total Metrics: {result.get('total_metrics_count', 0)}")
        print(f"   Selected Metrics:")
        
        for i, metric in enumerate(result.get('selected_metrics', []), 1):
            print(f"\n   {i}. {metric.get('metric_name', 'unknown')}")
            print(f"      Reason: {metric.get('reason', 'N/A')}")
            if metric.get('query_example'):
                print(f"      Query: {metric.get('query_example')}")
        
        if result.get('diagnosis_summary'):
            print(f"\n   Diagnosis Summary:")
            print(f"   {result['diagnosis_summary']}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_modelscope()

