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

"""Test handling of multiple simultaneous optical systems."""

import copy

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.mark.parametrize("method", ("deepcopy", "make_copy"))
def test_primary_system_copy(zos_conn, method):
    zos = zos_conn
    opsys = zos.primary_system
    assert opsys.is_seq

    if method == "deepcopy":
        opsys_copy = copy.deepcopy(opsys)
    else:
        opsys_copy = opsys.make_copy()

    assert len(zos.optical_systems) == 2
    assert zos.get_system(opsys_copy.name) is opsys_copy
    assert zos.get_system(0) is opsys
    assert zos.get_system(1) is opsys_copy
    assert zos.primary_system is opsys
    assert opsys_copy.TheSystem != opsys.TheSystem

    oc_name = opsys_copy.name
    opsys_copy.close()

    assert oc_name not in zos.optical_systems
    assert len(zos.optical_systems) == 1
    assert zos.get_system(0) is opsys

    with pytest.raises(RuntimeError, match=f"'{oc_name}' has been closed"):
        opsys_copy.name


def test_system_temp_copy_pattern(zos_conn):
    zos = zos_conn
    opsys = zos.primary_system
    assert opsys.is_seq

    with opsys.make_copy() as temp_opsys:
        oc_name = temp_opsys.name
        assert zos.get_system(oc_name) is temp_opsys
        assert temp_opsys.TheSystem != opsys.TheSystem

    assert oc_name not in zos.optical_systems
    assert len(zos.optical_systems) == 1
    assert zos.get_system(0) is opsys

    with pytest.raises(RuntimeError, match=f"'{oc_name}' has been closed"):
        temp_opsys.name


@pytest.mark.parametrize("mode", ("seq", "nsc"))
def test_make_new_system(zos_conn, mode):
    zos = zos_conn

    name = "new_system"
    new_sys = zos.make_new_system(mode, name=name)

    assert len(zos.optical_systems) == 2
    assert zos.get_system(name) is new_sys
    assert zos.get_system(0) is zos.primary_system
    assert new_sys.TheSystem != zos.primary_system.TheSystem

    if mode == "seq":
        assert new_sys.is_seq
    else:
        assert new_sys.is_nsc

    new_sys.close()

    assert name not in zos.optical_systems
    assert len(zos.optical_systems) == 1
    assert zos.get_system(0) is zos.primary_system

    with pytest.raises(RuntimeError, match=f"'{name}' has been closed"):
        new_sys.name


@pytest.mark.parametrize(
    "sample",
    [
        ("Sequential/Objectives/Doublet.zmx", "seq"),
        ("Sequential/Objectives/Even Asphere.zmx", "seq"),
        ("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", "nsc"),
    ],
)
def test_load_new_system(zos_conn, sample):
    zos = zos_conn

    name = "new_system"
    filename, mode = sample
    new_sys = zos.load_new_sample_system(filename, name=name)

    assert len(zos.optical_systems) == 2
    assert zos.get_system(name) is new_sys
    assert zos.get_system(0) is zos.primary_system
    assert new_sys.TheSystem != zos.primary_system.TheSystem

    if mode == "seq":
        assert new_sys.is_seq
    else:
        assert new_sys.is_nsc

    new_sys.close()

    assert name not in zos.optical_systems
    assert len(zos.optical_systems) == 1
    assert zos.get_system(0) is zos.primary_system

    with pytest.raises(RuntimeError, match=f"'{name}' has been closed"):
        new_sys.name


@pytest.mark.parametrize("sample", ("Sequential/Objectives/Double Gauss 28 degree field.zmx",))
@pytest.mark.parametrize("reset_to_mode", (None, "seq", "nsc"))
def test_load_new_system_reset(zos_conn, sample, reset_to_mode):
    zos = zos_conn

    name = "new_system"
    filename = sample
    new_sys = zos.load_new_sample_system(filename, name=name)

    assert len(zos.optical_systems) == 2
    assert zos.get_system(name) is new_sys
    assert zos.get_system(0) is zos.primary_system
    assert new_sys.TheSystem != zos.primary_system.TheSystem

    assert new_sys.is_seq
    assert new_sys.num_surfaces > 3

    rsys = zos.reset_system(new_sys.name, mode=reset_to_mode)
    assert rsys is new_sys

    match reset_to_mode:
        case None | "seq":
            assert new_sys.is_seq
            assert isinstance(new_sys, zmx.typing.SeqSystem)
            assert new_sys.TheSystem.Mode == zmx.get_zosapi_symbol("SystemType.Sequential")

            assert new_sys.num_surfaces == 3
        case "nsc":
            assert new_sys.is_nsc
            assert isinstance(new_sys, zmx.typing.NscSystem)
            assert new_sys.TheSystem.Mode == zmx.get_zosapi_symbol("SystemType.NonSequential")

            assert new_sys.num_objects == 1

    new_sys.close()

    assert name not in zos.optical_systems
    assert len(zos.optical_systems) == 1
    assert zos.get_system(0) is zos.primary_system

    with pytest.raises(RuntimeError, match=f"'{name}' has been closed"):
        new_sys.name


def test_make_new_system_existing_name_raises(zos_conn):
    zos = zos_conn

    name = "new_system"
    new_sys = zos.make_new_system("seq", name=name)

    assert len(zos.optical_systems) == 2
    assert zos.get_system(name) is new_sys
    assert zos.get_system(0) is zos.primary_system
    assert new_sys.TheSystem != zos.primary_system.TheSystem

    with pytest.raises(ValueError, match=f"'{name}' already exists"):
        zos.make_new_system("seq", name=name)

    assert len(zos.optical_systems) == 2
    assert zos.get_system(name) is new_sys

    new_sys.close()

    assert name not in zos.optical_systems
    assert len(zos.optical_systems) == 1
    assert zos.get_system(0) is zos.primary_system

    with pytest.raises(RuntimeError, match=f"'{name}' has been closed"):
        new_sys.name
