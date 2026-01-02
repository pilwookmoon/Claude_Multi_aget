"""
Parallel execution example

This example shows:
1. Running multiple agents concurrently
2. Aggregating results from parallel execution
3. Comparing different LLM outputs (if both Claude and Ollama are available)
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents.orchestrator import OrchestratorAgent
from src.agents.llm_agent import ClaudeAgent, OllamaAgent
from src.models.message import Message


async def main():
    """Run parallel execution example"""
    print("=" * 60)
    print("Multi-Agent System - Parallel Execution Example")
    print("=" * 60)

    # Initialize orchestrator
    orchestrator = OrchestratorAgent(name="ParallelOrchestrator")

    # Initialize agents
    agents_initialized = []

    try:
        claude_agent = ClaudeAgent(
            name="ClaudeAnalyzer",
            system_prompt="You are an AI expert. Provide concise analysis in JSON format."
        )
        orchestrator.register_agent(claude_agent, "claude")
        agents_initialized.append("claude")
        print(f"✓ Claude agent registered")
    except ValueError as e:
        print(f"⚠ Claude agent not available: {e}")

    # Note: Ollama might not be available without proper setup
    try:
        ollama_agent = OllamaAgent(
            name="OllamaAnalyzer",
            system_prompt="You are an AI expert. Provide concise analysis in JSON format."
        )
        orchestrator.register_agent(ollama_agent, "ollama")
        agents_initialized.append("ollama")
        print(f"✓ Ollama agent registered")
    except Exception as e:
        print(f"⚠ Ollama agent not available: {e}")

    if not agents_initialized:
        print("\n⚠ No agents available. Please configure at least one LLM.")
        return

    # Create parallel tasks
    tasks_config = []

    if "claude" in agents_initialized:
        tasks_config.append({
            "agent_type": "claude",
            "task": {
                "prompt": "List 3 key advantages of Python for data science. Return as JSON with 'advantages' array."
            }
        })

    if "ollama" in agents_initialized:
        tasks_config.append({
            "agent_type": "ollama",
            "task": {
                "prompt": "List 3 key advantages of Python for data science. Return as JSON with 'advantages' array."
            }
        })

    # If we have at least 2 agents, run parallel comparison
    if len(tasks_config) < 2 and "claude" in agents_initialized:
        # Add another Claude task with different prompt
        tasks_config.append({
            "agent_type": "claude",
            "task": {
                "prompt": "List 3 key challenges of Python for production systems. Return as JSON with 'challenges' array."
            }
        })

    parallel_task = Message(
        id="parallel-1",
        sender="user",
        receiver=orchestrator.agent_id,
        content={
            "workflow_type": "parallel",
            "tasks": tasks_config,
            "aggregation_type": "list"
        }
    )

    print(f"\nExecuting {len(tasks_config)} tasks in parallel...")
    response = await orchestrator.handle_message(parallel_task)

    print(f"\n" + "=" * 60)
    print("Parallel Execution Results")
    print("=" * 60)
    print(f"Success: {response.success}")
    print(f"\nNumber of results: {len(response.result.get('results', []))}")

    for i, result in enumerate(response.result.get('results', []), 1):
        print(f"\nResult {i}:")
        print(f"{result}")

    print("\n" + "=" * 60)
    print("Parallel execution completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
