# Copyright (c) 2026 Nick Johnson
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but WITHOUT ANY
# WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
# PARTICULAR PURPOSE.  See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along with this
# program.  If not, see <https://www.gnu.org/licenses/>.

"""Shared pytest fixtures for the test suite."""

import os
import subprocess
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture()
def tmp_git_repo(tmp_path: Path) -> Generator[Path, Any, None]:
    """Create a temporary git repository and return its root path."""
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
        cwd=tmp_path,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        check=True,
        capture_output=True,
        cwd=tmp_path,
    )
    # Prevent signing setups from hanging :)
    subprocess.run(
        ["git", "config", "commit.gpgsign", "false"],
        check=True,
        capture_output=True,
        cwd=tmp_path,
    )

    # pre-commit works in the CWD with relative paths, so mock that
    cwd = os.getcwd()
    os.chdir(tmp_path)

    yield tmp_path

    os.chdir(cwd)
