"""完整的RCA诊断服务，生成详细的根因分析文档。"""
import os
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import time
import json

# Add paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
llm_metrics_path = Path("/Users/chengjing/Desktop/llm_metrics")
if llm_metrics_path.exists() and str(llm_metrics_path) not in sys.path:
    sys.path.insert(0, str(llm_metrics_path))

from mcp_tools.config import Settings
from agents.metric_selection import MetricSelectionAgent
from agents.anomaly_detection import AnomalyDetectionAgent
from mcp_tools.prometheus.query import query_metric_data
from mcp_tools.tools import handle_get_metrics_list
from agents.part6_structured_output.report import RootCauseReport, SupportingEvidence


class RCADiagnosisService:
    """
    完整的RCA诊断服务
    
    执行完整的根因分析流程：
    1. 指标选择：使用LLM选择相关指标
    2. 数据收集：查询指标的时间序列数据
    3. 异常检测：检测指标中的异常点
    4. 相关性分析：分析指标之间的相关性
    5. 根因分析：使用LLM进行根因推理
    6. 生成报告：生成详细的RCA报告
    """
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.trajectory = []  # 记录诊断轨迹
        # 创建Agent实例（复用）
        self.metric_agent = MetricSelectionAgent(settings)
        self.anomaly_agent = AnomalyDetectionAgent(settings)
        
    def diagnose(self, incident_description: str, incident_id: str = None) -> RootCauseReport:
        """
        执行完整的RCA诊断流程
        
        Args:
            incident_description: 事件描述
            incident_id: 事件ID（可选）
            
        Returns:
            详细的根因分析报告
        """
        if incident_id is None:
            incident_id = f"INC-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        print(f"\n{'='*70}")
        print(f"开始RCA诊断 - 事件ID: {incident_id}")
        print(f"{'='*70}")
        print(f"事件描述: {incident_description}")
        
        timeline = []
        evidence = []
        contributing_factors = []
        
        # 步骤1: 选择相关指标
        print(f"\n[步骤1/6] 选择相关指标...")
        self._log_step("指标选择", {"description": incident_description})
        
        try:
            select_result = self.metric_agent.select_relevant_metrics(
                question=incident_description,
                top_k=10,  # 选择更多指标进行深入分析
                candidates=200,
            )
            
            selected_metrics = select_result.get("selected_metrics", [])
            print(f"✅ 选择了 {len(selected_metrics)} 个关键指标")
            timeline.append(f"{datetime.now().strftime('%H:%M:%S')} - 选择了 {len(selected_metrics)} 个关键指标")
            
            self._log_step("指标选择完成", {
                "count": len(selected_metrics),
                "metrics": [m.get("metric_name") for m in selected_metrics]
            })
            
        except Exception as e:
            print(f"❌ 指标选择失败: {e}")
            return self._create_error_report(incident_id, incident_description, str(e))
        
        # 步骤2: 查询指标数据并检测异常
        print(f"\n[步骤2/6] 查询指标数据并检测异常...")
        self._log_step("数据查询和异常检测", {})
        
        metric_data = {}
        anomalies_found = []
        
        for i, metric in enumerate(selected_metrics[:5], 1):  # 只查询前5个指标
            metric_name = metric.get("metric_name")
            print(f"  查询指标 {i}/{min(5, len(selected_metrics))}: {metric_name}")
            
            try:
                # 查询时间序列数据
                end_time = time.time()
                start_time = end_time - 3600  # 最近1小时
                
                query_result = query_metric_data(
                    settings=self.settings,
                    query=metric.get("query_example") or metric_name,
                    start=start_time,
                    end=end_time,
                    step="30s",
                )
                
                if query_result.get("result"):
                    series = query_result["result"][0]
                    values = series.get("values", [])
                    metric_data[metric_name] = {
                        "series": series,
                        "value_count": len(values),
                        "latest_value": values[-1] if values else None,
                    }
                    
                    # 添加证据
                    if values:
                        evidence.append(SupportingEvidence(
                            type="metric",
                            description=f"{metric_name}的时间序列数据，共{len(values)}个数据点",
                            query_or_source=metric.get("query_example") or metric_name,
                            data_snippet=f"最新值: {values[-1]}, 数据点数量: {len(values)}",
                        ))
                
            except Exception as e:
                print(f"    ⚠️  查询失败: {e}")
        
        # 步骤3: 异常检测
        print(f"\n[步骤3/6] 执行异常检测...")
        try:
            anomaly_result = self.anomaly_agent.detect_anomalies(
                question=incident_description,
                top_k=5,
                time_description="1小时前",
                step="30s",
                detector_method="mad",
            )
            
            for item in anomaly_result.get("items", []):
                metric_name = item.get("metric_name")
                anomalies = item.get("anomalies", [])
                
                if anomalies:
                    anomalies_found.append({
                        "metric": metric_name,
                        "count": len(anomalies),
                        "anomalies": anomalies[:3],  # 只保留前3个
                    })
                    
                    timeline.append(
                        f"{datetime.now().strftime('%H:%M:%S')} - "
                        f"在 {metric_name} 上检测到 {len(anomalies)} 个异常点"
                    )
                    
                    # 添加异常证据
                    evidence.append(SupportingEvidence(
                        type="metric",
                        description=f"{metric_name}检测到{len(anomalies)}个异常点",
                        query_or_source=item.get("query"),
                        data_snippet=f"异常点数量: {len(anomalies)}, 阈值: 3.5",
                    ))
            
            print(f"✅ 检测完成，发现 {len(anomalies_found)} 个指标存在异常")
            
        except Exception as e:
            print(f"⚠️  异常检测失败: {e}")
        
        # 步骤4: 根因分析（使用LLM）
        print(f"\n[步骤4/6] 进行根因分析...")
        self._log_step("根因分析", {
            "selected_metrics": selected_metrics,
            "anomalies": anomalies_found,
            "metric_data": {k: v.get("value_count", 0) for k, v in metric_data.items()}
        })
        
        root_cause, confidence, summary = self._analyze_root_cause(
            incident_description,
            selected_metrics,
            anomalies_found,
            metric_data,
            select_result.get("diagnosis_summary", "")
        )
        
        # 步骤5: 生成建议行动
        print(f"\n[步骤5/6] 生成建议行动...")
        recommended_actions = self._generate_recommendations(
            root_cause,
            selected_metrics,
            anomalies_found
        )
        
        # 步骤6: 构建最终报告
        print(f"\n[步骤6/6] 生成RCA报告...")
        
        report = RootCauseReport(
            incident_id=incident_id,
            status="completed",
            primary_root_cause=root_cause,
            confidence_score=confidence,
            summary=summary,
            timeline_of_events=timeline,
            contributing_factors=contributing_factors,
            supporting_evidence=evidence,
            retrieved_knowledge=[select_result.get("diagnosis_summary", "")],
            recommended_actions=recommended_actions,
            generated_at=datetime.now(),
            agent_trajectory=self.trajectory,
        )
        
        print(f"\n✅ RCA诊断完成！")
        print(f"   根因: {root_cause}")
        print(f"   置信度: {confidence:.2f}")
        print(f"   证据数量: {len(evidence)}")
        print(f"   建议行动: {len(recommended_actions)}")
        
        return report
    
    def _analyze_root_cause(
        self,
        incident_description: str,
        selected_metrics: List[Dict],
        anomalies_found: List[Dict],
        metric_data: Dict,
        initial_summary: str
    ) -> tuple[str, float, str]:
        """
        使用LLM进行根因分析
        
        Returns:
            (root_cause, confidence, summary)
        """
        # 构建分析提示词
        anomalies_summary = "\n".join([
            f"- {item['metric']}: {item['count']}个异常点"
            for item in anomalies_found
        ])
        
        metrics_summary = "\n".join([
            f"- {m.get('metric_name')}: {m.get('reason', '')[:100]}"
            for m in selected_metrics[:5]
        ])
        
        prompt = f"""你是一位资深的SRE专家，请基于以下信息进行根因分析。

【事件描述】
{incident_description}

【选中的关键指标】
{metrics_summary}

【检测到的异常】
{anomalies_summary}

【初步诊断思路】
{initial_summary}

【任务】
请进行深入的根因分析，并回答以下问题：
1. 最可能的根因是什么？（必须是一个明确的、单一的原因）
2. 你对这个根因的置信度是多少？（0.0-1.0）
3. 请提供一个详细的事件摘要（200-300字），说明发生了什么、为什么发生、影响范围

【输出格式】
请严格按照以下JSON格式返回：
{{
  "primary_root_cause": "根因描述（必须是一个明确的、单一的原因）",
  "confidence_score": 0.85,
  "summary": "详细的事件摘要（200-300字）"
}}
"""
        
        try:
            from src.services import create_llm_client
            
            llm = create_llm_client(
                provider="openai",
                api_key=self.settings.siliconflow_api_key,
                base_url=self.settings.siliconflow_base_url,
                model=self.settings.siliconflow_model,
                temperature=0.7,
                max_tokens=2000,
            )
            
            response = llm.generate(prompt)
            
            # 提取JSON
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return (
                    data.get("primary_root_cause", "无法确定根因"),
                    float(data.get("confidence_score", 0.5)),
                    data.get("summary", "")
                )
            else:
                # 如果无法解析JSON，使用简单提取
                return (
                    "需要进一步调查",
                    0.5,
                    response[:500]
                )
                
        except Exception as e:
            print(f"⚠️  LLM分析失败: {e}")
            return (
                "需要进一步调查",
                0.5,
                f"自动分析遇到问题: {str(e)}。建议人工审查选中的指标和异常数据。"
            )
    
    def _generate_recommendations(
        self,
        root_cause: str,
        selected_metrics: List[Dict],
        anomalies_found: List[Dict]
    ) -> List[str]:
        """生成建议行动"""
        recommendations = []
        
        # 基于根因生成建议
        if "延迟" in root_cause.lower() or "latency" in root_cause.lower():
            recommendations.append("检查服务响应时间，排查慢查询或资源瓶颈")
            recommendations.append("考虑扩容或优化代码性能")
        
        if "错误" in root_cause.lower() or "error" in root_cause.lower():
            recommendations.append("检查错误日志，定位具体错误类型")
            recommendations.append("验证服务依赖的健康状态")
        
        if "内存" in root_cause.lower() or "memory" in root_cause.lower():
            recommendations.append("检查内存使用情况，排查内存泄漏")
            recommendations.append("考虑增加内存限制或优化内存使用")
        
        if "CPU" in root_cause.upper():
            recommendations.append("检查CPU使用率，排查CPU密集型操作")
            recommendations.append("考虑水平扩容或优化算法")
        
        # 通用建议
        if anomalies_found:
            recommendations.append("持续监控异常指标，观察趋势变化")
            recommendations.append("设置告警规则，及时发现类似问题")
        
        if not recommendations:
            recommendations.append("根据选中的指标进行深入调查")
            recommendations.append("检查相关服务的日志和配置")
            recommendations.append("验证服务依赖的健康状态")
        
        return recommendations
    
    def _log_step(self, step_name: str, data: Dict):
        """记录诊断步骤"""
        self.trajectory.append({
            "step": step_name,
            "timestamp": datetime.now().isoformat(),
            "data": data
        })
    
    def _create_error_report(self, incident_id: str, description: str, error: str) -> RootCauseReport:
        """创建错误报告"""
        return RootCauseReport(
            incident_id=incident_id,
            status="failed",
            primary_root_cause="诊断过程失败",
            confidence_score=0.0,
            summary=f"诊断过程中遇到错误: {error}",
            timeline_of_events=[f"{datetime.now().strftime('%H:%M:%S')} - 诊断失败: {error}"],
            supporting_evidence=[],
            recommended_actions=["检查系统配置", "验证Prometheus连接", "检查LLM API配置"],
            generated_at=datetime.now(),
        )


def generate_rca_report(
    incident_description: str,
    incident_id: str = None,
    settings: Settings = None
) -> RootCauseReport:
    """
    生成详细的RCA报告
    
    Args:
        incident_description: 事件描述
        incident_id: 事件ID（可选）
        settings: 配置对象（可选）
        
    Returns:
        详细的根因分析报告
    """
    if settings is None:
        settings = Settings(
            prometheus_endpoint=os.getenv("PROMETHEUS_ENDPOINT", "http://localhost:9090"),
            siliconflow_api_key=os.getenv("SILICONFLOW_API_KEY"),
            siliconflow_base_url=os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1"),
            siliconflow_model=os.getenv("SILICONFLOW_MODEL", "Qwen/Qwen2.5-72B-Instruct"),
        )
    
    service = RCADiagnosisService(settings)
    return service.diagnose(incident_description, incident_id)


def format_report_markdown(report: RootCauseReport) -> str:
    """
    将RCA报告格式化为Markdown格式
    
    Args:
        report: RootCauseReport对象
        
    Returns:
        Markdown格式的报告
    """
    md = f"""# 根因分析报告 (RCA Report)

## 基本信息

- **事件ID**: {report.incident_id}
- **状态**: {report.status}
- **生成时间**: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}
- **置信度**: {report.confidence_score:.2%}

---

## 执行摘要

{report.summary}

---

## 主要根因

**{report.primary_root_cause}**

置信度: {report.confidence_score:.2%}

---

## 事件时间线

"""
    
    for event in report.timeline_of_events:
        md += f"- {event}\n"
    
    md += "\n---\n\n## 支持证据\n\n"
    
    for i, ev in enumerate(report.supporting_evidence, 1):
        md += f"### 证据 {i}: {ev.type}\n\n"
        md += f"**描述**: {ev.description}\n\n"
        md += f"**查询/来源**: `{ev.query_or_source}`\n\n"
        md += f"**数据片段**: {ev.data_snippet}\n\n"
    
    if report.contributing_factors:
        md += "\n---\n\n## 促成因素\n\n"
        for factor in report.contributing_factors:
            md += f"- {factor}\n"
    
    if report.retrieved_knowledge:
        md += "\n---\n\n## 参考知识\n\n"
        for knowledge in report.retrieved_knowledge:
            md += f"- {knowledge[:200]}...\n"
    
    md += "\n---\n\n## 建议行动\n\n"
    for i, action in enumerate(report.recommended_actions, 1):
        md += f"{i}. {action}\n"
    
    md += "\n---\n\n## 诊断轨迹\n\n"
    md += "```json\n"
    md += json.dumps(report.agent_trajectory, indent=2, ensure_ascii=False, default=str)
    md += "\n```\n"
    
    return md


if __name__ == "__main__":
    # 测试
    import os
    
    # 设置环境变量
    os.environ["PYTHONPATH"] = "/Users/chengjing/Desktop/llm_metrics"
    os.environ["PROMETHEUS_ENDPOINT"] = "http://192.168.199.5:31091"
    os.environ["SILICONFLOW_API_KEY"] = "sk-qfjerjulxaulnuqbfvhohpyfyktqiixpgtjvurxmwebvuxfc"
    os.environ["SILICONFLOW_BASE_URL"] = "https://api.siliconflow.cn/v1"
    os.environ["SILICONFLOW_MODEL"] = "Qwen/Qwen2.5-72B-Instruct"
    os.environ["NO_PROXY"] = "*"
    
    # 禁用代理
    if "HTTP_PROXY" in os.environ:
        del os.environ["HTTP_PROXY"]
    if "HTTPS_PROXY" in os.environ:
        del os.environ["HTTPS_PROXY"]
    if "http_proxy" in os.environ:
        del os.environ["http_proxy"]
    if "https_proxy" in os.environ:
        del os.environ["https_proxy"]
    
    settings = Settings()
    
    incident = "API服务响应时间从平均100ms突然飙升到2秒，同时错误率从0.1%增加到5%"
    
    print("开始生成RCA报告...")
    report = generate_rca_report(incident, "INC-TEST-001", settings)
    
    # 保存为JSON
    report_file = f"rca_report_{report.incident_id}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report.model_dump(), f, indent=2, ensure_ascii=False, default=str)
    print(f"\n✅ 报告已保存为JSON: {report_file}")
    
    # 保存为Markdown
    md_content = format_report_markdown(report)
    md_file = f"rca_report_{report.incident_id}.md"
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"✅ 报告已保存为Markdown: {md_file}")
    
    # 打印摘要
    print(f"\n{'='*70}")
    print("报告摘要")
    print(f"{'='*70}")
    print(f"根因: {report.primary_root_cause}")
    print(f"置信度: {report.confidence_score:.2%}")
    print(f"证据数量: {len(report.supporting_evidence)}")
    print(f"建议行动: {len(report.recommended_actions)}")

