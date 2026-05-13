"""GitHub webhook handler."""

import hashlib
import hmac
import logging

from fastapi import APIRouter, Header, HTTPException, Request

from app.config import settings
from app.models.pr import PRDiff, PRFile, PRInfo
from app.tasks.review import process_pr_review

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook/github", tags=["github"])


def verify_signature(payload: bytes, signature: str) -> bool:
    """Verify GitHub webhook signature."""
    if not settings.github_webhook_secret:
        return True  # Skip verification if no secret configured

    expected = hmac.new(
        settings.github_webhook_secret.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


@router.post("/pr")
async def handle_pr_webhook(
    request: Request,
    x_hub_signature_256: str = Header(None),
    x_github_event: str = Header(None),
):
    """Handle GitHub pull request webhook events."""
    body = await request.body()

    # Verify signature
    if x_hub_signature_256 and not verify_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()

    # Only process opened/synchronize PR events
    if x_github_event != "pull_request":
        return {"status": "ignored", "reason": "not a PR event"}

    action = payload.get("action")
    if action not in ["opened", "synchronize", "reopened"]:
        return {"status": "ignored", "reason": f"PR action {action} not handled"}

    # Extract PR info
    pr = payload["pull_request"]
    repo = payload["repository"]

    pr_info = PRInfo(
        pr_number=pr["number"],
        repo_full_name=repo["full_name"],
        head_sha=pr["head"]["sha"],
        base_sha=pr["base"]["sha"],
        head_branch=pr["head"]["ref"],
        base_branch=pr["base"]["ref"],
        title=pr["title"],
        description=pr.get("body"),
        author=pr["user"]["login"],
        created_at=pr["created_at"],
        updated_at=pr["updated_at"],
        platform="github",
        platform_pr_id=pr["id"],
        linked_issues=_extract_linked_issues(pr.get("body", "")),
        labels=[l["name"] for l in pr.get("labels", [])],
        clone_url=repo.get("clone_url"),
        default_branch=repo.get("default_branch", "main"),
    )

    # Trigger async review
    task = process_pr_review.delay(pr_info.model_dump())

    return {
        "status": "accepted",
        "task_id": task.id,
        "pr_number": pr_info.pr_number,
    }


def _extract_linked_issues(body: str) -> list[int]:
    """Extract linked issue numbers from PR body."""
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
