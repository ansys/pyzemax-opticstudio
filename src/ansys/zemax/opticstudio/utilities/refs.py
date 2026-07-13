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

"""Helpful tools for ownership references."""

from typing import TYPE_CHECKING, Any, Optional, Union, cast

if TYPE_CHECKING:
    from ..opsys import NscSystem, SeqSystem


def _describe_obj(obj: Any) -> str:
    """Return a safe object descriptor without calling user-defined __str__/__repr__."""
    return f"object of type '{type(obj).__name__}' at 0x{id(obj):x}"


def _get_owning_opsys_base(obj: Any):
    from ..opsys import OpticalSystem

    if opsys := getattr(obj, "opsys", None):
        if not isinstance(opsys, OpticalSystem):
            raise RuntimeError(
                "Found an 'opsys' attribute on " f"{_describe_obj(obj)} but this is not an OpticalSystem"
            )

        return opsys

    if owner := getattr(obj, "owner", None):
        return _get_owning_opsys_base(owner)

    return None


def get_owning_opsys(obj: Any):
    """Get the :class:`.OpticalSystem` which ultimately owns `obj`, recursively.

    This will recursively process the ``owner`` attribute of `obj` until an attribute
    ``opsys`` (which must be of type :class:`.OpticalSystem`) is found. If there are
    no more owners and an ``opsys` attribute hasn't been found, an ``AttributeError``
    is raised.

    Parameters
    ----------
    obj : Any
        The object to retrieve the optical system owner for.

    Returns
    -------
    opsys : :class:`.OpticalSystem`
        The owning optical system of `obj`.
    """
    from ..opsys import NscSystem, SeqSystem

    if opsys := _get_owning_opsys_base(obj):
        return cast(SeqSystem | NscSystem, opsys)

    raise AttributeError(
        "Could not find an 'opsys' attribute on " f"{_describe_obj(obj)} or any of its nested 'owner' attributes."
    )


def resolve_opsys(opsys: Optional[Union[str, "SeqSystem", "NscSystem"]] = None) -> Union["SeqSystem", "NscSystem"]:
    """Resolve an optical system from a string name or return the provided optical system."""
    from ..launcher import get_zos
    from ..opsys import OpticalSystem

    zos = get_zos()
    if opsys:  # Use a specified optical system
        if isinstance(opsys, str):
            opsys_name = opsys
            opsys = zos.get_system(opsys_name)
            if opsys is None:
                raise ValueError(f"No optical system of name '{opsys_name}' exists!")

        if not isinstance(opsys, OpticalSystem):
            raise TypeError("Expected opsys argument to be of type OpticalSystem or a string.")
    else:  # Default to the primary system
        opsys = zos.primary_system

    return opsys
