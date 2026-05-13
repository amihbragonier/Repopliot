"""Webhook handlers for GitHub and GitLab."""

from app.webhook.github import router as github_router
from app.webhook.gitlab import router as gitlab_router

__all__ = ["github_router", "gitlab_router"]
