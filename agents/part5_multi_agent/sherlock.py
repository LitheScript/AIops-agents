"""Part 5: Multi-agent architecture - Sherlock pattern."""
from typing import TypedDict, Annotated, List, Dict, Any, Optional, Literal
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
import json

from ...mcp_tools.config import Settings


class MultiAgentState(TypedDict):
    """State for multi-agent system."""
    messages: Annotated[List[BaseMessage], add_messages]
    current_agent: Optional[str]
    task_history: List[Dict[str, Any]]
    final_report: Optional[Dict[str, Any]]


class OrchestratorAgent:
    """Orchestrator agent that routes tasks to specialist agents."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.llm = ChatOpenAI(
            model=settings.siliconflow_model if hasattr(settings, 'siliconflow_model') else "gpt-4",
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            api_key=settings.openai_api_key or settings.siliconflow_api_key,
            base_url=settings.siliconflow_base_url if hasattr(settings, 'siliconflow_base_url') else None,
        )
        
        self.system_prompt = """你是OrchestratorAgent，负责协调多个专业智能体进行根因分析。

你的职责：
1. 接收初始警报或事件描述
2. 分析问题，决定需要哪些专业智能体的帮助
3. 将任务分配给合适的智能体（ObservabilityAgent, DiagnosticAgent, PersistenceAgent, KnowledgeAgent）
4. 综合所有智能体的发现，生成最终报告

可用的智能体：
- ObservabilityAgent: 负责指标和日志分析（Prometheus, Loki）
- DiagnosticAgent: 负责基础设施和配置分析（Kubernetes, 容器状态）
- PersistenceAgent: 负责数据库和存储分析（数据库连接、慢查询、容量）
- KnowledgeAgent: 负责历史事件、SOPs和架构知识检索（RAG）

工作流程：
1. 接收警报
2. 查询KnowledgeAgent获取相关SOP
3. 根据SOP和问题类型，分配任务给相应的智能体
4. 收集所有智能体的结果
5. 综合生成最终RCA报告

使用handoff_task_to_agent工具来分配任务。
"""
    
    def route_task(self, state: MultiAgentState) -> str:
        """Route task to appropriate agent."""
        messages = state["messages"]
        if not messages:
            return "end"
        
        last_message = messages[-1]
        content = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        # Simple routing logic (in production, use LLM for intelligent routing)
        content_lower = content.lower()
        
        if any(keyword in content_lower for keyword in ["pod", "container", "kubernetes", "k8s", "crash"]):
            return "diagnostic"
        elif any(keyword in content_lower for keyword in ["database", "db", "sql", "connection pool", "query"]):
            return "persistence"
        elif any(keyword in content_lower for keyword in ["metric", "prometheus", "log", "loki", "latency", "error"]):
            return "observability"
        else:
            return "knowledge"


class ObservabilityAgent:
    """Agent specialized in metrics and logs analysis."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.tools = self._initialize_tools()
    
    def _initialize_tools(self):
        """Initialize observability tools."""
        from ..part1_basic_react.tools import (
            get_prometheus_metrics_list,
            select_topk_and_event_related_metrics,
            get_prometheus_timeseries_data,
            detect_anomalies_in_metrics,
        )
        from ..part2_robust_tools.tools import (
            find_relevant_metrics,
            find_correlated_metrics,
        )
        return [
            get_prometheus_metrics_list,
            select_topk_and_event_related_metrics,
            get_prometheus_timeseries_data,
            detect_anomalies_in_metrics,
            find_relevant_metrics,
            find_correlated_metrics,
        ]
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """Process observability task."""
        # In production, this would use LangGraph agent
        return {"status": "processed", "findings": "Observability analysis completed"}


class DiagnosticAgent:
    """Agent specialized in infrastructure and configuration analysis."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        # In production, initialize K8s tools here
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """Process diagnostic task."""
        return {"status": "processed", "findings": "Infrastructure analysis completed"}


class PersistenceAgent:
    """Agent specialized in database and storage analysis."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        # In production, initialize database tools here
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """Process persistence task."""
        return {"status": "processed", "findings": "Database analysis completed"}


class KnowledgeAgent:
    """Agent specialized in knowledge retrieval (RAG)."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        from ..part3_rag.knowledge_base import query_aiops_knowledge_base
        self.query_tool = query_aiops_knowledge_base
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """Process knowledge retrieval task."""
        try:
            result = self.query_tool.invoke({"query": task, "k": 5})
            return {"status": "processed", "findings": result}
        except Exception as e:
            return {"status": "error", "error": str(e)}


def create_sherlock_agent(settings: Settings):
    """
    Create Sherlock multi-agent system.
    
    Args:
        settings: Application settings
        
    Returns:
        Compiled LangGraph agent
    """
    # Initialize agents
    orchestrator = OrchestratorAgent(settings)
    observability_agent = ObservabilityAgent(settings)
    diagnostic_agent = DiagnosticAgent(settings)
    persistence_agent = PersistenceAgent(settings)
    knowledge_agent = KnowledgeAgent(settings)
    
    # Define graph
    workflow = StateGraph(MultiAgentState)
    
    # Add nodes
    workflow.add_node("orchestrator", create_orchestrator_node(orchestrator))
    workflow.add_node("observability", create_specialist_node(observability_agent))
    workflow.add_node("diagnostic", create_specialist_node(diagnostic_agent))
    workflow.add_node("persistence", create_specialist_node(persistence_agent))
    workflow.add_node("knowledge", create_specialist_node(knowledge_agent))
    workflow.add_node("synthesize", create_synthesize_node(orchestrator))
    
    # Set entry point
    workflow.set_entry_point("orchestrator")
    
    # Add routing
    workflow.add_conditional_edges(
        "orchestrator",
        lambda state: orchestrator.route_task(state),
        {
            "observability": "observability",
            "diagnostic": "diagnostic",
            "persistence": "persistence",
            "knowledge": "knowledge",
            "end": END,
        }
    )
    
    # All specialists return to orchestrator
    workflow.add_edge("observability", "orchestrator")
    workflow.add_edge("diagnostic", "orchestrator")
    workflow.add_edge("persistence", "orchestrator")
    workflow.add_edge("knowledge", "orchestrator")
    
    # Orchestrator can synthesize or continue routing
    workflow.add_conditional_edges(
        "orchestrator",
        should_synthesize,
        {
            "synthesize": "synthesize",
            "continue": "orchestrator",
            "end": END,
        }
    )
    
    workflow.add_edge("synthesize", END)
    
    return workflow.compile()


def create_orchestrator_node(orchestrator: OrchestratorAgent):
    """Create orchestrator node."""
    def orchestrator_node(state: MultiAgentState):
        messages = state["messages"]
        
        # Add system prompt
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=orchestrator.system_prompt)] + messages
        
        response = orchestrator.llm.invoke(messages)
        
        return {
            "messages": [response],
            "current_agent": None,
        }
    
    return orchestrator_node


def create_specialist_node(agent):
    """Create specialist agent node."""
    def specialist_node(state: MultiAgentState):
        messages = state["messages"]
        last_message = messages[-1] if messages else None
        
        task = last_message.content if hasattr(last_message, 'content') else str(last_message)
        result = agent.process_task(task)
        
        response = AIMessage(content=f"Task completed: {result}")
        
        # Update task history
        task_history = state.get("task_history", [])
        task_history.append({
            "agent": agent.__class__.__name__,
            "task": task,
            "result": result,
        })
        
        return {
            "messages": [response],
            "task_history": task_history,
        }
    
    return specialist_node


def create_synthesize_node(orchestrator: OrchestratorAgent):
    """Create synthesis node for final report."""
    def synthesize_node(state: MultiAgentState):
        task_history = state.get("task_history", [])
        
        # Synthesize all findings
        synthesis_prompt = f"""基于以下智能体的发现，生成最终的根因分析报告：

{json.dumps(task_history, indent=2, ensure_ascii=False)}

请生成一个结构化的RCA报告，包括：
1. 主要根因
2. 置信度
3. 时间线
4. 支持证据
5. 建议行动
"""
        
        response = orchestrator.llm.invoke([HumanMessage(content=synthesis_prompt)])
        
        return {
            "messages": [response],
            "final_report": {"content": response.content},
        }
    
    return synthesize_node


def should_synthesize(state: MultiAgentState) -> str:
    """Determine if we should synthesize or continue."""
    task_history = state.get("task_history", [])
    
    # If we have findings from multiple agents, synthesize
    if len(task_history) >= 2:
        return "synthesize"
    
    # If orchestrator says to end, end
    messages = state["messages"]
    if messages:
        last_message = messages[-1]
        if hasattr(last_message, 'content'):
            if "完成" in last_message.content or "complete" in last_message.content.lower():
                return "end"
    
    return "continue"


__all__ = [
    "create_sherlock_agent",
    "OrchestratorAgent",
    "ObservabilityAgent",
    "DiagnosticAgent",
    "PersistenceAgent",
    "KnowledgeAgent",
]

