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

"""Utility functions for retrieving help topic links for OpticStudio."""


def _get_base_help_url() -> str:
    """Get the base URL for OpticStudio help topics."""
    from ..launcher import get_zos

    b = "https://ansyshelp.ansys.com/public/account/secured?returnurl=/Views/Secured/Zemax/"
    ver = get_zos().version
    b += f"v{ver.epoch - 2000}{ver.major}{ver.patch:0>2d}"
    # TODO (sjr) Handle url localisation via OpticStudio preferences
    return f"{b}/en/OpticStudio_User_Guide/OpticStudio_Help/topics"


def get_help_topic_link(topic_name: str) -> str:
    """Get the help topic link for a specific topic.

    Parameters
    ----------
    topic_name : str
        The name of the help topic.

    Returns
    -------
    str
        The URL to the help topic.
    """
    base_url = _get_base_help_url()
    return f"{base_url}/{topic_name.replace(' ', '-')}.html"


def get_pyzemax_doc_link(section: str | None = None, page: str | None = None, topic: str | None = None) -> str:
    """Get the PyZemax documentation link for a specific section, page, or topic.

    Parameters
    ----------
    section : str | None
        The section of the documentation. If None, the link will point to the main page.

    page : str | None
        The specific page within the section. If None, the link will point to the section's main page.

    topic : str | None
        The specific topic within the page. If None, the link will point to the page's main content.

    Returns
    -------
    str
        The URL to the PyZemax documentation.
    """
    url = "https://opticstudio.zemax.docs.pyansys.com/version/stable/"
    if section:
        url += f"{section.replace(' ', '_').lower()}/"
    if page:
        url += f"{page.replace(' ', '_').lower()}.html"
    if topic:
        url += f"#{topic.replace(' ', '-').lower()}"
    return url
