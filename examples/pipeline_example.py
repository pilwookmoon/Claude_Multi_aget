"""
Pipeline example demonstrating sequential agent processing

This example shows:
1. Creating a pipeline of agents
2. Passing data through multiple processing stages
3. Using JSON processing and summarization
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents.orchestrator import OrchestratorAgent
from src.agents.llm_agent import ClaudeAgent
from src.agents.processor_agent import JsonProcessorAgent, SummarizerAgent
from src.models.message import Message


async def main():
    """Run pipeline example"""
    print("=" * 60)
    print("Multi-Agent System - Pipeline Example")
    print("=" * 60)

    # Initialize orchestrator
    orchestrator = OrchestratorAgent(name="PipelineOrchestrator")

    # Initialize agents
    try:
        claude_agent = ClaudeAgent(
            name="DataGenerator",
            system_prompt="You generate sample data in JSON format based on the request."
        )
    except ValueError as e:
        print(f"Error: {e}")
        print("Please set ANTHROPIC_API_KEY in .env file")
        return

    json_processor = JsonProcessorAgent(name="DataProcessor")
    summarizer = SummarizerAgent(name="FinalSummarizer")

    # Register agents
    orchestrator.register_agent(claude_agent, "generator")
    orchestrator.register_agent(json_processor, "processor")
    orchestrator.register_agent(summarizer, "summarizer")

    print(f"\n✓ Pipeline configured with {len(orchestrator.registered_agents)} agents")

    # Create pipeline task
    pipeline_task = Message(
        id="pipeline-1",
        sender="user",
        receiver=orchestrator.agent_id,
        content={
            "workflow_type": "pipeline",
            "initial_data": {},
            "pipeline": [
                {
                    "agent_type": "generator",
                    "config": {
                        "prompt": "Generate a JSON dataset of 5 sample users with fields: name, email, age, role. Return only valid JSON."
                    }
                },
                {
                    "agent_type": "processor",
                    "config": {
                        "operation": "extract",
                        "fields": ["name", "role"]
                    }
                },
                {
                    "agent_type": "summarizer",
                    "config": {
                        "instructions": "Summarize this user data in a concise format showing just the names and roles."
                    }
                }
            ]
        }
    )

    print("\nExecuting pipeline...")
    print("Stage 1: Generate sample data")
    print("Stage 2: Extract specific fields")
    print("Stage 3: Summarize the result")

    response = await orchestrator.handle_message(pipeline_task)

    print(f"\n" + "=" * 60)
    print("Pipeline Result")
    print("=" * 60)
    print(f"Success: {response.success}")
    print(f"Final Result: {response.result}")

    # Show pipeline history from context
    print(f"\n" + "=" * 60)
    print("Pipeline History")
    print("=" * 60)
    for i, msg in enumerate(orchestrator.context.messages, 1):
        print(f"\nStep {i}: {msg.get('type', 'unknown')}")
        print(f"Agent: {msg.get('agent', 'unknown')}")

    print("\n" + "=" * 60)
    print("Pipeline example completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
