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

"""Tests for the copyright checker and fixer."""

from unittest.mock import patch

import pytest

from copyright_checker.copyright_processor import (
    CopyrightProcessor,
    _add_year_to_string,
    _format_years,
    _parse_years,
)


class TestParseYears:
    def test_empty(self):
        assert _parse_years("") == []

    def test_only_one_year(self):
        assert _parse_years("2022") == [2022]

    def test_comma_years_no_space(self):
        assert _parse_years("2022,2026") == [2022, 2026]

    def test_comma_years_space(self):
        assert _parse_years("2022, 2026") == [2022, 2026]

    def test_comma_years_unsorted(self):
        assert _parse_years("2026, 2022") == [2022, 2026]

    def test_deduplicates_comma_years(self):
        assert _parse_years("2022, 2022") == [2022]

    def test_deduplicates_range_years_single(self):
        assert _parse_years("2022-2022") == [2022]

    def test_deduplicates_mixed_range_years(self):
        assert _parse_years("2022, 2022-2023") == [2022, 2023]
        assert _parse_years("2022, 2020-2023") == [2020, 2021, 2022, 2023]

    def test_deduplicates_range_years(self):
        assert _parse_years("2020-2024, 2022-2023") == [2020, 2021, 2022, 2023, 2024]

    def test_mixed_ranges(self):
        assert _parse_years("2020, 2022-2023, 2025") == [2020, 2022, 2023, 2025]
        assert _parse_years("2020-2021, 2023, 2025-2026") == [2020, 2021, 2023, 2025, 2026]
        assert _parse_years("2020-2023, 2023-2025") == [2020, 2021, 2022, 2023, 2024, 2025]

    def test_throws_on_invalid_single(self):
        with pytest.raises(ValueError):
            _parse_years("202d")

    def test_throws_on_invalid_range(self):
        with pytest.raises(ValueError):
            _parse_years("202d-2026")

        with pytest.raises(ValueError):
            _parse_years("2026-202d")


class TestFormatYears:
    def test_no_years(self):
        assert _format_years([]) == ""

    def test_ranges_years_together(self):
        assert _format_years([2020, 2021]) == "2020-2021"
        assert _format_years([2020, 2021, 2022]) == "2020-2022"
        assert _format_years([2020, 2021, 2022, 2023]) == "2020-2023"
        assert _format_years(list(reversed([2020, 2021, 2022, 2023]))) == "2020-2023"

    def test_commas_disjoint_years(self):
        assert _format_years([2020, 2022]) == "2020, 2022"
        assert _format_years([1999, 2001]) == "1999, 2001"
        assert _format_years([2020, 2022, 2024]) == "2020, 2022, 2024"
        assert _format_years(list(reversed([2020, 2022, 2024]))) == "2020, 2022, 2024"

    def test_commas_disjoint_ranges(self):
        assert _format_years([2019, 2020, 2022, 2023]) == "2019-2020, 2022-2023"
        assert _format_years([2016, 2017, 2018, 2020, 2021, 2022, 2023]) == "2016-2018, 2020-2023"
        assert (
            _format_years(list(reversed([2016, 2017, 2018, 2020, 2021, 2022, 2023])))
            == "2016-2018, 2020-2023"
        )

    def test_mixed_years(self):
        assert _format_years([2018, 2019, 2020, 2022]) == "2018-2020, 2022"
        assert _format_years([2018, 2020, 2021, 2022]) == "2018, 2020-2022"
        assert _format_years([2018, 2019, 2020, 2022, 2024, 2025]) == "2018-2020, 2022, 2024-2025"
        assert _format_years([2018, 2020, 2021, 2022]) == "2018, 2020-2022"


class TestAddYearToString:
    def test_add_to_empty(self):
        assert _add_year_to_string("", 2024) == "2024"

    def test_add_to_single_disjoint(self):
        assert _add_year_to_string("2024", 2026) == "2024, 2026"
        assert _add_year_to_string("2024", 2022) == "2022, 2024"

    def test_add_to_single_as_range(self):
        assert _add_year_to_string("2024", 2025) == "2024-2025"
        assert _add_year_to_string("2024", 2023) == "2023-2024"

    def test_add_to_range_as_disjoint(self):
        assert _add_year_to_string("2022-2024", 2026) == "2022-2024, 2026"
        assert _add_year_to_string("2024-2026", 2022) == "2022, 2024-2026"

    def test_add_to_range_as_range(self):
        assert _add_year_to_string("2022-2024", 2024) == "2022-2024"
        assert _add_year_to_string("2022-2024", 2022) == "2022-2024"
        assert _add_year_to_string("2022-2024", 2025) == "2022-2025"
        assert _add_year_to_string("2022-2024", 2021) == "2021-2024"
        assert _add_year_to_string("2022-2024", 2023) == "2022-2024"

    def test_join_ranges(self):
        assert _add_year_to_string("2022-2024, 2026", 2025) == "2022-2026"
        assert _add_year_to_string("2022-2024, 2026-2028", 2025) == "2022-2028"


class TestCopyrightProcessorCtor:
    def test_accepts_only_years(self):
        CopyrightProcessor("{years}")

    def test_accepts_years_at_beginning(self):
        CopyrightProcessor("{years} format")

    def test_accepts_years_at_end(self):
        CopyrightProcessor("format {years}")

    def test_accepts_years_in_middle(self):
        CopyrightProcessor("format {years} format")

    def test_rejects_no_years(self):
        with pytest.raises(RuntimeError):
            CopyrightProcessor("format")

    def test_rejects_two_years(self):
        with pytest.raises(RuntimeError):
            CopyrightProcessor("format {years} {years}")

    def test_years_doesnt_need_front_spaces(self):
        CopyrightProcessor("format{years} format")

    def test_years_doesnt_need_back_spaces(self):
        CopyrightProcessor("format {years}format")

    def test_years_doesnt_need_any_spaces(self):
        CopyrightProcessor("format{years}format")

    def test_rejects_newlines(self):
        with pytest.raises(RuntimeError):
            CopyrightProcessor("format\n{years}")

    def test_rejects_carriage_returns(self):
        with pytest.raises(RuntimeError):
            CopyrightProcessor("format\r{years}")


class TestCopyrightProcessorHasCopyright:
    def test_has_no_content(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2024,
        ):
            assert not checker.check_has_valid_copyright(file)

    def test_has_valid_copyright(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("# 2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2024,
        ):
            assert checker.check_has_valid_copyright(file)

    def test_has_valid_copyright_invalid_year(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("# 2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2023,
        ):
            assert not checker.check_has_valid_copyright(file)

    def test_has_valid_copyright_with_shebang(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("#!/usr/bin/env python3\n# 2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2024,
        ):
            assert checker.check_has_valid_copyright(file)

    def test_has_valid_copyright_with_shebang_in_invalid_language(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.cpp"
        file.write_text("#!/usr/bin/env cppscript\n// 2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2024,
        ):
            assert not checker.check_has_valid_copyright(file)

    def test_has_invalid_copyright(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.cpp"
        file.write_text("// not valid in 2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2024,
        ):
            assert not checker.check_has_valid_copyright(file)

    def test_errors_without_desired_year(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("pass")
        with (
            patch(
                "copyright_checker.copyright_processor.get_expected_copyright_year",
                return_value=None,
            ),
            pytest.raises(RuntimeError),
        ):
            checker.check_has_valid_copyright(file)

    def test_errors_without_detected_language(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("pass")
        with (
            patch(
                "copyright_checker.copyright_processor.get_expected_copyright_year",
                return_value=2023,
            ),
            patch(
                "copyright_checker.copyright_processor.guesstimate_language",
                return_value=None,
            ),
            pytest.raises(RuntimeError),
        ):
            checker.check_has_valid_copyright(file)


class TestCopyrightProcessorFixCopyright:
    def test_range_add(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("# 2023-2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2025,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "# 2023-2025\n"

    def test_comma_add(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("# 2022-2023")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2025,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "# 2022-2023, 2025\n"

    def test_comma_insert_to_range(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("# 2022, 2024")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2023,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "# 2022-2024\n"

    def test_adds_copyright_when_doesnt_exist(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        test = tmp_path / "file.py"
        test.write_text("")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2023,
        ):
            checker.fix_copyright(test)

        assert test.read_text() == "# 2023\n"

    @pytest.mark.parametrize(
        "content, add_year",
        [
            ("# 2022-2024\n", 2024),
            ("# 2022-2023\n", 2023),
            ("# 2022-2024\n", 2022),
            ("# 2022, 2024\n", 2024),
            ("# 2022, 2024\n", 2022),
        ],
    )
    def test_idempotent_when_existing(self, tmp_path, content, add_year):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text(content)
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=add_year,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == content

    def test_adds_copyright_no_shebang(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("pass")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2023,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "# 2023\npass"

    def test_adds_copyright_with_shebang(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("#!/usr/bin/env python3\npass")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2023,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "#!/usr/bin/env python3\n# 2023\npass"

    def test_fixes_copyright_with_shebang(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("#!/usr/bin/env python3\n# 2022\npass")
        with patch(
            "copyright_checker.copyright_processor.get_expected_copyright_year",
            return_value=2023,
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "#!/usr/bin/env python3\n# 2022-2023\npass"

    def test_errors_without_desired_year(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("pass")
        with (
            patch(
                "copyright_checker.copyright_processor.get_expected_copyright_year",
                return_value=None,
            ),
            pytest.raises(RuntimeError),
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "pass"

    def test_errors_without_detected_language(self, tmp_path):
        checker = CopyrightProcessor("{years}")
        file = tmp_path / "file.py"
        file.write_text("pass")
        with (
            patch(
                "copyright_checker.copyright_processor.get_expected_copyright_year",
                return_value=2023,
            ),
            patch(
                "copyright_checker.copyright_processor.guesstimate_language",
                return_value=None,
            ),
            pytest.raises(RuntimeError),
        ):
            checker.fix_copyright(file)

        assert file.read_text() == "pass"
