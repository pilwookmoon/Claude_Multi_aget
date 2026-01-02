"""
Base Agent interface and implementation
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import uuid
import logging
from datetime import datetime

from src.models.message import Message, ResponseMessage, ErrorMessage
from src.models.agent_state import AgentState, AgentStatus


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system

    All agents must implement:
    - process(): Main processing logic
    - _execute_task(): Task execution logic
    """

    def __init__(self, agent_id: Optional[str] = None, name: Optional[str] = None):
        """
        Initialize base agent

        Args:
            agent_id: Unique identifier (auto-generated if not provided)
            name: Human-readable agent name
        """
        self.agent_id = agent_id or str(uuid.uuid4())
        self.name = name or self.__class__.__name__
        self.state = AgentState(agent_id=self.agent_id)
        self.logger = logging.getLogger(f"{__name__}.{self.name}")

    def get_state(self) -> AgentState:
        """Get current agent state"""
        return self.state

    def update_status(self, status: AgentStatus, task_id: Optional[str] = None) -> None:
        """
        Update agent status

        Args:
            status: New agent status
            task_id: Current task ID (if any)
        """
        self.state.status = status
        self.state.current_task = task_id
        self.state.last_updated = datetime.now()
        self.logger.info(f"Agent {self.name} status updated to {status}")

    @abstractmethod
    async def process(self, message: Message) -> ResponseMessage:
        """
        Process incoming message

        Args:
            message: Incoming message to process

        Returns:
            Response message with results
        """
        pass

    @abstractmethod
    async def _execute_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute specific task logic

        Args:
            task_data: Task data to process

        Returns:
            Task result as JSON dictionary
        """
        pass

    async def handle_message(self, message: Message) -> ResponseMessage:
        """
        Handle incoming message with error handling

        Args:
            message: Message to handle

        Returns:
            Response or error message
        """
        try:
            self.update_status(AgentStatus.BUSY, message.id)
            response = await self.process(message)
            self.update_status(AgentStatus.IDLE)
            return response
        except Exception as e:
            self.logger.error(f"Error processing message: {str(e)}", exc_info=True)
            self.update_status(AgentStatus.ERROR)

            error_msg = ErrorMessage(
                id=str(uuid.uuid4()),
                sender=self.agent_id,
                receiver=message.sender,
                content={"original_message_id": message.id},
                error_code="PROCESSING_ERROR",
                error_message=str(e),
                traceback=None  # Could add traceback.format_exc() if needed
            )
            return error_msg

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.agent_id}, name={self.name}, status={self.state.status})"
