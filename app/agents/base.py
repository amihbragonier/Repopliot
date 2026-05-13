"""Base agent interface."""

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from app.llm.base import BaseLLM
from app.models.agent import AgentTask, AgentType, PipelineState, TaskStatus

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all agents in the pipeline."""

    def __init__(self, llm: BaseLLM, agent_type: AgentType):
        self.llm = llm
        self.agent_type = agent_type
        self.logger = logging.getLogger(f"repoPilot.{agent_type.value}")

    async def execute(self, pipeline: PipelineState) -> PipelineState:
        """Execute the agent's task within the pipeline.

        This method handles task lifecycle management and delegates
        to the concrete implementation.
        """
        task = pipeline.get_task(self.agent_type)
        if not task:
            task = pipeline.add_task(self.agent_type)

        task.status = TaskStatus.RUNNING
        task.started_at = datetime.utcnow()

        try:
            self.logger.info(f"Starting {self.agent_type.value} agent")
            result = await self.run(pipeline)
            task.output_data = result
            task.status = TaskStatus.COMPLETED
            self.logger.info(f"Completed {self.agent_type.value} agent")
        except Exception as e:
            self.logger.error(f"Failed {self.agent_type.value} agent: {e}")
            task.status = TaskStatus.FAILED
            task.error = str(e)
            raise
        finally:
            task.completed_at = datetime.utcnow()

        return pipeline

    @abstractmethod
    async def run(self, pipeline: PipelineState) -> dict[str, Any]:
        """Implement the agent's core logic.

        Args:
            pipeline: Current pipeline state with context from previous agents.

        Returns:
            Dictionary of output data to be merged into pipeline context.
        """
        pass

    def get_context(self, pipeline: PipelineState, key: str, default: Any = None) -> Any:
        """Get value from pipeline context."""
        return pipeline.context.get(key, default)

    def update_context(self, pipeline: PipelineState, data: dict[str, Any]) -> None:
        """Update pipeline context with agent output."""
        pipeline.context.update(data)
