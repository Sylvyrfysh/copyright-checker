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

"""Information about the languages we support."""

import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import codelang_detect

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class LanguageFamily:
    # The name of the language family
    name: str
    # What codelang returns when it believes our content is this language family
    codelang_ids: str | list[str]
    # Extensions we believe belong to this language family
    extensions: list[str]
    # Single-line comment form
    single_line_comment_form: str
    # Can this start with #! and be interpreted properly?
    is_shebangable: bool


class KnownLanguages:
    C_STYLE = LanguageFamily(
        name="C/C++",
        codelang_ids=["c", "cpp"],
        extensions=["c", "h", "cpp", "cxx", "hpp", "hxx", "ipp"],
        single_line_comment_form="//",
        is_shebangable=False,
    )

    PYTHON = LanguageFamily(
        name="Python",
        codelang_ids=["py"],
        extensions=["py"],
        single_line_comment_form="#",
        is_shebangable=True,
    )

    JAVA_FAMILY = LanguageFamily(
        name="Java/Scala/Kotlin",
        codelang_ids=["java", "scala", "kt"],
        extensions=["java", "scala", "kt", "ktscript", "kts"],
        single_line_comment_form="//",
        is_shebangable=True,  # who knew?
    )

    SHELL_FAMILY = LanguageFamily(
        name="Shell",
        codelang_ids=["sh"],
        extensions=["sh", "bash"],
        single_line_comment_form="#",
        is_shebangable=True,
    )

    ALL_FAMILIES = (
        C_STYLE,
        PYTHON,
        JAVA_FAMILY,
        SHELL_FAMILY,
    )

    @staticmethod
    @lru_cache
    def get_codelang_to_family_mapping() -> dict[str, LanguageFamily]:
        """Get a mapping from codelang output to the language family."""
        codelang_to_family = {}
        for family in KnownLanguages.ALL_FAMILIES:
            for codelang_id in family.codelang_ids:
                if codelang_id in codelang_to_family:
                    raise RuntimeError(f"Duplicate codelang id: {codelang_id}")  # pragma: no cover
                codelang_to_family[codelang_id] = family
        return codelang_to_family

    @staticmethod
    @lru_cache
    def get_extension_to_family_mapping() -> dict[str, LanguageFamily]:
        """Get a mapping from extension output to the language family."""
        extension_to_family = {}
        for family in KnownLanguages.ALL_FAMILIES:
            for extension in family.extensions:
                if extension in extension_to_family:
                    raise RuntimeError(f"Duplicate extension: {extension}")  # pragma: no cover
                extension_to_family[extension] = family
        return extension_to_family


def guesstimate_language(path: Path) -> LanguageFamily | None:
    """Uses codelang-detect to see what the file likely is, then falls back to the file extension
    if it was not conclusive. If no matches exist, returns None."""
    lang = codelang_detect.detect(path.read_text())
    LOGGER.debug(f"CodeLang detected language '{lang}' for {path}")

    lang_to_family = KnownLanguages.get_codelang_to_family_mapping()
    if lang in lang_to_family:
        return lang_to_family[lang]

    extension = path.suffix[1:]
    extension_to_family = KnownLanguages.get_extension_to_family_mapping()
    if extension in extension_to_family:
        return extension_to_family[extension]

    return None
