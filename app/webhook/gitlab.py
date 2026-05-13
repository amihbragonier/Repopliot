"""GitLab webhook handler."""

import hashlib
import hmac
import logging

from fastapi import APIRouter, Header, HTTPException, Request

from app.config import settings
from app.models.pr import PRInfo
from app.tasks.review import process_pr_review

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook/gitlab", tags=["gitlab"])


def verify_signature(payload: bytes, token: str) -> bool:
    """Verify GitLab webhook token."""
    if not settings.gitlab_webhook_secret:
        return True
    return hmac.compare_digest(settings.gitlab_webhook_secret, token)


@router.post("/mr")
async def handle_mr_webhook(
    request: Request,
    x_gitlab_token: str = Header(None),
    x_gitlab_event: str = Header(None),
):
    """Handle GitLab merge request webhook events."""
    body = await request.body()

    # Verify token
    if x_gitlab_token and not verify_signature(body, x_gitlab_token):
        raise HTTPException(status_code=401, detail="Invalid token")

    payload = await request.json()

    # Only process merge request events
    if x_gitlab_event != "Merge Request Hook":
        return {"status": "ignored", "reason": "not a MR event"}

    attrs = payload["object_attributes"]
    action = attrs.get("action")

    if action not in ["open", "update", "reopen"]:
        return {"status": "ignored", "reason": f"MR action {action} not handled"}

    # Extract MR info
    project = payload["project"]

    pr_info = PRInfo(
        pr_number=attrs["iid"],
        repo_full_name=project["path_with_namespace"],
        head_sha=attrs["last_commit"]["id"],
        base_sha=attrs.get("target", {}).get("sha", ""),
        head_branch=attrs["source_branch"],
        base_branch=attrs["target_branch"],
        title=attrs["title"],
        description=attrs.get("description"),
        author=payload["user"]["username"],
        created_at=attrs["created_at"],
        updated_at=attrs["updated_at"],
        platform="gitlab",
        platform_pr_id=attrs["id"],
        linked_issues=_extract_linked_issues(attrs.get("description", "")),
        labels=[l["title"] for l in payload.get("labels", [])],
        clone_url=project.get("http_url_to_repo"),
        default_branch=project.get("default_branch", "main"),
    )

    # Trigger async review
    task = process_pr_review.delay(pr_info.model_dump())

    return {
        "status": "accepted",
        "task_id": task.id,
        "pr_number": pr_info.pr_number,
    }


def _extract_linked_issues(body: str) -> list[int]:
    """Extract linked issue numbers from MR body."""
    import re
    patterns = [
        r"(?:close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved)\s+#(\d+)",
        r"#(\d+)",
    ]
    issues = []
    for pattern in patterns:
        matches = re.findall(pattern, body or "", re.IGNORECASE)
        issues.extend(int(m) for m in matches)
    return list(set(issues))
