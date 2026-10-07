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

"""Test non-sequential layout export tools."""

import logging
from pathlib import Path

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_3d_layout_exporter_default_settings(nsc_sys_for_tools, caplog):
    opsys = nsc_sys_for_tools

    with opsys.tools.open_3d_layout_export() as cse:
        assert cse.is_open

        assert cse.output_file == opsys.filepath.with_suffix(".png")
        assert cse.xpixels == 1920
        assert cse.ypixels == 1080
        assert cse.zrd_file is None
        assert cse.ray_filter is None
        assert cse.use_polarization is False
        assert cse.fletch_rays is False
        assert cse.surf_line_thickness == "standard"
        assert cse.ray_line_thickness == "standard"
        assert cse.color_rays_by == "source"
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
        {"ray_line_thickness": "thin"},
        {"surf_line_thickness": "thick", "fletch_rays": True, "use_polarization": True, "color_rays_by": "segment"},
        {"xpixels": 800, "ypixels": 600},
    ),
)
def test_exec_3d_layout_export(nsc_sys_for_tools, settings, tmp_path, caplog):
    opsys = nsc_sys_for_tools

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    settings.setdefault("output_file", tmp_path / "3d_layout_export_test.png")

    out = opsys.tools.run_3d_layout_export(**settings)

    nx, ny = settings.get("xpixels", 1920), settings.get("ypixels", 1080)
    assert out.metadata.resolution == (nx, ny)
    assert out.metadata.image_file == Path(settings["output_file"])
    assert out.metadata.image_file.is_file()
    assert out.read_image_data().shape == (ny, nx, 4)  # Expect RGBA data
    assert out.delete_image_file() is True

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_shaded_model_exporter_default_settings(nsc_sys_for_tools, caplog):
    opsys = nsc_sys_for_tools

    with opsys.tools.open_shaded_model_export() as cse:
        assert cse.is_open

        assert cse.output_file == opsys.filepath.with_suffix(".png")
        assert cse.xpixels == 1920
        assert cse.ypixels == 1080
        assert cse.fletch_rays is False
        assert cse.surf_line_thickness == "standard"
        assert cse.ray_line_thickness == "standard"
        assert cse.color_rays_by == "source"
        assert cse.opacity == "consider"
        assert cse.brightness == zmx.Quantity("50%")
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
        {"ray_line_thickness": "thinnest", "opacity": "50%"},
        {"brightness": "80%", "camera_elev": 31.1},
        {"surf_line_thickness": "thick", "fletch_rays": True},
        {"xpixels": 800, "ypixels": 600},
    ),
)
def test_exec_shaded_model_export(nsc_sys_for_tools, settings, tmp_path, caplog):
    opsys = nsc_sys_for_tools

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
