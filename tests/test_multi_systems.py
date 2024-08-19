"""Test handling of multiple simultaneous optical systems."""

import copy

import pytest


@pytest.mark.parametrize("method", ("deepcopy", "make_copy"))
@pytest.mark.parametrize("name", (None, "copytest"))
def test_primary_system_copy(zos_conn, method, name):
    zos = zos_conn
    opsys = zos.primary_system
    assert opsys.is_seq

    if method == "deepcopy":
        opsys_copy = copy.deepcopy(opsys)
        if name:
            opsys_copy.name = name
            assert opsys_copy.name == name
    else:
        opsys_copy = opsys.make_copy(name=name)
        if name:
            assert opsys_copy.name == name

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
        assert new_sys.is_nsq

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
        ("NSC_Data1.zmx", "nsc"),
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
        assert new_sys.is_nsq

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
