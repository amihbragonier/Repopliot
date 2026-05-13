"""FixAgent - Generates patches for low-risk issues."""

from typing import Any

from app.agents.base import BaseAgent
from app.models.agent import AgentType, PipelineState
from app.models.review import RiskLevel, ReviewComment


class FixAgent(BaseAgent):
    """Generates fix patches for low-risk review findings.

    Responsibilities:
    - Generate patches only for low-risk issues
    - Create fix branches for review
    - Never auto-fix high/critical issues
    """

    def __init__(self, llm):
        super().__init__(llm, AgentType.FIX)

    async def run(self, pipeline: PipelineState) -> dict[str, Any]:
        """Execute fix generation for low-risk issues.

        Returns:
            Dict containing:
            - patches: List of generated patches
            - fixable_issues: Issues that were fixed
            - skipped_issues: Issues too risky to auto-fix
        """
        review_comments = self.get_context(pipeline, "review_comments", [])
        diff = self.get_context(pipeline, "diff")

        if not review_comments:
            return {"patches": [], "fixable_issues": [], "skipped_issues": []}

        # Separate fixable vs skipped issues
        fixable = []
        skipped = []

        for comment in review_comments:
            if self._is_auto_fixable(comment):
                fixable.append(comment)
            else:
                skipped.append(comment)

        # Generate patches for fixable issues
        patches = await self._generate_patches(fixable, diff)

        return {
            "patches": patches,
            "fixable_issues": fixable,
            "skipped_issues": skipped,
        }

    def _is_auto_fixable(self, comment: ReviewComment) -> bool:
        """Determine if an issue can be auto-fixed."""
        # Only auto-fix low-risk issues
        if comment.risk_level not in [RiskLevel.LOW, RiskLevel.INFO]:
            return False

        # Must have a suggestion
        if not comment.suggestion:
            return False

        # Must be marked as auto-fixable
        return comment.auto_fixable

    async def _generate_patches(
        self, comments: list[ReviewComment], diff
    ) -> list[dict[str, Any]]:
        """Generate patches for fixable issues."""
        patches = []

        for comment in comments:
            try:
                patch = await self._generate_single_patch(comment)
                if patch:
                    patches.append({
                        "file": comment.file_path,
                        "line": comment.line_start,
                        "patch": patch,
                        "issue": comment.message,
                    })
            except Exception as e:
                self.logger.warning(f"Failed to generate patch: {e}")

        return patches

    async def _generate_single_patch(self, comment: ReviewComment) -> str | None:
        """Generate a single patch for a comment."""
        # TODO: Implement patch generation
        # - Use LLM to generate fix
        # - Validate the patch
        # - Return unified diff
        return None
