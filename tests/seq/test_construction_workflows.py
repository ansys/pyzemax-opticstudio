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

"""Tests for higher-level sequential construction workflows."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    zos_conn.reset_system(mode="seq")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_seq_sys):
    yield default_seq_sys
    zos_conn.reset_system(default_seq_sys, mode="seq")


def test_seqspecs_are_available_from_root_namespace():
    assert zmx.seqspecs.Gap is not None
    assert zmx.seqspecs.BaseCementedLensElementSpec is not None
    assert zmx.seqspecs.SingletLensElement is not None
    assert zmx.seqspecs.DoubletLensElement is not None


def test_append_many_supports_gaps_and_element_specs(default_seq_sys):
    opsys = default_seq_sys

    element = zmx.seqspecs.SingletLensElement(
        front=zmx.surfaces.StandardData(radius=12),
        back=zmx.surfaces.StandardData(radius=-12),
        material="N-BK7",
        center_thickness=4,
        stop_surface="front",
    )

    created = opsys.append_many(
        zmx.seqspecs.Gap(5),
        zmx.surfaces.StandardData(radius=25),
        "3 mm",
        element,
        7,
    )

    assert len(created) == 3
    assert opsys[1].thickness.value.m == 5
    assert created[0].thickness.value.m == 3
    assert created[1].material.value == "N-BK7"
    assert created[1].thickness.value.m == 4
    assert created[1].is_stop
    assert created[2].material.value == ""
    assert created[2].thickness.value.m == 7


def test_insert_singlet_element_inserts_two_surfaces(default_seq_sys):
    opsys = default_seq_sys

    element = zmx.seqspecs.SingletLensElement(
        front=zmx.surfaces.StandardData(radius=18),
        back=zmx.surfaces.StandardData(radius=-18),
        material="N-SF11",
        center_thickness="2.5 mm",
        front_key="lens_front",
        back_key="lens_back",
    )

    front, back = opsys.insert_element(1, element)

    assert opsys[1] is front
    assert opsys[2] is back
    assert opsys["lens_front"] is front
    assert opsys["lens_back"] is back
    assert front.material.value == "N-SF11"
    assert front.thickness.value.m == 2.5
    assert back.material.value == ""


def test_insert_doublet_element_inserts_three_surfaces(default_seq_sys):
    opsys = default_seq_sys

    element = zmx.seqspecs.DoubletLensElement(
        front=zmx.surfaces.StandardData(radius=15),
        middle=zmx.surfaces.StandardData(radius=-15),
        back=zmx.surfaces.StandardData(radius=20),
        materials=("N-BK7", "N-SF11"),
        thicknesses=("3 mm", "2 mm"),
        stop_surface="middle",
        front_key="doublet_front",
        middle_key="doublet_middle",
        back_key="doublet_back",
    )

    front, middle, back = opsys.insert_element(1, element)

    assert opsys[1] is front
    assert opsys[2] is middle
    assert opsys[3] is back
    assert opsys["doublet_front"] is front
    assert opsys["doublet_middle"] is middle
    assert opsys["doublet_back"] is back
    assert front.material.value == "N-BK7"
    assert front.thickness.value.m == 3
    assert middle.material.value == "N-SF11"
    assert middle.thickness.value.m == 2
    assert middle.is_stop


def test_construct_rebuilds_system(default_seq_sys):
    opsys = default_seq_sys

    rebuilt = opsys.construct(
        zmx.seqspecs.Gap("8 mm"),
        zmx.surfaces.StandardData(radius=30),
        zmx.seqspecs.SingletLensElement(
            front=zmx.surfaces.StandardData(radius=20),
            back=zmx.surfaces.StandardData(radius=-20),
            material="N-BK7",
            center_thickness=5,
        ),
        "11 mm",
    )

    assert len(rebuilt) == 3
    assert opsys.num_surfaces == 5
    assert opsys[1] is rebuilt[0]
    assert rebuilt[0].is_stop
    assert opsys.object_surface.thickness.value.m == 8
    assert not opsys.has_infinite_conjugate
    assert rebuilt[2].thickness.value.m == 11


def test_construct_with_explicit_stop_and_global_ref(default_seq_sys):
    opsys = default_seq_sys

    stack = opsys.construct(
        zmx.seqspecs.Gap("inf"),
        zmx.seqspecs.DoubletLensElement(
            front=zmx.surfaces.StandardData(radius="50 mm", clear_sdia="10 mm", coating="AR"),
            middle=zmx.surfaces.StandardData(radius="-50 mm", clear_sdia="10 mm"),
            back=zmx.surfaces.StandardData(radius="100 mm", clear_sdia="8 mm", coating="AR"),
            materials=("N-BK7", "N-F2"),
            thicknesses=("5 mm", "3 mm"),
        ),
        zmx.seqspecs.Gap("2 mm"),  # Middle Lens to Stop
        zmx.seqspecs.FlatStopElement(clear_sdia="7.5 mm", mech_sdia="8 mm"),  # Stop
        zmx.seqspecs.Gap("8 mm"),  # Stop to Rear Lens
        zmx.seqspecs.SingletLensElement(
            front=zmx.surfaces.EvenAsphereData(radius="100 mm", a2=1e-5, a3=1e-7, clear_sdia="8 mm", coating="AR"),
            back=zmx.surfaces.StandardData(radius="-100 mm", clear_sdia="5 mm", coating="AR"),
            material="F2",
            center_thickness="1 mm",
        ),
        zmx.seqspecs.Gap("5 cm"),  # Rear Lens to Image
        global_ref="stop",
    )

    assert len(stack) == 6
    assert opsys[1] is stack[0]
    assert opsys.object_surface.is_inf_thick
    assert opsys.has_infinite_conjugate
    assert opsys.stop_surface is stack[3]
    assert opsys.global_ref_surface is stack[3]
    assert opsys.stop_surface.is_flat
    assert opsys.stop_surface.mech_sdia.value > opsys.stop_surface.clear_sdia.value
    assert opsys.find_type("EvenAspheric") is stack[4]
    assert len(list(opsys.filter_type("EvenAspheric"))) == 1


def test_construct_failure_rollback(default_seq_sys):
    opsys = default_seq_sys

    with pytest.raises(RuntimeError, match="Cannot coerce.*into a Gap"):
        opsys.construct(
            zmx.seqspecs.Gap("5 mm"),
            zmx.surfaces.StandardData(radius=20),
            "invalid_surface_type",
            zmx.seqspecs.Gap("5 mm"),
        )

    assert opsys.num_surfaces == 3
    assert opsys[0] is opsys.object_surface
    assert opsys[1] is opsys.stop_surface
    assert opsys[2] is opsys.image_surface
    assert opsys.object_surface.is_inf_thick
