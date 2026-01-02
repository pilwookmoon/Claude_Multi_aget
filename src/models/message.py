"""
Message models for agent communication
"""
from typing import Any, Dict, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class MessageType(str, Enum):
    """Types of messages in the system"""
    TASK = "task"
    RESPONSE = "response"
    ERROR = "error"
    STATUS = "status"


class Message(BaseModel):
    """Base message model for agent communication"""
    id: str = Field(description="Unique message identifier")
    type: MessageType = Field(description="Type of the message")
    sender: str = Field(description="Agent ID that sent the message")
    receiver: Optional[str] = Field(None, description="Target agent ID (None for broadcast)")
    content: Dict[str, Any] = Field(description="Message payload")
    timestamp: datetime = Field(default_factory=datetime.now)
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class TaskMessage(Message):
    """Message for task assignment"""
    type: MessageType = MessageType.TASK
    task_id: str = Field(description="Unique task identifier")
    priority: int = Field(default=0, description="Task priority (higher = more important)")


class ResponseMessage(Message):
    """Message for task response"""
    type: MessageType = MessageType.RESPONSE
    task_id: str = Field(description="Related task identifier")
    result: Dict[str, Any] = Field(description="Task result in JSON format")
    success: bool = Field(description="Whether the task succeeded")


class ErrorMessage(Message):
    """Message for error reporting"""
    type: MessageType = MessageType.ERROR
    error_code: str = Field(description="Error code")
    error_message: str = Field(description="Error description")
    traceback: Optional[str] = Field(None, description="Error traceback")
