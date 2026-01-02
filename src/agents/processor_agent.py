"""
Agents for processing and transforming data
"""
from typing import Dict, Any, Optional, List
import json
import uuid

from src.agents.base_agent import BaseAgent
from src.agents.llm_agent import ClaudeAgent
from src.models.message import Message, ResponseMessage


class JsonProcessorAgent(BaseAgent):
    """
    Agent that processes and transforms JSON data
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None
    ):
        """
        Initialize JSON Processor Agent

        Args:
            agent_id: Unique identifier
            name: Agent name
        """
        super().__init__(agent_id, name or "JsonProcessorAgent")

    async def process(self, message: Message) -> ResponseMessage:
        """
        Process JSON data

        Args:
            message: Input message containing JSON data

        Returns:
            Response with processed JSON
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
        Process JSON data based on operation type

        Args:
            task_data: Contains 'operation', 'data', and optional parameters

        Returns:
            Processed JSON data
        """
        operation = task_data.get("operation", "passthrough")
        data = task_data.get("data", {})

        if operation == "extract":
            # Extract specific fields
            fields = task_data.get("fields", [])
            return self._extract_fields(data, fields)

        elif operation == "transform":
            # Apply transformations
            transformations = task_data.get("transformations", {})
            return self._apply_transformations(data, transformations)

        elif operation == "merge":
            # Merge multiple JSON objects
            objects = task_data.get("objects", [])
            return self._merge_objects(objects)

        elif operation == "filter":
            # Filter data based on conditions
            conditions = task_data.get("conditions", {})
            return self._filter_data(data, conditions)

        else:
            # Passthrough
            return data

    def _extract_fields(self, data: Dict[str, Any], fields: List[str]) -> Dict[str, Any]:
        """Extract specific fields from JSON"""
        result = {}
        for field in fields:
            if "." in field:
                # Nested field
                parts = field.split(".")
                value = data
                for part in parts:
                    value = value.get(part, {}) if isinstance(value, dict) else {}
                result[field] = value
            else:
                result[field] = data.get(field)
        return result

    def _apply_transformations(
        self, data: Dict[str, Any], transformations: Dict[str, str]
    ) -> Dict[str, Any]:
        """Apply transformations to JSON data"""
        result = data.copy()
        for key, transform in transformations.items():
            if transform == "uppercase" and key in result:
                result[key] = str(result[key]).upper()
            elif transform == "lowercase" and key in result:
                result[key] = str(result[key]).lower()
            elif transform == "strip" and key in result:
                result[key] = str(result[key]).strip()
        return result

    def _merge_objects(self, objects: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Merge multiple JSON objects"""
        result = {}
        for obj in objects:
            result.update(obj)
        return result

    def _filter_data(
        self, data: Dict[str, Any], conditions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Filter data based on conditions"""
        result = {}
        for key, value in data.items():
            if key in conditions:
                if value == conditions[key]:
                    result[key] = value
            else:
                result[key] = value
        return result


class SummarizerAgent(BaseAgent):
    """
    Agent that summarizes and restructures JSON data using LLM
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        llm_agent: Optional[ClaudeAgent] = None
    ):
        """
        Initialize Summarizer Agent

        Args:
            agent_id: Unique identifier
            name: Agent name
            llm_agent: LLM agent to use for summarization (defaults to Claude)
        """
        super().__init__(agent_id, name or "SummarizerAgent")
        self.llm_agent = llm_agent or ClaudeAgent(
            name="SummarizerLLM",
            system_prompt=(
                "You are a data summarization expert. "
                "Your task is to summarize and restructure JSON data into a concise, "
                "well-organized format. Always return valid JSON."
            )
        )

    async def process(self, message: Message) -> ResponseMessage:
        """
        Process and summarize JSON data

        Args:
            message: Input message with JSON data to summarize

        Returns:
            Response with summarized JSON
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
        Summarize JSON data using LLM

        Args:
            task_data: Contains 'data' to summarize and optional 'instructions'

        Returns:
            Summarized and restructured JSON
        """
        data = task_data.get("data", {})
        instructions = task_data.get("instructions", "Summarize this data concisely")

        # Create a task for the LLM agent
        llm_task = Message(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=self.llm_agent.agent_id,
            content={
                "prompt": f"{instructions}\n\nData to summarize:\n{json.dumps(data, indent=2)}\n\nProvide a summarized and restructured version as valid JSON.",
                "context": task_data.get("context", {})
            }
        )

        # Get response from LLM
        response = await self.llm_agent.handle_message(llm_task)

        return response.result


class AggregatorAgent(BaseAgent):
    """
    Agent that aggregates results from multiple agents
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None
    ):
        """
        Initialize Aggregator Agent

        Args:
            agent_id: Unique identifier
            name: Agent name
        """
        super().__init__(agent_id, name or "AggregatorAgent")

    async def process(self, message: Message) -> ResponseMessage:
        """
        Aggregate multiple results

        Args:
            message: Input message with multiple results

        Returns:
            Response with aggregated data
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
        Aggregate results from multiple sources

        Args:
            task_data: Contains 'results' list and 'aggregation_type'

        Returns:
            Aggregated JSON data
        """
        results = task_data.get("results", [])
        aggregation_type = task_data.get("aggregation_type", "merge")

        if aggregation_type == "merge":
            # Merge all results into one
            aggregated = {}
            for result in results:
                aggregated.update(result)
            return aggregated

        elif aggregation_type == "list":
            # Keep results as a list
            return {"aggregated_results": results}

        elif aggregation_type == "structured":
            # Create structured aggregation with metadata
            return {
                "total_results": len(results),
                "results": results,
                "timestamp": str(uuid.uuid4())
            }

        else:
            return {"results": results}
