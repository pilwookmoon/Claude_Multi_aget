"""
LLM-based agents (Claude and Ollama)
"""
from typing import Dict, Any, Optional, List
import json
import uuid
from anthropic import Anthropic
import requests

from src.agents.base_agent import BaseAgent
from src.models.message import Message, ResponseMessage, TaskMessage
from src.config.settings import settings


class ClaudeAgent(BaseAgent):
    """
    Agent that uses Claude API for processing
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None
    ):
        """
        Initialize Claude Agent

        Args:
            agent_id: Unique identifier
            name: Agent name
            model: Claude model to use
            system_prompt: System prompt for Claude
        """
        super().__init__(agent_id, name or "ClaudeAgent")
        self.model = model or settings.claude_model
        self.system_prompt = system_prompt or "You are a helpful AI assistant that processes tasks and returns results in JSON format."

        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.conversation_history: List[Dict[str, str]] = []

    async def process(self, message: Message) -> ResponseMessage:
        """
        Process message using Claude API

        Args:
            message: Input message

        Returns:
            Response message with Claude's output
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
        Execute task using Claude API

        Args:
            task_data: Task data containing 'prompt' and optional 'context'

        Returns:
            JSON response from Claude
        """
        prompt = task_data.get("prompt", "")
        context = task_data.get("context", {})

        # Build the user message
        user_message = prompt
        if context:
            user_message = f"Context: {json.dumps(context, indent=2)}\n\nTask: {prompt}"

        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })

        try:
            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=settings.claude_max_tokens,
                system=self.system_prompt,
                messages=self.conversation_history
            )

            assistant_message = response.content[0].text

            # Add assistant response to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })

            # Try to parse as JSON, otherwise return as text
            try:
                result = json.loads(assistant_message)
            except json.JSONDecodeError:
                result = {
                    "response": assistant_message,
                    "raw_output": True
                }

            return result

        except Exception as e:
            self.logger.error(f"Error calling Claude API: {str(e)}")
            raise

    def clear_history(self) -> None:
        """Clear conversation history"""
        self.conversation_history = []


class OllamaAgent(BaseAgent):
    """
    Agent that uses Ollama for processing
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        """
        Initialize Ollama Agent

        Args:
            agent_id: Unique identifier
            name: Agent name
            model: Ollama model to use
            system_prompt: System prompt
            base_url: Ollama API base URL
        """
        super().__init__(agent_id, name or "OllamaAgent")
        self.model = model or settings.ollama_model
        self.system_prompt = system_prompt or "You are a helpful AI assistant that processes tasks and returns results in JSON format."
        self.base_url = base_url or settings.ollama_base_url
        self.conversation_history: List[Dict[str, str]] = []

    async def process(self, message: Message) -> ResponseMessage:
        """
        Process message using Ollama

        Args:
            message: Input message

        Returns:
            Response message with Ollama's output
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
        Execute task using Ollama API

        Args:
            task_data: Task data containing 'prompt' and optional 'context'

        Returns:
            JSON response from Ollama
        """
        prompt = task_data.get("prompt", "")
        context = task_data.get("context", {})

        # Build the user message
        user_message = prompt
        if context:
            user_message = f"Context: {json.dumps(context, indent=2)}\n\nTask: {prompt}"

        try:
            # Call Ollama API
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": f"{self.system_prompt}\n\n{user_message}",
                    "stream": False
                },
                timeout=settings.default_agent_timeout
            )
            response.raise_for_status()

            result_text = response.json().get("response", "")

            # Try to parse as JSON, otherwise return as text
            try:
                result = json.loads(result_text)
            except json.JSONDecodeError:
                result = {
                    "response": result_text,
                    "raw_output": True
                }

            return result

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error calling Ollama API: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error: {str(e)}")
            raise

    def clear_history(self) -> None:
        """Clear conversation history"""
        self.conversation_history = []
