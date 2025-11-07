"""Part 1: Basic ReAct agent using LangGraph."""
from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages

from .tools import (
    initialize_tools,
    get_prometheus_metrics_list,
    select_topk_and_event_related_metrics,
    get_prometheus_timeseries_data,
    detect_anomalies_in_metrics,
    list_label_values,
    list_active_series,
)
from ...mcp_tools.config import Settings


class AgentState(TypedDict):
    """State for ReAct agent."""
    messages: Annotated[List[BaseMessage], add_messages]


def create_react_agent(settings: Settings):
    """
    Create a basic ReAct agent using LangGraph.
    
    Args:
        settings: Application settings
        
    Returns:
        Compiled LangGraph agent
    """
    # Initialize tools
    initialize_tools(settings)
    
    # Create LLM with tools
    llm = ChatOpenAI(
        model=settings.siliconflow_model if hasattr(settings, 'siliconflow_model') else "gpt-4",
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        api_key=settings.openai_api_key or settings.siliconflow_api_key,
        base_url=settings.siliconflow_base_url if hasattr(settings, 'siliconflow_base_url') else None,
    )
    
    # Bind tools to LLM
    tools = [
        get_prometheus_metrics_list,
        select_topk_and_event_related_metrics,
        get_prometheus_timeseries_data,
        detect_anomalies_in_metrics,
        list_label_values,
        list_active_series,
    ]
    llm_with_tools = llm.bind_tools(tools)
    
    # Create tool node
    tool_node = ToolNode(tools)
    
    # Define graph
    workflow = StateGraph(AgentState)
    
    # Create call_model function
    call_model_fn = create_call_model(settings)
    
    # Add nodes
    workflow.add_node("agent", call_model_fn)
    workflow.add_node("tools", tool_node)
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add conditional edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "continue": "tools",
            "end": END,
        }
    )
    
    # Add edge from tools back to agent
    workflow.add_edge("tools", "agent")
    
    return workflow.compile()


def create_call_model(settings: Settings):
    """Create call_model function with settings."""
    from langchain_openai import ChatOpenAI
    
    llm = ChatOpenAI(
        model=settings.siliconflow_model if hasattr(settings, 'siliconflow_model') else "gpt-4",
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        api_key=settings.openai_api_key or settings.siliconflow_api_key,
        base_url=settings.siliconflow_base_url if hasattr(settings, 'siliconflow_base_url') else None,
    )
    
    tools = [
        get_prometheus_metrics_list,
        select_topk_and_event_related_metrics,
        get_prometheus_timeseries_data,
        detect_anomalies_in_metrics,
        list_label_values,
        list_active_series,
    ]
    llm_with_tools = llm.bind_tools(tools)
    
    def call_model(state: AgentState):
        """Call LLM with current state."""
        messages = state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}
    
    return call_model


def should_continue(state: AgentState) -> str:
    """Determine if agent should continue or end."""
    messages = state["messages"]
    last_message = messages[-1]
    
    # If last message has tool calls, continue
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "continue"
    return "end"

