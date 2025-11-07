"""Part 6: Structured output - Pydantic RCA report model."""
from pydantic import BaseModel, Field, HttpUrl
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
import json


class SupportingEvidence(BaseModel):
    """
    支持RCA结论的单条证据。
    """
    type: Literal["metric", "log", "config", "topology"] = Field(
        description="证据类型。"
    )
    description: str = Field(
        description="对该证据的自然语言总结。"
    )
    query_or_source: str = Field(
        description="生成此证据的PromQL、日志查询或来源（例如 'K8s event log'）。"
    )
    data_snippet: str = Field(
        description="原始数据的片段（例如 [timestamp, value] 对）。"
    )
    grafana_link: Optional[HttpUrl] = Field(
        default=None,
        description="（可选）指向Grafana仪表板的深度链接。"
    )


class RootCauseReport(BaseModel):
    """
    由AIOps智能体集群生成的最终、结构化的根因分析 (RCA) 报告。
    """
    incident_id: str = Field(
        description="触发此分析的原始警报或事件ID。"
    )
    status: Literal["completed", "in_progress", "failed", "timeout"] = Field(
        description="分析的最终状态。"
    )
    
    primary_root_cause: str = Field(
        description="智能体识别的 *单一*、最可能的根因。"
    )
    confidence_score: float = Field(
        description="智能体对主要根因的置信度 (0.0 到 1.0)，可基于轨迹自洽性 (TSC) 计算。",
        ge=0.0,
        le=1.0
    )
    summary: str = Field(
        description="面向管理的事件摘要：发生了什么，为什么发生。"
    )
    
    timeline_of_events: List[str] = Field(
        description="智能体发现的关键事件的时间线（例如 '10:01 - 警报触发', '10:03 - 在db_cpu上检测到异常'）。"
    )
    contributing_factors: List[str] = Field(
        default_factory=list,
        description="其他促成因素，但不是主要根因。"
    )
    
    supporting_evidence: List[SupportingEvidence] = Field(
        default_factory=list,
        description="支持结论的具体数据点（指标、日志）列表。"
    )
    
    retrieved_knowledge: List[str] = Field(
        default_factory=list,
        description="调查期间使用的SOPs、Runbooks或历史事件的引用。"
    )
    
    recommended_actions: List[str] = Field(
        default_factory=list,
        description="用于缓解和预防的、按优先级排序的建议行动列表（例如 '扩容数据库连接池'）。"
    )
    
    generated_at: datetime = Field(
        default_factory=datetime.now,
        description="报告生成时间。"
    )
    
    agent_trajectory: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="智能体的推理轨迹（用于调试和审计）。"
    )


def create_structured_output_agent(settings, base_agent):
    """
    Wrap an agent to enforce structured output using Pydantic.
    
    Args:
        settings: Application settings
        base_agent: Base agent (can be Reflexion, TSC, or Sherlock)
        
    Returns:
        Agent that returns structured RootCauseReport
    """
    from langchain_openai import ChatOpenAI
    
    llm = ChatOpenAI(
        model=settings.siliconflow_model if hasattr(settings, 'siliconflow_model') else "gpt-4",
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        api_key=settings.openai_api_key or settings.siliconflow_api_key,
        base_url=settings.siliconflow_base_url if hasattr(settings, 'siliconflow_base_url') else None,
    )
    
    # Bind structured output
    structured_llm = llm.with_structured_output(RootCauseReport)
    
    def structured_agent(initial_message: str, incident_id: str) -> RootCauseReport:
        """
        Run agent and convert output to structured format.
        
        Args:
            initial_message: Initial incident description
            incident_id: Incident ID
            
        Returns:
            Structured RootCauseReport
        """
        # Run base agent
        if hasattr(base_agent, 'invoke'):
            result = base_agent.invoke({
                "messages": [{"role": "user", "content": initial_message}],
            })
        else:
            # For TSC agent
            result = base_agent(initial_message)
        
        # Extract findings from agent result
        findings_text = ""
        if isinstance(result, dict):
            findings_text = json.dumps(result, indent=2, ensure_ascii=False)
        else:
            findings_text = str(result)
        
        # Use LLM to convert to structured format
        conversion_prompt = f"""基于以下智能体的分析结果，生成结构化的RCA报告。

事件ID: {incident_id}
智能体分析结果:
{findings_text}

请生成一个完整的RootCauseReport，包括：
1. 主要根因（必须是一个明确的、单一的原因）
2. 置信度评分（0.0-1.0）
3. 事件摘要
4. 时间线
5. 支持证据
6. 检索到的知识引用
7. 建议行动

如果智能体没有找到明确的根因，请将status设置为"in_progress"或"failed"，并说明原因。
"""
        
        report = structured_llm.invoke(conversion_prompt)
        report.incident_id = incident_id
        
        return report
    
    return structured_agent


def save_report_to_knowledge_base(report: RootCauseReport, knowledge_base_path: str):
    """
    将RCA报告保存到知识库，用于未来的学习和改进。
    这是自我完善的反馈循环的一部分。
    
    Args:
        report: RootCauseReport to save
        knowledge_base_path: Path to knowledge base
    """
    import os
    
    # Create incidents directory if not exists
    incidents_dir = os.path.join(knowledge_base_path, "incidents")
    os.makedirs(incidents_dir, exist_ok=True)
    
    # Save as JSON
    report_file = os.path.join(incidents_dir, f"{report.incident_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report.dict(), f, indent=2, ensure_ascii=False, default=str)
    
    # Re-index knowledge base
    from ..part3_rag.knowledge_base import index_incident_reports
    try:
        index_incident_reports(incidents_dir)
    except Exception as e:
        print(f"Warning: Failed to re-index knowledge base: {e}")
    
    return report_file


__all__ = [
    "RootCauseReport",
    "SupportingEvidence",
    "create_structured_output_agent",
    "save_report_to_knowledge_base",
]

