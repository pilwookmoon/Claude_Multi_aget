"""
Basic example demonstrating the multi-agent system

This example shows:
1. Setting up agents (Claude/Ollama)
2. Registering agents with the orchestrator
3. Running a simple workflow
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents.orchestrator import OrchestratorAgent
from src.agents.llm_agent import ClaudeAgent, OllamaAgent
from src.agents.processor_agent import SummarizerAgent
from src.models.message import Message


async def main():
    """Run basic example"""
    print("=" * 60)
    print("Multi-Agent System - Basic Example")
    print("=" * 60)

    # Initialize orchestrator
    orchestrator = OrchestratorAgent(name="MainOrchestrator")
    print(f"\n✓ Orchestrator initialized: {orchestrator.name}")

    # Initialize agents
    # Note: For this example to work, you need to set ANTHROPIC_API_KEY in .env
    try:
        claude_agent = ClaudeAgent(
            name="ClaudeAnalyzer",
            system_prompt="You are a data analyzer. Analyze the given information and return insights in JSON format."
        )
        print(f"✓ Claude agent initialized: {claude_agent.name}")
    except ValueError as e:
        print(f"✗ Failed to initialize Claude agent: {e}")
        print("  Please set ANTHROPIC_API_KEY in .env file")
        claude_agent = None

    # Initialize summarizer (uses Claude internally)
    if claude_agent:
        summarizer = SummarizerAgent(name="DataSummarizer")
        print(f"✓ Summarizer agent initialized: {summarizer.name}")
    else:
        summarizer = None

    # Register agents with orchestrator
    if claude_agent:
        orchestrator.register_agent(claude_agent, "claude")
        print(f"✓ Registered Claude agent with orchestrator")

    if summarizer:
        orchestrator.register_agent(summarizer, "summarizer")
        print(f"✓ Registered Summarizer agent with orchestrator")

    if not claude_agent or not summarizer:
        print("\n⚠ Cannot proceed without agents. Please configure API keys.")
        return

    # Example 1: Simple workflow
    print("\n" + "=" * 60)
    print("Example 1: Simple Workflow")
    print("=" * 60)

    simple_task = Message(
        id="task-1",
        sender="user",
        receiver=orchestrator.agent_id,
        content={
            "workflow_type": "simple",
            "agent_type": "claude",
            "task": {
                "prompt": "Analyze the current trends in AI and machine learning. Return a JSON with key trends and their impact.",
                "context": {"year": 2024, "focus": "enterprise AI"}
            }
        }
    )

    print("\nSending task to orchestrator...")
    response = await orchestrator.handle_message(simple_task)
    print(f"\nResponse received:")
    print(f"Success: {response.success}")
    print(f"Result: {response.result}")

    # Example 2: Summarize and restructure workflow
    print("\n" + "=" * 60)
    print("Example 2: Summarize and Restructure Workflow")
    print("=" * 60)

    summarize_task = Message(
        id="task-2",
        sender="user",
        receiver=orchestrator.agent_id,
        content={
            "workflow_type": "summarize_and_restructure",
            "llm_type": "claude",
            "prompt": "Explain the benefits and challenges of microservices architecture. Provide detailed analysis.",
            "summarize_instructions": "Create a concise summary with key points in bullet format, organized into 'Benefits' and 'Challenges' sections."
        }
    )

    print("\nSending summarize task to orchestrator...")
    response = await orchestrator.handle_message(summarize_task)
    print(f"\nResponse received:")
    print(f"Success: {response.success}")
    print(f"Summarized Result: {response.result}")

    # Show context
    print("\n" + "=" * 60)
    print("Context State")
    print("=" * 60)
    print(f"Session ID: {orchestrator.context.session_id}")
    print(f"Messages in context: {len(orchestrator.context.messages)}")
    print(f"Shared data keys: {list(orchestrator.context.shared_data.keys())}")

    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
