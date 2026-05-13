"""ReporterAgent - Generates PR comments and reports."""

from typing import Any

from app.agents.base import BaseAgent
from app.models.agent import AgentType, PipelineState
from app.models.review import ReviewResult, RiskLevel


class ReporterAgent(BaseAgent):
    """Generates structured PR comments and reports.

    Responsibilities:
    - Format review findings as PR comments
    - Include file paths, line numbers, risk levels
    - Link to evidence (logs, scans, docs)
    - Separate auto-fixable vs human-review items
    """

    def __init__(self, llm):
        super().__init__(llm, AgentType.REPORTER)

    async def run(self, pipeline: PipelineState) -> dict[str, Any]:
        """Execute report generation.

        Returns:
            Dict containing:
            - review_result: Complete ReviewResult object
            - pr_comment: Formatted PR comment markdown
            - summary: Brief summary for commit status
        """
        pr_info = self.get_context(pipeline, "pr_info")
        review_comments = self.get_context(pipeline, "review_comments", [])
        test_suggestions = self.get_context(pipeline, "test_suggestions", [])
        patches = self.get_context(pipeline, "patches", [])
        verification = self.get_context(pipeline, "verification_results", {})

        if not pr_info:
            raise ValueError("PR info must be in pipeline context")

        # Build review result
        review_result = ReviewResult(
            pr_number=pr_info.pr_number,
            repo_full_name=pr_info.repo_full_name,
            overall_risk=self._calculate_overall_risk(review_comments),
            summary=await self._generate_summary(review_comments, test_suggestions),
            comments=review_comments,
            test_suggestions=test_suggestions,
        )
        review_result.calculate_counts()

        # Determine if PR should be approved
        review_result.approved = self._should_approve(review_result, verification)

        # Generate formatted PR comment
        pr_comment = await self._format_pr_comment(
            review_result, patches, verification
        )

        # Generate brief summary
        summary = self._generate_brief_summary(review_result)

        return {
            "review_result": review_result,
            "pr_comment": pr_comment,
            "summary": summary,
        }

    def _calculate_overall_risk(self, comments: list) -> RiskLevel:
        """Calculate overall risk level from comments."""
        if not comments:
            return RiskLevel.INFO

        risk_order = [
            RiskLevel.CRITICAL,
            RiskLevel.HIGH,
            RiskLevel.MEDIUM,
            RiskLevel.LOW,
            RiskLevel.INFO,
        ]

        for risk in risk_order:
            if any(c.risk_level == risk for c in comments):
                return risk

        return RiskLevel.INFO

    async def _generate_summary(
        self, comments: list, test_suggestions: list
    ) -> str:
        """Generate human-readable summary."""
        # TODO: Use LLM to generate summary
        return "Review completed."

    def _should_approve(self, result: ReviewResult, verification: dict) -> bool:
        """Determine if PR should be auto-approved."""
        # Don't approve if there are critical/high issues
        if result.critical_count > 0 or result.high_count > 0:
            return False

        # Don't approve if verification failed
        if not verification.get("all_passed", False):
            return False

        return True

    async def _format_pr_comment(
        self, result: ReviewResult, patches: list, verification: dict
    ) -> str:
        """Format review as PR comment markdown."""
        # TODO: Implement detailed formatting
        return f"""## RepoPilot Code Review

### Summary
{result.summary}

### Risk Level: {result.overall_risk.value.upper()}

### Findings
- Critical: {result.critical_count}
- High: {result.high_count}
- Medium: {result.medium_count}
- Low: {result.low_count}

### Status
{'Approved' if result.approved else 'Changes Requested'}
"""

    def _generate_brief_summary(self, result: ReviewResult) -> str:
        """Generate brief summary for commit status."""
        return (
            f"{result.total_issues} issues found: "
            f"{result.critical_count} critical, {result.high_count} high, "
            f"{result.medium_count} medium, {result.low_count} low"
        )
