"""Example usage of AIOps RCA agents."""
from mcp_tools.config import Settings
from agents.part1_basic_react.agent import create_react_agent
from agents.part4_advanced_reasoning.reflexion import create_reflexion_agent, create_tsc_agent
from agents.part5_multi_agent.sherlock import create_sherlock_agent
from agents.part6_structured_output.report import (
    create_structured_output_agent,
    save_report_to_knowledge_base,
    RootCauseReport,
)


def example_basic_react():
    """Example: Basic ReAct agent (Part 1)."""
    settings = Settings()
    
    # Create agent
    agent = create_react_agent(settings)
    
    # Run agent
    result = agent.invoke({
        "messages": [{"role": "user", "content": "调查payment服务的延迟问题"}]
    })
    
    print("Basic ReAct Agent Result:")
    print(result)
    return result


def example_reflexion_agent():
    """Example: Reflexion agent with self-evaluation (Part 4)."""
    settings = Settings()
    
    # Create agent
    agent = create_reflexion_agent(settings)
    
    # Run agent
    initial_state = {
        "messages": [{"role": "user", "content": "payment服务出现503错误，请分析根因"}],
        "iteration": 0,
        "max_iterations": 10,
        "hypothesis": None,
        "plan": None,
        "observations": [],
        "reflection": None,
    }
    
    result = agent.invoke(initial_state)
    
    print("Reflexion Agent Result:")
    print(result)
    return result


def example_tsc_agent():
    """Example: Trajectory Self-Consistency agent (Part 4)."""
    settings = Settings()
    
    # Create TSC agent
    tsc_agent = create_tsc_agent(settings, num_runs=5)
    
    # Run TSC
    result = tsc_agent("payment服务延迟飙升，请分析根因")
    
    print("TSC Agent Result:")
    print(f"Primary Root Cause: {result['primary_root_cause']}")
    print(f"Confidence: {result['confidence_score']:.2f}")
    print(f"Trajectories: {result['trajectories']}")
    return result


def example_sherlock_agent():
    """Example: Sherlock multi-agent system (Part 5)."""
    settings = Settings()
    
    # Create Sherlock agent
    agent = create_sherlock_agent(settings)
    
    # Run agent
    initial_state = {
        "messages": [{"role": "user", "content": "K8s Pod frontend-xyz 进入CrashLoopBackOff状态"}],
        "current_agent": None,
        "task_history": [],
        "final_report": None,
    }
    
    result = agent.invoke(initial_state)
    
    print("Sherlock Agent Result:")
    print(result)
    return result


def example_structured_output():
    """Example: Structured output with Pydantic (Part 6)."""
    settings = Settings()
    
    # Create base agent (using Reflexion)
    base_agent = create_reflexion_agent(settings)
    
    # Wrap with structured output
    structured_agent = create_structured_output_agent(settings, base_agent)
    
    # Run agent
    incident_id = "INC-2024-001"
    report = structured_agent(
        initial_message="payment服务延迟飙升，请分析根因",
        incident_id=incident_id
    )
    
    print("Structured RCA Report:")
    print(report.json(indent=2, ensure_ascii=False))
    
    # Save to knowledge base for future learning
    save_report_to_knowledge_base(report, settings.knowledge_base_path)
    
    return report


if __name__ == "__main__":
    print("=" * 60)
    print("AIOps RCA Agent Examples")
    print("=" * 60)
    
    # Uncomment the example you want to run:
    
    # example_basic_react()
    # example_reflexion_agent()
    # example_tsc_agent()
    # example_sherlock_agent()
    example_structured_output()

