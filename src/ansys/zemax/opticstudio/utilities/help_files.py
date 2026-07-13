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

"""Utility functions for retrieving help topic links for OpticStudio."""


def _get_base_help_url() -> str:
    """Get the base URL for OpticStudio help topics."""
    from ..launcher import get_zos

    b = "https://ansysproducthelpqa.win.ansys.com/account/secured?returnurl=/Views/Secured/Zemax/"
    ver = get_zos().version
    b += f"v{ver.epoch - 2000}{ver.major}{ver.patch:0>2d}"
    # TODO (sjr) Handle url localisation via OpticStudio preferences
    return f"{b}/en/OpticStudio_User_Guide/OpticStudio_Help/topics"


def get_help_topic_link(topic_name: str) -> str:
    """Get the help topic link for a specific topic."""
    base_url = _get_base_help_url()
    return f"{base_url}/{topic_name.replace(' ', '-')}.html"
