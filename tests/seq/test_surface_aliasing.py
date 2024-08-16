"""Test aliasing of surfaces in sequential systems."""

import pytest

import ansys.zos.com as pyzos


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: pyzos.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def clear_aliases(double_gauss_sys):
    yield double_gauss_sys
    double_gauss_sys.clear_aliases()


@pytest.mark.parametrize("name_number", [("front", 1), ("S1_r", 2), ("interesting_lens", 5)])
def test_alias_existing_surface(double_gauss_sys, name_number):
    opsys = double_gauss_sys

    name, number = name_number
    opsys.alias_surface(name, number)
    assert opsys[name] is opsys[number]


def test_alias_added_surface(double_gauss_sys):
    opsys = double_gauss_sys

    name = "new_surf"
    # Add a surface to the end of the system, with given alias
    surf = opsys.add_surface(key="new_surf")
    assert opsys[name] is surf

    # Remove the surface, and check that the alias has also been removed
    opsys.remove_surface(surf)
    assert opsys.get(name) is None


def test_alias_inserted_surface(double_gauss_sys):
    opsys = double_gauss_sys

    name = "new_surf"
    # Insert a surface after the STOP, with given alias
    surf = opsys.insert_surface(opsys.stop_surface.number, key="new_surf")
    assert opsys[name] is surf

    # Remove the surface, and check that the alias has also been removed
    opsys.remove_surface(surf)
    assert opsys.get(name) is None
