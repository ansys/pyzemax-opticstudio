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
