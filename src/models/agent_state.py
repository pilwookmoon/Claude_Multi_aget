"""
Agent state models
"""
from typing import Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class AgentStatus(str, Enum):
    """Agent operational status"""
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


class AgentState(BaseModel):
    """State information for an agent"""
    agent_id: str = Field(description="Unique agent identifier")
    status: AgentStatus = Field(default=AgentStatus.IDLE)
    current_task: str | None = Field(None, description="Current task ID")
    last_updated: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ContextState(BaseModel):
    """Global context state managed by orchestrator"""
    session_id: str = Field(description="Current session identifier")
    messages: List[Dict[str, Any]] = Field(default_factory=list, description="Message history")
    shared_data: Dict[str, Any] = Field(default_factory=dict, description="Shared data between agents")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def add_message(self, message: Dict[str, Any]) -> None:
        """Add a message to the context"""
        self.messages.append(message)
        self.updated_at = datetime.now()

    def update_shared_data(self, key: str, value: Any) -> None:
        """Update shared data"""
        self.shared_data[key] = value
        self.updated_at = datetime.now()

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
