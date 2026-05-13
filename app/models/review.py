"""Review result data models."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ReviewCategory(str, Enum):
    SECURITY = "security"
    PERFORMANCE = "performance"
    EDGE_CASE = "edge_case"
    MAINTAINABILITY = "maintainability"
    STYLE = "style"
    TESTING = "testing"


class ReviewComment(BaseModel):
    """A single review comment tied to specific code."""

    # Location
    file_path: str
    line_start: int
    line_end: Optional[int] = None

    # Content
    category: ReviewCategory
    risk_level: RiskLevel
    message: str
    suggestion: Optional[str] = None

    # Evidence
    code_context: str  # The actual code being discussed
    evidence_source: str  # Where the conclusion comes from
    evidence_detail: Optional[str] = None

    # Auto-fix
    auto_fixable: bool = False
    patch: Optional[str] = None  # Suggested fix as unified diff


class TestSuggestion(BaseModel):
    """Suggested test case for uncovered code."""

    file_path: str
    function_name: str
    test_type: str  # unit, integration, edge_case, error_case
    test_code: str
    rationale: str


class ReviewResult(BaseModel):
    """Complete review result for a PR."""

    pr_number: int
    repo_full_name: str

    # Summary
    overall_risk: RiskLevel
    summary: str
    approved: bool = False

    # Detailed findings
    comments: list[ReviewComment] = Field(default_factory=list)
    test_suggestions: list[TestSuggestion] = Field(default_factory=list)

    # Statistics
    total_issues: int = 0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0

    # Metadata
    reviewer_agent_version: str = "1.0.0"
    review_duration_seconds: Optional[float] = None

    def calculate_counts(self) -> None:
        """Calculate issue counts from comments."""
        self.total_issues = len(self.comments)
        self.critical_count = sum(
            1 for c in self.comments if c.risk_level == RiskLevel.CRITICAL
        )
        self.high_count = sum(
            1 for c in self.comments if c.risk_level == RiskLevel.HIGH
        )
        self.medium_count = sum(
            1 for c in self.comments if c.risk_level == RiskLevel.MEDIUM
        )
        self.low_count = sum(
            1 for c in self.comments if c.risk_level == RiskLevel.LOW
        )
