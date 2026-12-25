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

"""Tests for git-based year detection utilities.

This creates real temporary git repositories so the tests exercise the actual
`git` invocations.
"""

import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from copyright_checker.git import (
    get_expected_copyright_year,
    get_last_commit_year,
    is_file_staged,
)


def _git(repo: Path, *args: str, env_extra: dict | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, **(env_extra or {})}
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def _commit_file(repo: Path, rel_path: str, content: str, date: str) -> None:
    """Write *content* to *rel_path*, stage it, and commit with the given ISO date."""
    full = repo / rel_path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content)
    _git(repo, "add", rel_path).check_returncode()
    _git(
        repo,
        "commit",
        "-m",
        f"add {rel_path}",
        env_extra={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date},
    ).check_returncode()


class TestIsFileStaged:
    def test_unstaged_committed_file_is_not_staged(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2025-01-01T00:00:00")
        assert is_file_staged(Path("foo.py")) is False

    def test_modified_and_staged_file_is_staged(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2025-01-01T00:00:00")
        (tmp_git_repo / "foo.py").write_text("# v2\n")
        _git(tmp_git_repo, "add", "foo.py")
        assert is_file_staged(Path("foo.py")) is True

    def test_brand_new_staged_file_is_staged(self, tmp_git_repo):
        """A file that has never been committed but is git-added is staged."""
        # Ensure at least one commit exists so HEAD is valid.
        _commit_file(tmp_git_repo, "seed.py", "# seed\n", "2025-01-01T00:00:00")
        f = tmp_git_repo / "new.py"
        f.write_text("# new\n")
        _git(tmp_git_repo, "add", "new.py")
        assert is_file_staged(Path("new.py")) is True

    def test_brand_new_staged_file_in_empty_repo(self, tmp_git_repo):
        """First-ever file in a repo with no commits at all."""
        f = tmp_git_repo / "first.py"
        f.write_text("# first\n")
        _git(tmp_git_repo, "add", "first.py")
        assert is_file_staged(Path("first.py")) is True

    def test_untracked_file_is_not_staged(self, tmp_git_repo):
        f = tmp_git_repo / "untracked.py"
        f.write_text("# untracked\n")
        assert is_file_staged(Path("untracked.py")) is False

    def test_modified_but_not_staged_is_not_staged(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2025-01-01T00:00:00")
        (tmp_git_repo / "foo.py").write_text("# v2 - not staged\n")
        # Do NOT git add — working tree is dirty but index is clean.
        assert is_file_staged(Path("foo.py")) is False

    def test_only_the_staged_file_is_detected(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "a.py", "# a\n", "2025-01-01T00:00:00")
        _commit_file(tmp_git_repo, "b.py", "# b\n", "2025-01-01T00:00:00")
        (tmp_git_repo / "a.py").write_text("# a modified\n")
        _git(tmp_git_repo, "add", "a.py")
        assert is_file_staged(Path("a.py")) is True
        assert is_file_staged(Path("b.py")) is False


class TestStagedFileYearScenario:
    def test_staged_modification_returns_old_commit_year(self, tmp_git_repo):
        _commit_file(
            tmp_git_repo,
            "file_a.py",
            "# Copyright (c) 2025 ACME Corp. All Rights Reserved.\n",
            "2025-06-01T00:00:00",
        )

        # Sanity check: before staging, log correctly shows 2025.
        assert get_last_commit_year(Path("file_a.py")) == 2025

        # Developer modifies and stages the file in <current year>.
        (tmp_git_repo / "file_a.py").write_text(
            "# Copyright (c) 2025 ACME Corp. All Rights Reserved.\ndef bar(): pass\n"
        )
        _git(tmp_git_repo, "add", "file_a.py")

        # Last commit was still in 2025
        assert get_last_commit_year(Path("file_a.py")) == 2025


class TestGetGitFileYear:
    def test_returns_year_of_last_commit(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2020-03-15T10:00:00")
        assert get_last_commit_year(Path("foo.py")) == 2020

    def test_returns_year_of_most_recent_commit(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2018-01-01T00:00:00")
        _commit_file(tmp_git_repo, "foo.py", "# v2\n", "2022-07-04T00:00:00")
        assert get_last_commit_year(Path("foo.py")) == 2022

    def test_returns_commit_for_staged_and_committed_file(self, tmp_git_repo):
        """Staged file with commit history should return commit year."""
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2020-01-01T00:00:00")
        (tmp_git_repo / "foo.py").write_text("# v2\n")
        _git(tmp_git_repo, "add", "foo.py")
        assert get_last_commit_year(Path("foo.py")) == 2020

    def test_returns_none_for_untracked_file(self, tmp_git_repo):
        untracked = tmp_git_repo / "untracked.py"
        untracked.write_text("# untracked\n")
        assert get_last_commit_year(Path("untracked.py")) is None

    def test_returns_none_for_nonexistent_file(self, tmp_git_repo):
        assert get_last_commit_year(Path("does_not_exist.py")) is None

    # When testing with an off-path RC git, I ran into this. Doesn't hurt to check we
    # pass it through as-is.
    def test_raises_when_git_unavailable(self, tmp_path):
        f = tmp_path / "foo.py"
        f.write_text("# hi\n")
        with (
            patch(
                "copyright_checker.git.subprocess.run",
                side_effect=FileNotFoundError,
            ),
            pytest.raises(FileNotFoundError),
        ):
            get_last_commit_year(Path("foo.py"))

    def test_returns_none_for_staged_but_uncommitted_file(self, tmp_git_repo):
        """File staged in a repo that already has commits."""
        _commit_file(tmp_git_repo, "other.py", "# seed\n", "2020-01-01T00:00:00")
        staged = tmp_git_repo / "staged.py"
        staged.write_text("# staged but not committed\n")
        _git(tmp_git_repo, "add", "staged.py")
        assert get_last_commit_year(Path("staged.py")) is None

    def test_different_files_get_different_years(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "a.py", "# a\n", "2019-01-01T00:00:00")
        _commit_file(tmp_git_repo, "b.py", "# b\n", "2023-06-01T00:00:00")
        assert get_last_commit_year(Path("a.py")) == 2019
        assert get_last_commit_year(Path("b.py")) == 2023

    def test_works_on_file_in_folder(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "dir/foo.py", "# v1\n", "2020-01-01T00:00:00")
        assert get_last_commit_year(Path("dir/foo.py")) == 2020


class TestGetExpectedCopyrightYear:
    def test_returns_year_of_last_commit(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2020-03-15T10:00:00")
        assert get_expected_copyright_year(Path("foo.py")) == 2020

    def test_returns_year_of_most_recent_commit(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2018-01-01T00:00:00")
        _commit_file(tmp_git_repo, "foo.py", "# v2\n", "2022-07-04T00:00:00")
        assert get_expected_copyright_year(Path("foo.py")) == 2022

    def test_returns_staged_for_committed_and_staged_file(self, tmp_git_repo):
        """Staged file with commit history should return commit year."""
        _commit_file(tmp_git_repo, "foo.py", "# v1\n", "2020-01-01T00:00:00")
        (tmp_git_repo / "foo.py").write_text("# v2\n")
        _git(tmp_git_repo, "add", "foo.py")
        with patch("copyright_checker.git._get_current_year", return_value=2026):
            assert get_expected_copyright_year(Path("foo.py")) == 2026

    def test_returns_none_for_untracked_file(self, tmp_git_repo):
        untracked = tmp_git_repo / "untracked.py"
        untracked.write_text("# untracked\n")
        assert get_expected_copyright_year(Path("untracked.py")) is None

    def test_returns_none_for_nonexistent_file(self, tmp_git_repo):
        assert get_expected_copyright_year(Path("does_not_exist.py")) is None

    def test_returns_staged_for_staged_with_other_previous_files(self, tmp_git_repo):
        """File staged in a repo that already has commits."""
        _commit_file(tmp_git_repo, "other.py", "# seed\n", "2020-01-01T00:00:00")
        staged = tmp_git_repo / "staged.py"
        staged.write_text("# staged but not committed\n")
        _git(tmp_git_repo, "add", "staged.py")
        with patch("copyright_checker.git._get_current_year", return_value=2026):
            assert get_expected_copyright_year(Path("staged.py")) == 2026

    def test_different_files_get_different_years(self, tmp_git_repo):
        _commit_file(tmp_git_repo, "a.py", "# a\n", "2019-01-01T00:00:00")
        _commit_file(tmp_git_repo, "b.py", "# b\n", "2023-06-01T00:00:00")
        assert get_expected_copyright_year(Path("a.py")) == 2019
        assert get_expected_copyright_year(Path("b.py")) == 2023
