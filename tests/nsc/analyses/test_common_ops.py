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

"""Test common analysis operations."""

import logging

import pytest

from ...utils import (
    assert_entries_in_data_str,
    assert_export_import_task_settings_json,
    assert_max_log_level,
    assert_task_output_generate_plot_image,
    assert_task_output_generate_pyvista_plot_image,
    assert_task_output_serialization_correct,
    evaluate_lazy_settings,
)


@pytest.mark.parametrize(
    "analysis_name_settings",
    (
        ("detector_viewer", {"show_as": "false color", "smoothing": 1, "data_type": "phase"}),
        (
            "nsc_surface_sag",
            {
                "face": 2,
                "sampling": "129x129",
                "remove": "bfs",
                "bfs_reverse": True,
                "probe_offset": 0.1,
            },
        ),
        (
            "nsc_surface_sag_cross",
            {
                "face": "back",
                "sampling": "129x129",
                "remove": "bfs",
                "mode": "y",
            },
        ),
        (
            "nsc_geometric_mtf",
            {
                "max_freq": 50,
                "ray_filter": "SEQ1",
            },
        ),
    ),
)
def test_analysis_export_import_settings_json(nsc_sys_for_analyses, analysis_name_settings, tmp_path, caplog):
    opsys = nsc_sys_for_analyses

    name, settings = analysis_name_settings
    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with getattr(opsys.analyses, f"open_{name}")() as an:
        assert_export_import_task_settings_json(an, tmp_path, **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "detector_viewer",
        "nsc_surface_sag",
        "nsc_surface_sag_cross",
        "nsc_geometric_mtf",
    ),
)
def test_analysis_output_metadata_str(nsc_sys_for_analyses, analysis_name, caplog):
    opsys = nsc_sys_for_analyses

    out = getattr(opsys.analyses, f"run_{analysis_name}")()

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "detector_viewer",
        "nsc_surface_sag",
        "nsc_surface_sag_cross",
        "nsc_geometric_mtf",
    ),
)
@pytest.mark.parametrize("ext", (".json", ".pkl"))
def test_analysis_output_serialize(nsc_sys_for_analyses, analysis_name, ext, tmp_path, caplog):
    opsys = nsc_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        assert_task_output_serialization_correct(an, (tmp_path / analysis_name).with_suffix(ext))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "detector_viewer",
        "nsc_surface_sag",
        "nsc_surface_sag_cross",
        "nsc_geometric_mtf",
    ),
)
def test_analysis_output_retrieve_results_text(nsc_sys_for_analyses, analysis_name, caplog):
    opsys = nsc_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        out = an.run()

        assert out.retrieve_results_text() != ""

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name_plot_settings",
    (
        "detector_viewer",
        "nsc_surface_sag",
        ("nsc_surface_sag", {"plot_type": "contourf"}),
        "nsc_surface_sag_cross",
        "nsc_geometric_mtf",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_analysis_output_generate_plot_image(nsc_sys_for_analyses, analysis_name_plot_settings, ext, tmp_path, caplog):
    opsys = nsc_sys_for_analyses

    try:
        name, settings = analysis_name_plot_settings
    except ValueError:
        name = analysis_name_plot_settings
        settings = {}

    with getattr(opsys.analyses, f"open_{name}")() as an:
        assert_task_output_generate_plot_image(an, (tmp_path / name).with_suffix(ext), **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    ("nsc_surface_sag",),
)
@pytest.mark.parametrize("ext", (".png",))
def test_analysis_output_generate_pyvista_plot_image(nsc_sys_for_analyses, analysis_name, ext, tmp_path, caplog):
    opsys = nsc_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        assert_task_output_generate_pyvista_plot_image(an, (tmp_path / analysis_name).with_suffix(ext))

    assert_max_log_level(caplog.records, logging.INFO)
