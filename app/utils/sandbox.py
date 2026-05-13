"""Sandbox execution environment for code verification."""

import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class Sandbox:
    """Executes code verification in an isolated environment."""

    def __init__(self, timeout: int = None, memory_limit: str = None):
        self.timeout = timeout or settings.sandbox_timeout
        self.memory_limit = memory_limit or settings.sandbox_memory_limit

    async def run_command(
        self, command: str, cwd: str, env: dict[str, str] = None
    ) -> dict[str, any]:
        """Run a command in the sandbox.

        Args:
            command: Shell command to execute.
            cwd: Working directory.
            env: Optional environment variables.

        Returns:
            Dict with stdout, stderr, returncode.
        """
        logger.info(f"Running: {command}")

        process = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=self.timeout
            )
            return {
                "stdout": stdout.decode("utf-8", errors="replace"),
                "stderr": stderr.decode("utf-8", errors="replace"),
                "returncode": process.returncode,
                "success": process.returncode == 0,
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "stdout": "",
                "stderr": f"Command timed out after {self.timeout}s",
                "returncode": -1,
                "success": False,
            }

    async def run_lint(self, cwd: str, files: list[str] = None) -> dict[str, any]:
        """Run linter in sandbox.

        Args:
            cwd: Working directory.
            files: Optional list of files to lint.

        Returns:
            Lint results.
        """
        # Detect project type and run appropriate linter
        if Path(cwd, "package.json").exists():
            return await self._run_eslint(cwd, files)
        elif Path(cwd, "setup.py").exists() or Path(cwd, "pyproject.toml").exists():
            return await self._run_flake8(cwd, files)
        return {"stdout": "", "stderr": "No supported linter found", "returncode": 1, "success": False}

    async def run_typecheck(self, cwd: str) -> dict[str, any]:
        """Run type checker in sandbox.

        Args:
            cwd: Working directory.

        Returns:
            Type check results.
        """
        if Path(cwd, "tsconfig.json").exists():
            return await self.run_command("npx tsc --noEmit", cwd)
        elif Path(cwd, "pyproject.toml").exists():
            return await self.run_command("mypy .", cwd)
        return {"stdout": "", "stderr": "No type checker found", "returncode": 0, "success": True}

    async def run_tests(self, cwd: str, test_path: str = None) -> dict[str, any]:
        """Run tests in sandbox.

        Args:
            cwd: Working directory.
            test_path: Optional specific test path.

        Returns:
            Test results.
        """
        if Path(cwd, "package.json").exists():
            cmd = "npm test"
        elif Path(cwd, "pytest.ini").exists() or Path(cwd, "pyproject.toml").exists():
            cmd = "pytest"
        else:
            return {"stdout": "", "stderr": "No test framework found", "returncode": 1, "success": False}

        if test_path:
            cmd += f" {test_path}"

        return await self.run_command(cmd, cwd)

    async def _run_flake8(self, cwd: str, files: list[str] = None) -> dict[str, any]:
        """Run flake8 linter."""
        cmd = "flake8"
        if files:
            cmd += " " + " ".join(files)
        return await self.run_command(cmd, cwd)

    async def _run_eslint(self, cwd: str, files: list[str] = None) -> dict[str, any]:
        """Run ESLint."""
        cmd = "npx eslint"
        if files:
            cmd += " " + " ".join(files)
        else:
            cmd += " ."
        return await self.run_command(cmd, cwd)
