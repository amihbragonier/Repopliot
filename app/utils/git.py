"""Git operations client."""

import logging
import tempfile
from pathlib import Path
from typing import Optional

import git

logger = logging.getLogger(__name__)


class GitClient:
    """Handles git operations for repository access."""

    def __init__(self, repo_url: str, token: Optional[str] = None):
        self.repo_url = repo_url
        self.token = token
        self._repo: Optional[git.Repo] = None
        self._temp_dir: Optional[str] = None

    @property
    def repo(self) -> git.Repo:
        """Get or clone the repository."""
        if self._repo is None:
            self._temp_dir = tempfile.mkdtemp(prefix="repopilot_")
            url = self._get_authenticated_url()
            logger.info(f"Cloning {self.repo_url}")
            self._repo = git.Repo.clone_from(url, self._temp_dir)
        return self._repo

    def _get_authenticated_url(self) -> str:
        """Get URL with authentication token if provided."""
        if not self.token:
            return self.repo_url
        # Insert token into URL
        if self.repo_url.startswith("https://"):
            return self.repo_url.replace("https://", f"https://x-access-token:{self.token}@")
        return self.repo_url

    def checkout(self, ref: str) -> None:
        """Checkout a specific ref (branch, tag, commit)."""
        logger.info(f"Checking out {ref}")
        self.repo.git.checkout(ref)

    def get_diff(self, base: str, head: str) -> str:
        """Get diff between two refs.

        Args:
            base: Base ref (e.g., main branch).
            head: Head ref (e.g., PR branch).

        Returns:
            Unified diff string.
        """
        return self.repo.git.diff(base, head)

    def get_file_content(self, ref: str, file_path: str) -> Optional[str]:
        """Get file content at a specific ref.

        Args:
            ref: Git ref (branch, tag, commit).
            file_path: Path to the file.

        Returns:
            File content or None if not found.
        """
        try:
            blob = self.repo.commit(ref).tree / file_path
            return blob.data_stream.read().decode("utf-8")
        except (KeyError, UnicodeDecodeError):
            return None

    def get_changed_files(self, base: str, head: str) -> list[str]:
        """Get list of changed files between two refs."""
        diff = self.repo.commit(base).diff(self.repo.commit(head))
        return [item.a_path or item.b_path for item in diff]

    def cleanup(self) -> None:
        """Clean up temporary directory."""
        import shutil
        if self._temp_dir:
            shutil.rmtree(self._temp_dir, ignore_errors=True)
            self._temp_dir = None
            self._repo = None
