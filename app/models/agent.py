"""Agent and pipeline state models."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentType(str, Enum):
    RETRIEVER = "retriever"
    REVIEWER = "reviewer"
    TEST = "test"
    FIX = "fix"
    VERIFIER = "verifier"
    REPORTER = "reporter"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentTask(BaseModel):
    """Represents a single agent task in the pipeline."""

    task_id: str
    agent_type: AgentType
    status: TaskStatus = TaskStatus.PENDING

    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Results
    result: Optional[Any] = None
    error: Optional[str] = None

    # Context passed between agents
    input_data: dict[str, Any] = Field(default_factory=dict)
    output_data: dict[str, Any] = Field(default_factory=dict)

    @property
    def duration_seconds(self) -> Optional[float]:
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class PipelineState(BaseModel):
    """Tracks the state of an entire review pipeline for a PR."""

    pipeline_id: str
    pr_number: int
    repo_full_name: str

    # Pipeline status
    status: TaskStatus = TaskStatus.PENDING
    current_step: Optional[str] = None
    error: Optional[str] = None

    # Tasks in order
    tasks: list[AgentTask] = Field(default_factory=list)

    # Shared context between agents
    context: dict[str, Any] = Field(default_factory=dict)

    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    def add_task(self, agent_type: AgentType, input_data: dict[str, Any] = None) -> AgentTask:
        """Add a new task to the pipeline."""
        task = AgentTask(
            task_id=f"{self.pipeline_id}_{agent_type.value}",
            agent_type=agent_type,
            input_data=input_data or {},
        )
        self.tasks.append(task)
        return task

    def get_task(self, agent_type: AgentType) -> Optional[AgentTask]:
        """Get task by agent type."""
        for task in self.tasks:
            if task.agent_type == agent_type:
                return task
        return None

    def update_context(self, key: str, value: Any) -> None:
        """Update shared context."""
        self.context[key] = value
