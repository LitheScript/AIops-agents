"""Part 4: Advanced reasoning - Reflexion, TSC, and Flow-of-Action."""
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
import json

from ...mcp_tools.config import Settings
from ..part3_rag.knowledge_base import query_aiops_knowledge_base


class ReflexionState(TypedDict):
    """State for Reflexion agent."""
    messages: Annotated[List[BaseMessage], add_messages]
    iteration: int
    max_iterations: int
    hypothesis: Optional[str]
    plan: Optional[str]
    observations: List[str]
    reflection: Optional[str]


# SRE System Prompt Template
SRE_SYSTEM_PROMPT = """你是一名专家级网站可靠性工程师（SRE）。你的唯一目标是识别给定事件的精确根因。

你必须遵循严格的方法论：
1. 观察事实：收集指标、日志和配置数据
2. 形成一个主要假设：基于观察到的数据，提出最可能的根因假设
3. 制定验证计划：设计一个计划来验证或证伪该假设
4. 执行计划：使用工具执行计划
5. 反思结果：评估行动是否成功，是否更接近根因，或者是否是死胡同
6. 重复：基于反思结果，改进假设和计划

约束：
- 禁止猜测。禁止基于相关性（correlation）假设因果性（causality）
- 你的最终结论必须由工具提供的确凿证据支持
- 避免确认偏见（confirmation bias）。当你有一个假设时，应积极寻找反驳它的证据
- 如果遇到噪声数据或死胡同，承认失败并尝试不同的方法

在任何调查中，你的第一个行动必须是调用query_aiops_knowledge_base来查找相关的SOP（标准操作程序）和Runbook。
"""


def create_reflexion_agent(settings: Settings):
    """
    Create a Reflexion agent with self-evaluation loop.
    
    Args:
        settings: Application settings
        
    Returns:
        Compiled LangGraph agent
    """
    # Create LLM
    llm = ChatOpenAI(
        model=settings.siliconflow_model if hasattr(settings, 'siliconflow_model') else "gpt-4",
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        api_key=settings.openai_api_key or settings.siliconflow_api_key,
        base_url=settings.siliconflow_base_url if hasattr(settings, 'siliconflow_base_url') else None,
    )
    
    # Bind tools (include RAG tool)
    from ..part1_basic_react.tools import (
        get_prometheus_metrics_list,
        select_topk_and_event_related_metrics,
        get_prometheus_timeseries_data,
        detect_anomalies_in_metrics,
    )
    from ..part2_robust_tools.tools import (
        find_relevant_metrics,
        find_correlated_metrics,
        get_service_dependencies,
    )
    
    tools = [
        query_aiops_knowledge_base,
        get_prometheus_metrics_list,
        select_topk_and_event_related_metrics,
        get_prometheus_timeseries_data,
        detect_anomalies_in_metrics,
        find_relevant_metrics,
        find_correlated_metrics,
        get_service_dependencies,
    ]
    llm_with_tools = llm.bind_tools(tools)
    
    # Define graph
    workflow = StateGraph(ReflexionState)
    
    # Add nodes
    workflow.add_node("agent", create_agent_node(llm_with_tools))
    workflow.add_node("tools", create_tools_node(tools))
    workflow.add_node("reflect", create_reflect_node(llm))
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add edges
    workflow.add_conditional_edges(
        "agent",
        should_continue_to_tools,
        {
            "tools": "tools",
            "reflect": "reflect",
            "end": END,
        }
    )
    workflow.add_edge("tools", "reflect")
    workflow.add_conditional_edges(
        "reflect",
        should_continue_after_reflection,
        {
            "continue": "agent",
            "end": END,
        }
    )
    
    return workflow.compile()


def create_agent_node(llm_with_tools):
    """Create agent node that calls LLM."""
    def agent_node(state: ReflexionState):
        messages = state["messages"]
        
        # Add system prompt if not present
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SRE_SYSTEM_PROMPT)] + messages
        
        # Check if we need to query SOP first (Flow-of-Action)
        if state.get("iteration", 0) == 0:
            # First iteration: query knowledge base for SOP
            sop_query = f"Find SOPs and runbooks for: {messages[-1].content if messages else 'incident investigation'}"
            # This would trigger the tool, but for now we'll let the LLM decide
        
        response = llm_with_tools.invoke(messages)
        
        # Extract hypothesis and plan from response if present
        hypothesis = None
        plan = None
        if hasattr(response, 'content'):
            # Try to extract structured information (simplified)
            content = response.content
            if "假设" in content or "hypothesis" in content.lower():
                hypothesis = content
        
        return {
            "messages": [response],
            "hypothesis": hypothesis,
            "plan": plan,
            "iteration": state.get("iteration", 0) + 1,
        }
    
    return agent_node


def create_tools_node(tools):
    """Create tools node."""
    from langgraph.prebuilt import ToolNode
    return ToolNode(tools)


def create_reflect_node(llm):
    """Create reflection node that evaluates actions."""
    def reflect_node(state: ReflexionState):
        messages = state["messages"]
        iteration = state.get("iteration", 0)
        max_iterations = state.get("max_iterations", 20)
        
        # Check if we've exceeded max iterations
        if iteration >= max_iterations:
            return {
                "messages": [AIMessage(content="已达到最大迭代次数。")],
                "reflection": "Max iterations reached",
            }
        
        # Get last observation
        last_observation = None
        for msg in reversed(messages):
            if hasattr(msg, 'content') and "Observation" in str(msg.content):
                last_observation = msg.content
                break
        
        # Create reflection prompt
        reflection_prompt = f"""你是一个评估者。评估这次行动是否成功。

原始任务: {messages[0].content if messages else 'Unknown'}
上一步计划: {state.get('plan', 'Unknown')}
最新观察结果: {last_observation or 'No observation yet'}

请评估：
1. 这次行动成功吗？
2. 它是否让我们更接近根因？
3. 或者这是一个死胡同（例如，数据噪声太大、指标不相关等）？
4. 请生成一个经过改进的新计划。

如果行动成功且已找到根因，请说"ROOT_CAUSE_FOUND"。
如果这是死胡同，请说明原因并建议新的方向。
"""
        
        reflection_response = llm.invoke([HumanMessage(content=reflection_prompt)])
        reflection_text = reflection_response.content
        
        # Check if root cause found
        should_end = "ROOT_CAUSE_FOUND" in reflection_text.upper()
        
        return {
            "messages": [reflection_response],
            "reflection": reflection_text,
        }
    
    return reflect_node


def should_continue_to_tools(state: ReflexionState) -> str:
    """Determine if we should go to tools or reflect."""
    messages = state["messages"]
    if not messages:
        return "end"
    
    last_message = messages[-1]
    
    # If last message has tool calls, go to tools
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tools"
    
    # If we have observations, go to reflect
    if len(messages) > 1:
        return "reflect"
    
    return "end"


def should_continue_after_reflection(state: ReflexionState) -> str:
    """Determine if we should continue or end after reflection."""
    reflection = state.get("reflection", "")
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 20)
    
    if "ROOT_CAUSE_FOUND" in reflection.upper():
        return "end"
    
    if iteration >= max_iterations:
        return "end"
    
    return "continue"


def create_tsc_agent(settings: Settings, num_runs: int = 5):
    """
    Create Trajectory Self-Consistency (TSC) agent.
    Runs multiple trajectories in parallel and aggregates results.
    
    Args:
        settings: Application settings
        num_runs: Number of parallel trajectories
        
    Returns:
        Function that runs TSC and returns aggregated result
    """
    base_agent = create_reflexion_agent(settings)
    
    def run_tsc(initial_message: str) -> Dict[str, Any]:
        """Run TSC with multiple trajectories."""
        import concurrent.futures
        
        # Run multiple trajectories with different temperatures
        trajectories = []
        temperatures = [0.3, 0.5, 0.7, 0.9, 1.0][:num_runs]
        
        def run_trajectory(temp: float):
            # Create agent with different temperature
            temp_settings = Settings(**settings.dict())
            temp_settings.temperature = temp
            agent = create_reflexion_agent(temp_settings)
            
            initial_state = {
                "messages": [HumanMessage(content=initial_message)],
                "iteration": 0,
                "max_iterations": settings.max_iterations,
                "hypothesis": None,
                "plan": None,
                "observations": [],
                "reflection": None,
            }
            
            result = agent.invoke(initial_state)
            return result
        
        # Run trajectories in parallel
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_runs) as executor:
            futures = [executor.submit(run_trajectory, temp) for temp in temperatures]
            trajectories = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        # Aggregate results (simple voting)
        root_causes = []
        for traj in trajectories:
            messages = traj.get("messages", [])
            for msg in messages:
                if hasattr(msg, 'content'):
                    content = msg.content
                    # Extract root cause mentions (simplified)
                    if "根因" in content or "root cause" in content.lower():
                        root_causes.append(content)
        
        # Count occurrences
        from collections import Counter
        cause_counts = Counter(root_causes)
        
        # Return most common root cause
        primary_root_cause = cause_counts.most_common(1)[0][0] if cause_counts else "Unknown"
        confidence = cause_counts.most_common(1)[0][1] / num_runs if cause_counts else 0.0
        
        return {
            "primary_root_cause": primary_root_cause,
            "confidence_score": confidence,
            "trajectories": len(trajectories),
            "all_root_causes": dict(cause_counts),
        }
    
    return run_tsc


__all__ = [
    "create_reflexion_agent",
    "create_tsc_agent",
    "SRE_SYSTEM_PROMPT",
]

