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

"""Test NSC surface analyses."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_nsc_surface_sag_default_settings(nsc_sys_for_analyses, caplog):
    opsys = nsc_sys_for_analyses

    with opsys.analyses.open_nsc_surface_sag() as an:
        assert an.is_open

        assert isinstance(an.obj, zmx.typing.NscObject)
        assert not an.obj.is_source
        assert isinstance(an.face, zmx.typing.NscObjectFace)
        assert an.face in an.obj.faces
        assert an.sampling == "65x65"
        assert an.offset.m == 0.0
        assert an.width.m > 0.0
        assert an.xdec.m == 0.0
        assert an.ydec.m == 0.0
        assert an.rotation.m == 0.0
        assert an.keep_tilt is False
        assert an.remove is None
        assert an.bfs_reverse is False
        assert an.probe_offset.m != 0.0
        assert an.keep_zrd is False

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"sampling": "33x33", "rotation": "34 deg"},
        {"remove": "bfs", "bfs_reverse": True},
    ),
)
def test_exec_nsc_surface_sag(nsc_sys_for_analyses, settings, caplog):
    opsys = nsc_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_nsc_surface_sag(**settings)

    assert out.units_x == opsys.lens_units
    assert out.units_y == opsys.lens_units
    assert out.units_z == opsys.lens_units
    assert out.z.m.shape == out.shape
    expect_shape = tuple(int(s) for s in settings.get("sampling", "129x129").split("x"))
    assert out.shape == expect_shape

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_nsc_surface_sag_cross_default_settings(nsc_sys_for_analyses, caplog):
    opsys = nsc_sys_for_analyses

    with opsys.analyses.open_nsc_surface_sag_cross() as an:
        assert an.is_open

        assert isinstance(an.obj, zmx.typing.NscObject)
        assert not an.obj.is_source
        assert isinstance(an.face, zmx.typing.NscObjectFace)
        assert an.face in an.obj.faces
        assert an.sampling == "65x65"
        assert an.offset.m == 0.0
        assert an.width.m > 0.0
        assert an.xdec.m == 0.0
        assert an.ydec.m == 0.0
        assert an.rotation.m == 0.0
        assert an.keep_tilt is False
        assert an.remove is None
        assert an.bfs_reverse is False
        assert an.probe_offset.m != 0.0
        assert an.keep_zrd is False
        assert an.mode == "x"

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"sampling": "33x33", "rotation": "-65 deg"},
        {"remove": "bfs", "bfs_reverse": False, "mode": "y"},
    ),
)
def test_exec_nsc_surface_sag_cross(nsc_sys_for_analyses, settings, caplog):
    opsys = nsc_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_nsc_surface_sag_cross(**settings)

    assert out.units_x == opsys.lens_units
    assert out.units_y == opsys.lens_units
    expect_shape = (int(settings.get("sampling", "129x129").split("x")[0]),)
    assert out.y.m.shape == expect_shape

    assert_max_log_level(caplog.records, logging.INFO)


def test_nsc_surface_sag_setting_face(nsc_sys_for_analyses):
    opsys = nsc_sys_for_analyses

    stdlens = opsys.find_type("StandardLens")
    assert stdlens is not None

    with opsys.analyses.open_nsc_surface_sag() as an:
        assert an.obj is stdlens

        # Test setting the face by number
        an.face = 1
        assert an.face == stdlens.faces[1]

        # Test setting the face directly
        an.face = stdlens.faces[1]
        assert an.face == stdlens.faces[1]

        # Test setting the face by name (case-insensitive)
        an.face = "back"
        assert an.face == stdlens.faces[2]

        # Test incorrect face number
        with pytest.raises(ValueError, match="Face index 10 is out of range"):
            an.face = 10

        # Test incorrect face name
        with pytest.raises(ValueError, match="Face 'nonexistent' not found for NSC object"):
            an.face = "nonexistent"


def test_exec_nsc_surface_sag_surf_arg(nsc_sys_for_analyses):
    opsys = nsc_sys_for_analyses

    stdlens = opsys.find_type("StandardLens")
    assert stdlens is not None
    surf = stdlens.faces[2]

    out = opsys.analyses.run_nsc_surface_sag(surf=surf, sampling="33x33")
    assert out.metadata.face == surf.name
    assert out.shape == (33, 33)

    out = opsys.analyses.run_nsc_surface_sag_cross(surf=surf, sampling="33x33", mode="y")
    assert out.metadata.face == surf.name
    assert out.metadata.axis == "y"
    assert out.y.m.shape == (33,)

    with opsys.analyses.open_nsc_surface_sag() as an:
        with pytest.raises(ValueError, match="Specify either surf, or obj and face"):
            an.run(surf=surf, obj=stdlens, sampling="33x33")
