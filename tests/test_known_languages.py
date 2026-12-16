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

"""Tests for getting the expected langauge of some content."""

from unittest.mock import patch

from copyright_checker.known_languages import KnownLanguages, guesstimate_language


class TestGuesstimateLanguage:
    def test_no_heuristics_returns_none(self, tmp_path):
        path = tmp_path / "no_heuristics"
        path.write_text("")
        with patch(
            "src.copyright_checker.known_languages.codelang_detect.detect",
            return_value="unknown",
        ):
            assert guesstimate_language(path) is None

    def test_codelang_is_used(self, tmp_path):
        path = tmp_path / "no_heuristics"
        path.write_text("")
        with patch(
            "src.copyright_checker.known_languages.codelang_detect.detect", return_value="cpp"
        ):
            assert guesstimate_language(path) is KnownLanguages.C_STYLE

    def test_extension_is_used(self, tmp_path):
        path = tmp_path / "no_heuristics.py"
        path.write_text("")
        with patch(
            "src.copyright_checker.known_languages.codelang_detect.detect",
            return_value="unknown",
        ):
            assert guesstimate_language(path) is KnownLanguages.PYTHON

    def test_codelang_is_preferred(self, tmp_path):
        path = tmp_path / "no_heuristics.py"
        path.write_text("")
        with patch(
            "src.copyright_checker.known_languages.codelang_detect.detect", return_value="cpp"
        ):
            assert guesstimate_language(path) is KnownLanguages.C_STYLE

    def test_unknown_codelang_uses_file_extension(self, tmp_path):
        path = tmp_path / "no_heuristics.py"
        path.write_text("")
        with patch(
            "src.copyright_checker.known_languages.codelang_detect.detect", return_value="rb"
        ):
            assert guesstimate_language(path) is KnownLanguages.PYTHON
