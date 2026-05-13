"""Diff parsing utilities."""

import re
from typing import Optional

from app.models.pr import PRDiff, PRFile


class DiffParser:
    """Parses unified diff format into structured data."""

    @staticmethod
    def parse(raw_diff: str) -> PRDiff:
        """Parse raw unified diff into PRDiff.

        Args:
            raw_diff: Raw unified diff string.

        Returns:
            Parsed PRDiff object.
        """
        files = []
        current_file = None
        current_patch_lines = []

        for line in raw_diff.split("\n"):
            # New file header
            if line.startswith("diff --git"):
                if current_file:
                    current_file.patch = "\n".join(current_patch_lines)
                    files.append(current_file)
                current_file = DiffParser._parse_file_header(line)
                current_patch_lines = [line]
            elif current_file:
                current_patch_lines.append(line)

        # Don't forget the last file
        if current_file:
            current_file.patch = "\n".join(current_patch_lines)
            files.append(current_file)

        # Calculate stats
        total_additions = sum(f.additions for f in files)
        total_deletions = sum(f.deletions for f in files)

        return PRDiff(
            files=files,
            total_additions=total_additions,
            total_deletions=total_deletions,
            total_files=len(files),
        )

    @staticmethod
    def _parse_file_header(line: str) -> PRFile:
        """Parse file header from diff line."""
        # Extract file path from: diff --git a/path b/path
        match = re.search(r"b/(.+)$", line)
        path = match.group(1) if match else "unknown"

        return PRFile(
            path=path,
            status="modified",  # Will be updated if we see rename/copy headers
            additions=0,
            deletions=0,
            changes=0,
        )

    @staticmethod
    def parse_hunk_header(line: str) -> tuple[int, int]:
        """Parse @@ -a,b +c,d @@ hunk header.

        Returns:
            Tuple of (start_line, num_lines) for the new file.
        """
        match = re.search(r"\+(\d+)(?:,(\d+))?", line)
        if match:
            start = int(match.group(1))
            count = int(match.group(2)) if match.group(2) else 1
            return start, count
        return 0, 0

    @staticmethod
    def extract_changed_lines(patch: str) -> list[int]:
        """Extract line numbers that were changed (added or modified).

        Args:
            patch: Unified diff patch string.

        Returns:
            List of line numbers in the new file.
        """
        lines = []
        current_line = 0

        for line in patch.split("\n"):
            if line.startswith("@@"):
                _, current_line = DiffParser.parse_hunk_header(line)
            elif line.startswith("+") and not line.startswith("+++"):
                lines.append(current_line)
                current_line += 1
            elif not line.startswith("-"):
                current_line += 1

        return lines
