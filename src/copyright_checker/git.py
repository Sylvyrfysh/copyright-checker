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

"""git utilities.

This program attempts to determine the modification date of a file based on information
from git. If a file is determined to be staged, we want to set the "last modified year"
to check or update as the current year. If the file is unstaged, we want to check with
the last year, as it is assumed that this program was used to already have a valid
copyright date string in the files. A further, standalone program or extensive mode may
validate or fix all known years of commits.
"""

import datetime
import subprocess
from pathlib import Path


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    """A git wrapper. Intentionally lets subprocess errors bubble up."""
    return subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
        timeout=5,
    )


def is_file_staged(path: Path) -> bool:
    """Returns true if the *path* is staged in git.

    This is used to use the current year as the file modification date, so that
    changes to be made don't pick up the year of the last committed change.
    """

    cwd = path.parent.absolute()
    r = _git(["diff", "--cached", "--name-only", "--", path.name], cwd)
    r.check_returncode()

    return bool(r.stdout.strip())


def get_last_commit_year(path: Path) -> int | None:
    """Returns the last commit year from the *path*, or None if the path has not been
    committed yet.
    """
    cwd = path.parent
    has_commits = _git(
        ["rev-parse", "HEAD"],
        cwd,
    )
    if has_commits.returncode == 128:
        return None

    r = _git(
        ["log", "-1", "--format=%cs", "--", str(path)],
        cwd,
    )
    r.check_returncode()

    output = r.stdout.strip()
    if not output:
        return None

    # Format is "YYYY-MM-DD"
    return int(output[:4])


def _get_current_year() -> int:
    """Mockable helper."""
    return datetime.date.today().year  # pragma: no cover


def get_expected_copyright_year(path: Path) -> int | None:
    """Use information from git to get the last expected copyright year from *file*, or
    None if the file isn't staged and isn't committed.
    """
    if is_file_staged(path):
        return _get_current_year()
    return get_last_commit_year(path)
