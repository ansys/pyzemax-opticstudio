# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
        The string from ``items`` with the longest length.
    """
    return max(items, key=lambda s: len(s), default="")


def indent(s: str | Any, ind: str = "    ") -> str:
    """Return a copy of ``s`` indented with the given ``ind`` character sequence.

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
        A copy of ``s`` indented.
    """
    return ind + str(s).replace("\n", "\n" + ind)


def indent_spaces(s: str | Any, num: int = 4) -> str:
    """Return a copy of ``s`` indented with the given ``num`` of spaces.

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
        A copy of ``s`` indented.
    """
    return indent(s, ind=" " * num)


def indent_tab(s: str | Any) -> str:
    r"""Return a copy of ``s`` indented with tab characters.

    This is equivalent to calling :func:`.indent` with ``ind="\t"`.

    Parameters
    ----------
    s : str
        String to indent.

    Returns
    -------
    ind_s : str
        A copy of ``s`` indented.
    """
    return indent(s, ind="\t")


def make_flag_str(flag: bool, true_word: str = "on", false_word: str = "off") -> str:
    """Make a string with toggled true or false word depending on ``flag``.

    Parameters
    ----------
    flag : bool
        The boolean flag to evaluate.

    true_word : str
        The word to use if ``flag`` is True.

        Default: "on"

    false_word : str
        The word to use if ``flag`` is False.

        Default: "off"

    Returns
    -------
    s : str
        The corresponding word based on the value of ``flag``.
    """
    return true_word if flag else false_word


def quoted(s: str | Any, q: str = "'") -> str:
    """Return a copy of ``s`` wrapped in quotation marks.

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
        Quoted copy of ``s``.
    """
    return q + str(s) + q


def truncated(s: str | Any, max_len: int = 80, ellipsis: str = "...") -> str:
    """Return a truncated copy of ``s`` if it exceeds ``max_len``.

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
        Truncated copy of ``s`` if it exceeds ``max_len``, otherwise ``s``.
    """
    s = str(s)
    if len(s) > max_len:
        return s[: max_len - len(ellipsis)] + ellipsis
    return s


def suggest_matches(s: str, options: Iterable[str], n: int = 3, cutoff: float = 0.4) -> str | None:
    """Form a suggestion message for close matches to ``s`` from ``options``.

    Parameters
    ----------
    s : str
        The string to find close matches for.

    options : Iterable[str]
        The list of possible options to match against.

    n : int
        The maximum number of close matches to return.

        Default: 3

    cutoff : float
        The similarity threshold for considering a match.

        Default: 0.4

    Returns
    -------
    msg : str | None
        Suggestion message if close matches are found, otherwise None.
    """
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
    """Return the unicode superscript string for the given integer ``n``."""
    return _PowerSuperscript()[n]


def even_power_superscript(n: int) -> str:
    """Return the unicode superscript string for the given even integer ``2n``."""
    return _EvenPowerSuperscript()[n]
