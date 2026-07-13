# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""String manipulation and helper function utilities."""

import difflib
from typing import Any, ClassVar, Iterable


def get_longest(items: Iterable[str]) -> str:
    """Retrieve the string with the longest length from iterable of strings.

    Parameters
    ----------
    items : Iterable[str]
        Iterable of string objects.

    Returns
    -------
    s : str
        The string from `items` with the longest length.
    """
    return max(items, key=lambda s: len(s), default="")


def indent(s: str | Any, ind: str = "    "):
    """Return a copy of `s` indented with the given `ind` character sequence.

    Parameters
    ----------
    s : str
        String to indent.

    ind : str
        Indentation string.

        Default: "    ", i.e. 4 spaces.

    Returns
    -------
    ind_s : str
        A copy of `s` indented.
    """
    return ind + str(s).replace("\n", "\n" + ind)


def indent_spaces(s: str | Any, num: int = 4):
    """Return a copy of `s` indented with the given `num` of spaces.

    This is equivalent to calling :func:`.indent` with ``ind=' ' * num``.

    Parameters
    ----------
    s : str
        String to indent.

    num : int
        Number of spaces to indent by.

        Default: 4

    Returns
    -------
    ind_s : str
        A copy of `s` indented.
    """
    return indent(s, ind=" " * num)


def indent_tab(s: str | Any):
    r"""Return a copy of `s` indented with tab characters.

    This is equivalent to calling :func:`.indent` with ``ind="\t"`.

    Parameters
    ----------
    s : str
        String to indent.

    Returns
    -------
    ind_s : str
        A copy of `s` indented.
    """
    return indent(s, ind="\t")


def make_flag_str(flag: bool, true_word: str = "on", false_word: str = "off") -> str:
    """Make a string with toggled true or false word depending on `flag`."""
    return true_word if flag else false_word


def quoted(s: str | Any, q: str = "'"):
    """Return a copy of `s` wrapped in quotation marks.

    Parameters
    ----------
    s : str
        String to quote.

    q : str
        Quotation mark characters.

        Default: "'"

    Returns
    -------
    qs : str
        Quoted copy of `s`.
    """
    return q + str(s) + q


def truncated(s: str | Any, max_len: int = 80, ellipsis: str = "...") -> str:
    """Return a truncated copy of `s` if it exceeds `max_len`.

    Parameters
    ----------
    s : str
        String to truncate.

    max_len : int
        Maximum length of the string.

        Default: 80

    ellipsis : str
        Ellipsis string to append to truncated string.

        Default: "..."

    Returns
    -------
    ts : str
        Truncated copy of `s` if it exceeds `max_len`, otherwise `s`.
    """
    s = str(s)
    if len(s) > max_len:
        return s[: max_len - len(ellipsis)] + ellipsis
    return s


def suggest_matches(s: str, options: Iterable[str], n: int = 3, cutoff: float = 0.4) -> str | None:
    """Form a suggestion message for close matches to `s` from `options`."""
    if matches := difflib.get_close_matches(s, options, n=n, cutoff=cutoff):
        if len(matches) == 1:
            return f"Did you mean '{matches[0]}'?"
        return "Did you mean any of: " + " or ".join(quoted(match) for match in matches) + "?"
    return None


class _PowerSuperscript:
    _digits: ClassVar[dict[str, str]] = {
        "0": "⁰",
        "1": "¹",
        "2": "²",
        "3": "³",
        "4": "⁴",
        "5": "⁵",
        "6": "⁶",
        "7": "⁷",
        "8": "⁸",
        "9": "⁹",
    }

    def __getitem__(self, n: int) -> str:
        return "".join(self._digits[d] for d in str(n))


class _EvenPowerSuperscript(_PowerSuperscript):
    def __getitem__(self, n: int) -> str:
        return "".join(self._digits[d] for d in str(2 * n))


def power_superscript(n: int) -> str:
    """Return the unicode superscript string for the given integer `n`."""
    return _PowerSuperscript()[n]


def even_power_superscript(n: int) -> str:
    """Return the unicode superscript string for the given even integer `2n`."""
    return _EvenPowerSuperscript()[n]
