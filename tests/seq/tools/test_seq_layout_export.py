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

"""Test sequential layout export tools."""

import logging
from pathlib import Path

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_cross_section_exporter_default_settings(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with opsys.tools.open_cross_section_export() as cse:
        assert cse.is_open

        assert cse.output_file == opsys.filepath.with_suffix(".png")
        assert cse.xpixels == 1920
        assert cse.ypixels == 1080
        assert cse.start_surf == opsys.front_surface
        assert cse.end_surf == opsys.image_surface
        assert cse.num_rays == 7
        assert cse.wave == opsys.primary_wavelength
        assert cse.field == "all"
        assert cse.fletch_rays is False
        assert cse.delete_vignetted is False
        assert cse.only_marginal_chief is False
        assert cse.surf_line_thickness == "standard"
        assert cse.ray_line_thickness == "standard"
        assert cse.color_rays_by == "fields"

    assert not cse.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"ray_line_thickness": "thin", "color_rays_by": "wavelength"},
        {"surf_line_thickness": "thick", "fletch_rays": True, "wave": "all"},
        {"field": 1, "wave": 2, "xpixels": 800, "ypixels": 600, "delete_vignetted": True},
    ),
)
def test_exec_cross_section_export(seq_sys_for_tools, settings, tmp_path, caplog):
    opsys = seq_sys_for_tools

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    settings.setdefault("output_file", tmp_path / "cross_section_export_test.png")
    out = opsys.tools.run_cross_section_export(**settings)

    nx, ny = settings.get("xpixels", 1920), settings.get("ypixels", 1080)
    assert out.metadata.resolution == (nx, ny)
    assert out.metadata.image_file == Path(settings["output_file"])
    assert out.metadata.image_file.is_file()
    assert out.read_image_data().shape == (ny, nx, 4)  # Expect RGBA data
    assert out.delete_image_file() is True

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_3d_layout_exporter_default_settings(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with opsys.tools.open_3d_layout_export() as cse:
        assert cse.is_open

        assert cse.output_file == opsys.filepath.with_suffix(".png")
        assert cse.xpixels == 1920
        assert cse.ypixels == 1080
        assert cse.start_surf == opsys.front_surface
        assert cse.end_surf == opsys.image_surface
        assert cse.num_rays == 7
        assert cse.wave == opsys.primary_wavelength
        assert cse.field == "all"
        assert cse.ray_pattern == "xy-fan"
        assert cse.fletch_rays is False
        assert cse.delete_vignetted is False
        assert cse.surf_line_thickness == "standard"
        assert cse.ray_line_thickness == "standard"
        assert cse.color_rays_by == "fields"
        assert cse.hide_faces is False
        assert cse.hide_edges is False
        assert cse.hide_xbars is False
        assert cse.draw_paraxial_pupils is False
        assert cse.draw_real_entrance_pupils is False
        assert cse.draw_real_exit_pupils is False
        assert cse.split_nsc_rays is False
        assert cse.scatter_nsc_rays is False
        assert cse.camera_elev == zmx.Quantity(0, "deg")
        assert cse.camera_azim == zmx.Quantity(0, "deg")
        assert cse.camera_roll == zmx.Quantity(0, "deg")

    assert not cse.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"ray_line_thickness": "thin", "draw_paraxial_pupils": True, "hide_xbars": True},
        {"surf_line_thickness": "thick", "fletch_rays": True, "wave": "all"},
        {"field": 1, "wave": 2, "xpixels": 800, "ypixels": 600, "delete_vignetted": True},
        {"draw_real_entrance_pupils": True, "draw_real_exit_pupils": True, "fletch_rays": True, "hide_faces": True},
    ),
)
def test_exec_3d_layout_export(seq_sys_for_tools, settings, tmp_path, caplog):
    opsys = seq_sys_for_tools

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    settings.setdefault("output_file", tmp_path / "3d_layout_export_test.png")

    needs_ray_aiming = settings.get("draw_paraxial_pupils", False) or settings.get("draw_real_entrance_pupils", False)
    has_ray_aiming = opsys.system_data.ray_aiming.is_enabled
    if needs_ray_aiming and not has_ray_aiming:
        opsys.system_data.ray_aiming.enable("paraxial")

    out = opsys.tools.run_3d_layout_export(**settings)

    nx, ny = settings.get("xpixels", 1920), settings.get("ypixels", 1080)
    assert out.metadata.resolution == (nx, ny)
    assert out.metadata.image_file == Path(settings["output_file"])
    assert out.metadata.image_file.is_file()
    assert out.read_image_data().shape == (ny, nx, 4)  # Expect RGBA data
    assert out.delete_image_file() is True

    if needs_ray_aiming and not has_ray_aiming:
        opsys.system_data.ray_aiming.disable()

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_shaded_model_exporter_default_settings(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with opsys.tools.open_shaded_model_export() as cse:
        assert cse.is_open

        assert cse.output_file == opsys.filepath.with_suffix(".png")
        assert cse.xpixels == 1920
        assert cse.ypixels == 1080
        assert cse.start_surf == opsys.front_surface
        assert cse.end_surf == opsys.image_surface
        assert cse.num_rays == 45
        assert cse.wave == opsys.primary_wavelength
        assert cse.field == "all"
        assert cse.ray_pattern == "ring"
        assert cse.fletch_rays is False
        assert cse.delete_vignetted is False
        assert cse.surf_line_thickness == "standard"
        assert cse.ray_line_thickness == "standard"
        assert cse.color_rays_by == "fields"
        assert cse.opacity == "consider"
        assert cse.brightness == zmx.Quantity("50%")
        assert cse.draw_section == zmx.Quantity("100%")
        assert cse.split_nsc_rays is False
        assert cse.scatter_nsc_rays is False
        assert cse.angular_segments == 32
        assert cse.radial_segments == 16
        assert cse.camera_elev == zmx.Quantity(0, "deg")
        assert cse.camera_azim == zmx.Quantity(0, "deg")
        assert cse.camera_roll == zmx.Quantity(0, "deg")

    assert not cse.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"ray_line_thickness": "thinnest", "opacity": "50%", "radial_segments": 32, "angular_segments": 64},
        {"ray_pattern": "ring", "brightness": "80%", "camera_elev": 31.1},
        {"surf_line_thickness": "thick", "fletch_rays": True, "wave": "all", "draw_section": 50},
        {"field": 1, "wave": 2, "xpixels": 800, "ypixels": 600, "delete_vignetted": True},
    ),
)
def test_exec_shaded_model_export(seq_sys_for_tools, settings, tmp_path, caplog):
    opsys = seq_sys_for_tools

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    settings.setdefault("output_file", tmp_path / "shaded_model_export_test.png")
    out = opsys.tools.run_shaded_model_export(**settings)

    nx, ny = settings.get("xpixels", 1920), settings.get("ypixels", 1080)
    assert out.metadata.resolution == (nx, ny)
    assert out.metadata.image_file == Path(settings["output_file"])
    assert out.metadata.image_file.is_file()
    assert out.read_image_data().shape == (ny, nx, 4)  # Expect RGBA data
    assert out.delete_image_file() is True

    assert_max_log_level(caplog.records, logging.INFO)
