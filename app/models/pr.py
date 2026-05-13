"""PR-related data models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PRFile(BaseModel):
    """Represents a single file change in a PR."""

    path: str
    status: str  # added, modified, removed, renamed
    additions: int
    deletions: int
    changes: int
    patch: Optional[str] = None  # Raw diff patch


class PRDiff(BaseModel):
    """Parsed diff information."""

    files: list[PRFile]
    total_additions: int
    total_deletions: int
    total_files: int


class PRInfo(BaseModel):
    """Pull Request information extracted from webhook payload."""

    # Identifiers
    pr_number: int
    repo_full_name: str  # owner/repo
    head_sha: str
    base_sha: str
    head_branch: str
    base_branch: str

    # Metadata
    title: str
    description: Optional[str] = None
    author: str
    created_at: datetime
    updated_at: datetime

    # Platform
    platform: str  # github, gitlab
    platform_pr_id: int  # Platform-specific PR/MR ID

    # Related
    linked_issues: list[int] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)

    # Diff
    diff: Optional[PRDiff] = None

    # Repository context
    clone_url: Optional[str] = None
    default_branch: str = "main"
