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

"""Test sequential convert to NSC tool."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level

# Note: using a different fixture here from the one provided in conftest.py to avoid
#       tricky issues with reloading the system back to sequential after conversion to NSC.


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


def test_verify_convert_to_nsc_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    with opsys.tools.open_convert_to_nsc() as ctn:
        assert ctn.is_open

        assert ctn.first_surf == opsys[1]
        assert ctn.last_surf == opsys.image_surface
        assert ctn.ignore_err is True
        assert ctn.convert_system is True
        assert ctn.create_sources_detectors is False
        assert ctn.to_global_coords is False
        assert ctn.stop_mech_hwidth.u == opsys.lens_units
        assert ctn.stop_mech_hwidth > opsys.stop_surface.mech_sdia.value
        assert ctn.overfill_factor == 1.0
        assert ctn.high_fidelity_resolution == "65x65"

    assert not ctn.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_convert_to_nsc(double_gauss_sys, caplog):
    opsys = double_gauss_sys
    num_fields = len(opsys.system_data.fields)

    out = opsys.tools.run_convert_to_nsc(create_sources_detectors=True)

    assert isinstance(opsys, zmx.typing.NscSystem)
    assert out.opsys is opsys
    assert sum(1 for obj in opsys if isinstance(obj, zmx.typing.StopEllipticalObject)) == 1

    assert out.metadata.num_sources == num_fields
    assert out.metadata.num_detectors == num_fields
    assert out.metadata.num_grid_sag_surfs == 0
    assert out.metadata.stop_object is not None
    assert (
        out.metadata.stop_object.number
        == opsys.find(lambda obj: obj.obj_type == zmx.NscObjectType.StopElliptical).number
    )

    assert_max_log_level(caplog.records, logging.INFO)

    opsys = zmx.get_zos().load_sample(opsys.filepath, opsys=opsys)  # Reload original file to reset system type
    assert zmx.get_zos().primary_system is opsys
    assert isinstance(opsys, zmx.typing.SeqSystem)
    assert isinstance(zmx.get_zos().primary_system, zmx.typing.SeqSystem)
