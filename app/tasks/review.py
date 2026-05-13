"""Review pipeline task."""

import asyncio
import logging
from typing import Any

from celery import shared_task

from app.agents import (
    FixAgent,
    ReporterAgent,
    RetrieverAgent,
    ReviewerAgent,
    TestAgent,
    VerifierAgent,
)
from app.llm import get_llm
from app.models.agent import AgentType, PipelineState, TaskStatus
from app.models.pr import PRInfo
from app.rag import ContextBuilder, VectorStore

logger = logging.getLogger(__name__)


def _run_async(coro):
    """Run async function in sync context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(bind=True, max_retries=2)
def process_pr_review(self, pr_info_dict: dict[str, Any]) -> dict[str, Any]:
    """Process a PR review through the full pipeline.

    This is the main entry point for the review pipeline.
    It orchestrates all agents in sequence.

    Args:
        pr_info_dict: PR information dictionary.

    Returns:
        Review result dictionary.
    """
    pr_info = PRInfo(**pr_info_dict)
    logger.info(f"Starting review for PR #{pr_info.pr_number} in {pr_info.repo_full_name}")

    # Initialize pipeline
    pipeline = PipelineState(
        pipeline_id=f"{pr_info.repo_full_name}#{pr_info.pr_number}",
        pr_number=pr_info.pr_number,
        repo_full_name=pr_info.repo_full_name,
    )
    pipeline.update_context("pr_info", pr_info)

    try:
        # Run the pipeline
        result = _run_async(_run_pipeline(pipeline))
        logger.info(f"Completed review for PR #{pr_info.pr_number}")
        return result
    except Exception as e:
        logger.error(f"Failed review for PR #{pr_info.pr_number}: {e}")
        raise


async def _run_pipeline(pipeline: PipelineState) -> dict[str, Any]:
    """Execute the review pipeline steps.

    Pipeline steps:
    1. RetrieverAgent - Gather context
    2. ReviewerAgent - Generate review comments
    3. TestAgent - Suggest tests
    4. FixAgent - Generate patches for low-risk issues
    5. VerifierAgent - Verify in sandbox
    6. ReporterAgent - Format final report
    """
    llm = get_llm()
    vectorstore = VectorStore()

    # Step 1: Retrieve context
    logger.info("Step 1: Retrieving context")
    retriever = RetrieverAgent(llm, vectorstore)
    pipeline = await retriever.execute(pipeline)

    # Step 2: Review code
    logger.info("Step 2: Reviewing code")
    reviewer = ReviewerAgent(llm)
    pipeline = await reviewer.execute(pipeline)

    # Step 3: Generate test suggestions
    logger.info("Step 3: Generating test suggestions")
    test_agent = TestAgent(llm)
    pipeline = await test_agent.execute(pipeline)

    # Step 4: Generate fixes for low-risk issues
    logger.info("Step 4: Generating fixes")
    fix_agent = FixAgent(llm)
    pipeline = await fix_agent.execute(pipeline)

    # Step 5: Verify in sandbox
    logger.info("Step 5: Verifying")
    verifier = VerifierAgent(llm)
    pipeline = await verifier.execute(pipeline)

    # Step 6: Generate report
    logger.info("Step 6: Generating report")
    reporter = ReporterAgent(llm)
    pipeline = await reporter.execute(pipeline)

    # Get final result
    reporter_task = pipeline.get_task(AgentType.REPORTER)
    return reporter_task.output_data if reporter_task else {}
