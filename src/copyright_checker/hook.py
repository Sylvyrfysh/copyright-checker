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

"""Command-line entry point for the pre-commit hook.

Usage (pre-commit passes filenames as positional arguments)::

    pre-commit-copyright [OPTIONS] file1 file2 ...

Options
-------
--fix
    Rewrite files that have an incorrect / missing copyright header.
--year INT
    Override the target year (defaults to the year of last git commit for each file, falling back to
    the current calendar year).
--header-template STR
    Header template.  Must contain a ``{years}`` placeholder.
"""

import argparse
import sys
from pathlib import Path

from copyright_checker.copyright_processor import CopyrightProcessor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="copyright-checker",
        description="Validate and optionally fix copyright headers in source files.",
    )
    parser.add_argument(
        "filenames",
        metavar="FILE",
        nargs="*",
        help="Files to check.",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        default=False,
        help="Rewrite files that have an incorrect or missing copyright header.",
    )
    parser.add_argument(
        "--year",
        type=int,
        default=None,
        metavar="YEAR",
        help=(
            "Target year to validate/insert. By default, the year of the last git commit or the "
            "current year if the file is staged for each file is used, falling back to the current "
            "year."
        ),
    )
    parser.add_argument(
        "--header-template",
        metavar="TEMPLATE",
        dest="header_template",
        help="Header template string.  Must contain '{years}'.",
        required=True,
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    checker = CopyrightProcessor(args.header_template)

    failed: list[Path] = []
    fixed: list[Path] = []

    for filename in args.filenames:
        path = Path(filename)

        if checker.check_has_valid_copyright(path):
            continue  # Already valid.

        if args.fix:
            modified = checker.fix_copyright(path)
            if modified:
                fixed.append(path)
                print(f"Fixed: {path}")
        else:
            failed.append(path)
            print(f"Missing/incorrect copyright header: {path}")

    if fixed:
        print(f"\n{len(fixed)} file(s) fixed.")

    if failed:
        print(
            f"\n{len(failed)} file(s) have missing or incorrect copyright headers. "
            "Run with --fix to automatically update them."
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
