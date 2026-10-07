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
