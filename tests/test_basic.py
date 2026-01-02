"""
Basic tests for the multi-agent system
"""
import pytest
import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents.base_agent import BaseAgent
from src.agents.processor_agent import JsonProcessorAgent
from src.models.message import Message, MessageType
from src.models.agent_state import AgentStatus


class MockAgent(BaseAgent):
    """Mock agent for testing"""

    async def process(self, message: Message):
        from src.models.message import ResponseMessage
        import uuid

        return ResponseMessage(
            id=str(uuid.uuid4()),
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": "mock_response"},
            task_id=message.id,
            result={"mock": "data"},
            success=True
        )

    async def _execute_task(self, task_data):
        return {"mock": "data"}


class TestBaseAgent:
    """Test BaseAgent functionality"""

    def test_agent_initialization(self):
        """Test agent initialization"""
        agent = MockAgent(name="TestAgent")
        assert agent.name == "TestAgent"
        assert agent.state.status == AgentStatus.IDLE
        assert agent.agent_id is not None

    def test_agent_status_update(self):
        """Test agent status updates"""
        agent = MockAgent(name="TestAgent")
        agent.update_status(AgentStatus.BUSY, "task-123")

        assert agent.state.status == AgentStatus.BUSY
        assert agent.state.current_task == "task-123"

    @pytest.mark.asyncio
    async def test_agent_message_handling(self):
        """Test agent message handling"""
        agent = MockAgent(name="TestAgent")
        message = Message(
            id="test-msg-1",
            type=MessageType.TASK,
            sender="user",
            receiver=agent.agent_id,
            content={"test": "data"}
        )

        response = await agent.handle_message(message)
        assert response.success == True
        assert agent.state.status == AgentStatus.IDLE


class TestJsonProcessorAgent:
    """Test JsonProcessorAgent functionality"""

    @pytest.mark.asyncio
    async def test_extract_fields(self):
        """Test field extraction"""
        agent = JsonProcessorAgent()

        message = Message(
            id="test-extract-1",
            type=MessageType.TASK,
            sender="user",
            receiver=agent.agent_id,
            content={
                "operation": "extract",
                "data": {
                    "name": "John",
                    "age": 30,
                    "email": "john@example.com"
                },
                "fields": ["name", "email"]
            }
        )

        response = await agent.handle_message(message)
        assert response.success == True
        assert "name" in response.result
        assert "email" in response.result
        assert "age" not in response.result

    @pytest.mark.asyncio
    async def test_merge_objects(self):
        """Test object merging"""
        agent = JsonProcessorAgent()

        message = Message(
            id="test-merge-1",
            type=MessageType.TASK,
            sender="user",
            receiver=agent.agent_id,
            content={
                "operation": "merge",
                "objects": [
                    {"a": 1, "b": 2},
                    {"c": 3, "d": 4}
                ]
            }
        )

        response = await agent.handle_message(message)
        assert response.success == True
        assert response.result == {"a": 1, "b": 2, "c": 3, "d": 4}


class TestMessageModels:
    """Test message models"""

    def test_message_creation(self):
        """Test message creation"""
        message = Message(
            id="msg-1",
            type=MessageType.TASK,
            sender="user",
            receiver="agent-1",
            content={"data": "test"}
        )

        assert message.id == "msg-1"
        assert message.type == MessageType.TASK
        assert message.sender == "user"
        assert message.receiver == "agent-1"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
