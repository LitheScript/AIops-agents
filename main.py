"""Main entry point for AIOps RCA Agent system."""
import argparse
import json
from pathlib import Path
from mcp_tools.config import Settings
from agents.part6_structured_output.report import (
    create_structured_output_agent,
    save_report_to_knowledge_base,
    RootCauseReport,
)
from agents.part4_advanced_reasoning.reflexion import create_reflexion_agent, create_tsc_agent
from agents.part5_multi_agent.sherlock import create_sherlock_agent


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="AIOps RCA Agent System")
    parser.add_argument(
        "--mode",
        choices=["basic", "reflexion", "tsc", "sherlock", "structured"],
        default="structured",
        help="Agent mode to use"
    )
    parser.add_argument(
        "--incident-id",
        default="INC-2024-001",
        help="Incident ID"
    )
    parser.add_argument(
        "--query",
        required=True,
        help="Incident description or query"
    )
    parser.add_argument(
        "--output",
        help="Output file path for RCA report (JSON)"
    )
    parser.add_argument(
        "--save-to-kb",
        action="store_true",
        help="Save report to knowledge base"
    )
    
    args = parser.parse_args()
    
    # Load settings
    settings = Settings()
    
    print(f"Running AIOps RCA Agent in {args.mode} mode...")
    print(f"Incident ID: {args.incident_id}")
    print(f"Query: {args.query}")
    print("-" * 60)
    
    # Create and run agent based on mode
    if args.mode == "basic":
        from agents.part1_basic_react.agent import create_react_agent
        agent = create_react_agent(settings)
        result = agent.invoke({
            "messages": [{"role": "user", "content": args.query}]
        })
        print("Result:")
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        
    elif args.mode == "reflexion":
        agent = create_reflexion_agent(settings)
        initial_state = {
            "messages": [{"role": "user", "content": args.query}],
            "iteration": 0,
            "max_iterations": settings.max_iterations,
            "hypothesis": None,
            "plan": None,
            "observations": [],
            "reflection": None,
        }
        result = agent.invoke(initial_state)
        print("Result:")
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        
    elif args.mode == "tsc":
        tsc_agent = create_tsc_agent(settings, num_runs=5)
        result = tsc_agent(args.query)
        print("TSC Result:")
        print(f"Primary Root Cause: {result['primary_root_cause']}")
        print(f"Confidence: {result['confidence_score']:.2f}")
        print(f"Trajectories: {result['trajectories']}")
        print(f"All Root Causes: {json.dumps(result['all_root_causes'], indent=2, ensure_ascii=False)}")
        
    elif args.mode == "sherlock":
        agent = create_sherlock_agent(settings)
        initial_state = {
            "messages": [{"role": "user", "content": args.query}],
            "current_agent": None,
            "task_history": [],
            "final_report": None,
        }
        result = agent.invoke(initial_state)
        print("Sherlock Result:")
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        
    elif args.mode == "structured":
        # Use Reflexion as base agent
        base_agent = create_reflexion_agent(settings)
        structured_agent = create_structured_output_agent(settings, base_agent)
        
        report = structured_agent(
            initial_message=args.query,
            incident_id=args.incident_id
        )
        
        print("=" * 60)
        print("RCA Report")
        print("=" * 60)
        print(report.json(indent=2, ensure_ascii=False))
        
        # Save to file if specified
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report.json(indent=2, ensure_ascii=False))
            print(f"\nReport saved to {args.output}")
        
        # Save to knowledge base if requested
        if args.save_to_kb:
            report_file = save_report_to_knowledge_base(report, settings.knowledge_base_path)
            print(f"Report saved to knowledge base: {report_file}")
    
    print("\nDone!")


if __name__ == "__main__":
    main()

