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

"""Core logic for checking and fixing copyright headers.

The checker looks for a line matching a provided template, and provides utilities to verify that the
specified year is present in the provided list or add the year to a pre-existing list. If no
copyright line is detected, it will attempt to insert one based on the current year and template.

The template must contain `{years}` as a placeholder exactly once.

Year formats understood / produced
-----------------------------------
* Single year:        ``2023``
* Year range:         ``2023-2024``
* Comma list:         ``2021, 2023``
* Mixed:              ``2021, 2023-2024``

When a new year is added it is always appended as a range extension when the previous entry is
consecutive (``2024`` → ``2024-2025``) or as a comma-separated addition otherwise
(``2023`` → ``2023, 2025``).

The first line is always considered. If the language supplied can start with a shebang and the first
two characters of the file are `#!`, the second lines is also considered.
"""

import re
from pathlib import Path

from copyright_checker.git import get_expected_copyright_year
from copyright_checker.known_languages import LanguageFamily, guesstimate_language

YEARS_FORMAT = "{years}"

# Matches one or more year tokens separated by commas / hyphens / spaces.
# Examples: "2023", "2023-2024", "2021, 2023", "2020, 2022-2024"
_YEAR_TOKEN_RE = re.compile(
    r"(?P<years>"
    r"\d{4}"  # first year
    r"(?:"
    r"(?:\s*-\s*\d{4})"  # range continuation  e.g. -2024
    r"|(?:\s*,\s*\d{4}(?:\s*-\s*\d{4})?)"  # comma continuation  e.g. , 2025
    r")*"
    r")"
)


def _build_header_pattern(language: LanguageFamily, template: str) -> re.Pattern[str]:
    """Return a compiled regex that matches a copyright line based on *template*.

    The ``{years}`` placeholder in the template is replaced by the year-token regex so we can find
    copyright lines regardless of which year(s) they currently contain.
    """
    escaped = re.escape(
        language.single_line_comment_form + " " + template.format(years="PLACEHOLDER")
    )
    # Replace the escaped placeholder with the real year pattern.
    pattern_str = escaped.replace(re.escape("PLACEHOLDER"), _YEAR_TOKEN_RE.pattern)
    # Allow end of lines so that we can split lines and keep the end chars to recombine the file
    return re.compile(pattern_str + "\r?\n?")


def _parse_years(year_str: str) -> list[int]:
    """Parse a year string (possibly containing ranges / commas) into a sorted list."""
    years: set[int] = set()
    # Split on commas first, then handle potential ranges.
    for part in year_str.split(","):
        if not part:
            continue
        part = part.strip()
        if "-" in part:
            bounds = part.split("-")
            start, end = int(bounds[0].strip()), int(bounds[-1].strip())
            years.update(range(start, end + 1))
        else:
            years.add(int(part))
    return sorted(years)


def _format_years(years: list[int]) -> str:
    """Collapse a sorted list of years into the minimal range / comma notation."""
    if not years:
        return ""
    years = sorted(set(years))
    groups: list[tuple[int, int]] = []
    start = years[0]
    end = years[0]
    for y in years[1:]:
        if y == end + 1:
            end = y
        else:
            groups.append((start, end))
            start = end = y
    groups.append((start, end))

    parts: list[str] = []
    for s, e in groups:
        parts.append(str(s) if s == e else f"{s}-{e}")
    return ", ".join(parts)


def _add_year_to_string(year_str: str, new_year: int) -> str:
    """Return a year string that includes *new_year* while preserving existing years."""
    existing = _parse_years(year_str)
    if new_year in existing:
        return year_str  # Already present – do not change formatting.
    combined = sorted(set(existing) | {new_year})
    return _format_years(combined)


class CopyrightProcessor:
    def __init__(self, template: str):
        index = 0
        occurrences = 0
        while index < len(template):
            index = template.find(YEARS_FORMAT, index)
            if index == -1:
                break
            occurrences += 1
            index += len(YEARS_FORMAT)

        if occurrences != 1:
            # We could probably support multiple years, but:
            #   1. Why?
            #   2. What if the ranges are disjoint?
            raise RuntimeError(
                f"Found {occurrences} occurrences of '{YEARS_FORMAT}', must occur exactly once."
            )

        if "\n" in template or "\r" in template:
            raise RuntimeError("The template should not contain newlines.")

        self._template = template

    def check_has_valid_copyright(self, path: Path) -> bool:
        content_language = guesstimate_language(path)
        if content_language is None:
            raise RuntimeError(f"Could not determine the language to use for {path}")
        regex = _build_header_pattern(content_language, self._template)

        desired_year = get_expected_copyright_year(path)
        if desired_year is None:
            raise RuntimeError(f"Could not determine the latest copyright year for {path}")

        all_lines = path.read_text().splitlines(keepends=True)

        def check_line(idx: int) -> bool:
            if idx >= len(all_lines):
                return False
            if (match := regex.fullmatch(all_lines[idx])) is not None:
                return desired_year in _parse_years(match.group(1))
            return False

        if check_line(0):
            return True

        is_content_shebanged = (
            content_language.is_shebangable and len(all_lines) > 0 and all_lines[0].startswith("#!")
        )

        # Check line 2 if Shebangs are allowed
        return is_content_shebanged and check_line(1)

    def fix_copyright(self, path: Path):
        desired_year = get_expected_copyright_year(path)
        if desired_year is None:
            raise RuntimeError(f"Could not determine the latest copyright year for {path}")

        content_language = guesstimate_language(path)
        if content_language is None:
            raise RuntimeError(f"Could not determine the language to use for {path}")
        regex = _build_header_pattern(content_language, self._template)

        all_lines = path.read_text().splitlines(keepends=True)

        def check_and_maybe_fix_line(idx: int) -> bool:
            if idx >= len(all_lines):
                return False
            if (match := regex.fullmatch(all_lines[idx])) is not None:
                new_years = _add_year_to_string(match.group(1), desired_year)
                all_lines[idx] = (
                    content_language.single_line_comment_form
                    + " "
                    + self._template.format(years=new_years)
                    + "\n"
                )
                path.write_text("".join(all_lines))
                return True
            return False

        if check_and_maybe_fix_line(0):
            return

        is_content_shebanged = (
            content_language.is_shebangable and len(all_lines) > 0 and all_lines[0].startswith("#!")
        )

        # Check line 2 if Shebangs are allowed
        if is_content_shebanged and check_and_maybe_fix_line(1):
            return

        # Our candidate lines didn't match copyright format. Add a new one.
        new_copyright_line = 1 if is_content_shebanged else 0
        all_lines.insert(
            new_copyright_line,
            content_language.single_line_comment_form
            + " "
            + self._template.format(years=str(desired_year))
            + "\n",
        )
        path.write_text("".join(all_lines))
        return
