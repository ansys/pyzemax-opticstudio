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

"""Test aliasing of surfaces in sequential systems."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def clear_aliases(double_gauss_sys):
    yield double_gauss_sys
    for surf in double_gauss_sys:
        surf.name = None


@pytest.mark.parametrize("name_number", [("front", 1), ("S1_r", 2), ("interesting_lens", 5)])
def test_alias_existing_surface(double_gauss_sys, name_number):
    opsys = double_gauss_sys

    name, number = name_number
    opsys[number].name = name
    assert opsys[name] is opsys[number]


def test_alias_added_surface(double_gauss_sys):
    opsys = double_gauss_sys

    name = "new_surf"
    # Add a surface to the end of the system, with given alias
    surf = opsys.append(key="new_surf")
    assert opsys[name] is surf

    # Remove the surface, and check that the alias has also been removed
    opsys.remove(surf)
    assert opsys.get(name) is None


def test_alias_inserted_surface(double_gauss_sys):
    opsys = double_gauss_sys

    name = "new_surf"
    # Insert a surface after the STOP, with given alias
    surf = opsys.insert(opsys.stop_surface.number, key="new_surf")
    assert opsys[name] is surf

    # Remove the surface, and check that the alias has also been removed
    opsys.remove(surf)
    assert opsys.get(name) is None


def test_alias_overwrite_warns(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    name = "A"
    surf1 = opsys[1]
    surf1.name = name

    surf2 = opsys[2]
    surf2.name = name

    assert "'A' currently aliases Surface number 1, re-assigning this alias to Surface number 2" in caplog.text


@pytest.mark.parametrize("name", ("object", "image", "stop", "OBJECT", "IMAGE", "STOP"))
def test_reserved_name_aliases(double_gauss_sys, name):
    opsys = double_gauss_sys

    name_cf = name.casefold()
    match name_cf:
        case "object":
            assert opsys[name] is opsys.object_surface
        case "image":
            assert opsys[name] is opsys.image_surface
        case "stop":
            assert opsys[name] is opsys.stop_surface
        case _:
            pass


@pytest.mark.parametrize("name", ("object", "image", "stop", "OBJECT", "IMAGE", "STOP"))
def test_alias_reserved_name_raises(double_gauss_sys, name):
    opsys = double_gauss_sys

    with pytest.raises(ValueError, match="Cannot use.*reserved"):
        opsys[1].name = name
