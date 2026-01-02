"""
Orchestrator Agent - Manages context and coordinates between agents
"""
from typing import Dict, Any, Optional, List
import uuid
import asyncio
from datetime import datetime

from src.agents.base_agent import BaseAgent
from src.models.message import Message, ResponseMessage, TaskMessage
from src.models.agent_state import ContextState


class OrchestratorAgent(BaseAgent):
    """
    Orchestrator that manages the overall context and coordinates agent interactions

    The orchestrator:
    1. Maintains global context state
    2. Routes tasks to appropriate agents
    3. Aggregates results from multiple agents
    4. Manages the workflow between agents
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        session_id: Optional[str] = None
    ):
        """
        Initialize Orchestrator Agent

        Args:
            agent_id: Unique identifier
            name: Agent name
            session_id: Session identifier for context
        """
        super().__init__(agent_id, name or "OrchestratorAgent")
        self.session_id = session_id or str(uuid.uuid4())
        self.context = ContextState(session_id=self.session_id)
        self.registered_agents: Dict[str, BaseAgent] = {}
        self.task_history: List[Dict[str, Any]] = []

    def register_agent(self, agent: BaseAgent, agent_type: str) -> None:
        """
        Register an agent with the orchestrator

        Args:
            agent: Agent instance to register
            agent_type: Type/role of the agent (e.g., 'llm', 'processor', 'summarizer')
        """
        self.registered_agents[agent_type] = agent
        self.logger.info(f"Registered agent: {agent.name} as type '{agent_type}'")

    def get_agent(self, agent_type: str) -> Optional[BaseAgent]:
        """
        Get a registered agent by type

        Args:
            agent_type: Type of agent to retrieve

        Returns:
            Agent instance or None
        """
        return self.registered_agents.get(agent_type)

    def update_context(self, key: str, value: Any) -> None:
        """
        Update the global context

        Args:
            key: Context key
            value: Context value
        """
        self.context.update_shared_data(key, value)
        self.logger.info(f"Context updated: {key}")

    def get_context(self, key: Optional[str] = None) -> Any:
        """
        Get context data

        Args:
            key: Specific key to retrieve (None for all data)

        Returns:
            Context value or entire context
        """
        if key:
            return self.context.shared_data.get(key)
        return self.context.shared_data

    async def process(self, message: Message) -> ResponseMessage:
        """
        Process orchestration request

        Args:
            message: Input message with orchestration instructions

        Returns:
            Response with orchestrated results
        """
        task_data = message.content
        result = await self._execute_task(task_data)

        return ResponseMessage(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": result},
            task_id=message.id,
            result=result,
            success=True
        )

    async def _execute_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute orchestration workflow

        Args:
            task_data: Contains workflow definition and parameters

        Returns:
            Final orchestrated result
        """
        workflow_type = task_data.get("workflow_type", "simple")

        if workflow_type == "simple":
            return await self._simple_workflow(task_data)
        elif workflow_type == "pipeline":
            return await self._pipeline_workflow(task_data)
        elif workflow_type == "parallel":
            return await self._parallel_workflow(task_data)
        elif workflow_type == "summarize_and_restructure":
            return await self._summarize_and_restructure_workflow(task_data)
        else:
            raise ValueError(f"Unknown workflow type: {workflow_type}")

    async def _simple_workflow(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simple workflow: Send task to one agent and return result

        Args:
            task_data: Contains 'agent_type' and 'task'

        Returns:
            Agent's response
        """
        agent_type = task_data.get("agent_type")
        task = task_data.get("task", {})

        agent = self.get_agent(agent_type)
        if not agent:
            raise ValueError(f"Agent type '{agent_type}' not registered")

        message = Message(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=agent.agent_id,
            content=task
        )

        response = await agent.handle_message(message)
        self.context.add_message({
            "type": "simple_workflow",
            "agent": agent_type,
            "result": response.result
        })

        return response.result

    async def _pipeline_workflow(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Pipeline workflow: Chain multiple agents sequentially

        Args:
            task_data: Contains 'pipeline' (list of agent steps)

        Returns:
            Final result after all pipeline steps
        """
        pipeline = task_data.get("pipeline", [])
        current_data = task_data.get("initial_data", {})

        for step in pipeline:
            agent_type = step.get("agent_type")
            step_config = step.get("config", {})

            agent = self.get_agent(agent_type)
            if not agent:
                raise ValueError(f"Agent type '{agent_type}' not registered")

            # Prepare task with current data
            task = {**step_config, "data": current_data}
            message = Message(
                id=str(uuid.uuid4()),
                sender=self.agent_id,
                receiver=agent.agent_id,
                content=task
            )

            response = await agent.handle_message(message)
            current_data = response.result

            self.context.add_message({
                "type": "pipeline_step",
                "agent": agent_type,
                "result": current_data
            })

        return current_data

    async def _parallel_workflow(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parallel workflow: Execute multiple agents concurrently

        Args:
            task_data: Contains 'tasks' (list of parallel tasks)

        Returns:
            Aggregated results from all agents
        """
        tasks = task_data.get("tasks", [])
        aggregation_type = task_data.get("aggregation_type", "list")

        # Create tasks for all agents
        agent_tasks = []
        for task in tasks:
            agent_type = task.get("agent_type")
            task_content = task.get("task", {})

            agent = self.get_agent(agent_type)
            if not agent:
                self.logger.warning(f"Agent type '{agent_type}' not registered, skipping")
                continue

            message = Message(
                id=str(uuid.uuid4()),
                sender=self.agent_id,
                receiver=agent.agent_id,
                content=task_content
            )

            agent_tasks.append(agent.handle_message(message))

        # Execute all tasks concurrently
        responses = await asyncio.gather(*agent_tasks, return_exceptions=True)

        # Aggregate results
        results = []
        for i, response in enumerate(responses):
            if isinstance(response, Exception):
                self.logger.error(f"Task {i} failed: {str(response)}")
                results.append({"error": str(response)})
            else:
                results.append(response.result)

        # Aggregate based on type
        if aggregation_type == "merge":
            aggregated = {}
            for result in results:
                if isinstance(result, dict):
                    aggregated.update(result)
            return aggregated
        else:
            return {"results": results}

    async def _summarize_and_restructure_workflow(
        self, task_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Workflow for the specific use case:
        1. LLM agent processes the task and returns JSON
        2. Summarizer agent summarizes and restructures the JSON

        Args:
            task_data: Contains 'prompt', 'llm_type', and 'summarize_instructions'

        Returns:
            Summarized and restructured result
        """
        # Step 1: Get LLM response
        llm_type = task_data.get("llm_type", "claude")
        prompt = task_data.get("prompt", "")
        context_data = task_data.get("context", {})

        llm_agent = self.get_agent(llm_type)
        if not llm_agent:
            raise ValueError(f"LLM agent '{llm_type}' not registered")

        llm_message = Message(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=llm_agent.agent_id,
            content={"prompt": prompt, "context": context_data}
        )

        llm_response = await llm_agent.handle_message(llm_message)
        llm_result = llm_response.result

        # Update context with LLM result
        self.update_context("llm_result", llm_result)

        # Step 2: Summarize and restructure
        summarizer = self.get_agent("summarizer")
        if not summarizer:
            self.logger.warning("Summarizer not registered, returning LLM result directly")
            return llm_result

        summarize_instructions = task_data.get(
            "summarize_instructions",
            "Summarize and restructure this data in a clear, concise format"
        )

        summarizer_message = Message(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=summarizer.agent_id,
            content={
                "data": llm_result,
                "instructions": summarize_instructions,
                "context": self.get_context()
            }
        )

        summarizer_response = await summarizer.handle_message(summarizer_message)
        final_result = summarizer_response.result

        # Update context with final result
        self.update_context("final_result", final_result)

        return final_result

    def get_task_history(self) -> List[Dict[str, Any]]:
        """Get the history of all tasks"""
        return self.task_history

    def get_context_state(self) -> ContextState:
        """Get the current context state"""
        return self.context

    def clear_context(self) -> None:
        """Clear the context state"""
        self.context = ContextState(session_id=self.session_id)
        self.task_history = []
        self.logger.info("Context cleared")
