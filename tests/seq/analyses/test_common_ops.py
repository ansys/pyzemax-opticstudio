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


def test_close_all_open_analyses(seq_sys_for_analyses):
    opsys = seq_sys_for_analyses

    assert opsys.analyses.count_open == opsys.TheSystem.Analyses.NumberOfAnalyses

    opsys.analyses.close_all()
    assert opsys.analyses.count_open == 0
    assert opsys.TheSystem.Analyses.NumberOfAnalyses == 0


@pytest.mark.parametrize(
    "analysis_name_settings",
    (
        (
            "single_ray_trace",
            {
                "field": "opsys.fields.minimum_y",
                "wave": "opsys.wavelengths.primary",
                "use_global": True,
            },
        ),
        (
            "seidel_coefficients",
            {
                "wave": "opsys.wavelengths.minimum",
            },
        ),
        (
            "standard_spot",
            {
                "surf": "opsys.stop_surface",
                "field": "opsys.system_data.fields.maximum_mag",
                "wave": "opsys.primary_wavelength",
                "use_pol": True,
                "ray_density": 10,
                "pattern": "square",
            },
        ),
        (
            "opd_fan",
            {
                "surf": "opsys.stop_surface",
                "field": "opsys.system_data.fields.maximum_y",
                "wave": "opsys.primary_wavelength",
                "num_rays": 50,
                "check_aper": False,
            },
        ),
        (
            "pupil_aberration_fan",
            {
                "field": "opsys.system_data.fields.minimum_y",
                "wave": "opsys.system_data.wavelengths.maximum",
                "num_rays": 30,
                "vignette_pupil": False,
            },
        ),
        (
            "ray_fan",
            {
                "surf": "opsys.stop_surface.number",
                "field": "opsys.system_data.fields.maximum_mag",
                "num_rays": 90,
                "check_aper": False,
            },
        ),
        ("longitudinal_aberration", {}),
        (
            "lateral_color",
            {
                "all_waves": True,
                "use_real_rays": False,
                "include_airy_disk": False,
            },
        ),
        (
            "field_curvature_and_distortion",
            {
                "wave": "opsys.primary_wavelength",
                "orientation": "+x",
                "distortion_type": "ftheta",
                "use_relative_distortion": False,
            },
        ),
        (
            "chromatic_focal_shift",
            {
                "pupil_zone": 0.8,
            },
        ),
        (
            "fft_mtf",
            {
                "field": "opsys.system_data.fields.maximum_x",
                "wave": "opsys.primary_wavelength",
                "mtf_type": "phase",
                "sampling": "512x512",
                "show_diff_lim": True,
                "use_pol": True,
            },
        ),
        (
            "fft_tfm",
            {
                "field": "opsys.system_data.fields.maximum_x",
                "wave": "opsys.primary_wavelength",
                "mtf_type": "phase",
                "sampling": "512x512",
                "use_pol": True,
                "delta_focus": 0.05,
                "num_of_steps": 7,
            },
        ),
        (
            "huygens_mtf",
            {
                "field": "opsys.system_data.fields.minimum_x",
                "wave": "opsys.primary_wavelength",
                "image_sampling": "512x512",
                "pupil_sampling": "256x256",
                "use_pol": True,
                "image_delta": 0.1,
            },
        ),
        (
            "huygens_tfm",
            {
                "field": "opsys.system_data.fields.minimum_x",
                "wave": "opsys.primary_wavelength",
                "image_sampling": "512x512",
                "pupil_sampling": "256x256",
                "use_pol": True,
                "image_delta": 0.1,
                "delta_focus": 0.05,
                "num_of_steps": 7,
            },
        ),
        (
            "geometric_mtf",
            {
                "field": 1,
                "wave": "opsys.primary_wavelength",
                "sampling": "512x512",
                "multiply_by_diff_lim": False,
                "use_pol": True,
                "scatter_rays": True,
            },
        ),
        (
            "geometric_tfm",
            {
                "field": 1,
                "wave": "opsys.primary_wavelength",
                "sampling": "512x512",
                "multiply_by_diff_lim": False,
                "use_pol": True,
                "scatter_rays": True,
                "delta_focus": 0.05,
                "num_of_steps": 7,
            },
        ),
        (
            "fft_psf",
            {
                "field": 1,
                "wave": "opsys.primary_wavelength",
                "psf_type": "real",
                "sampling": "256x256",
                "use_pol": True,
                "image_delta": 0.01,
            },
        ),
        (
            "huygens_psf",
            {
                "field": "opsys.system_data.fields.maximum_mag",
                "wave": "opsys.primary_wavelength",
                "psf_type": "real",
                "image_sampling": "256x256",
                "pupil_sampling": "512x512",
                "use_pol": True,
                "image_delta": 0.01,
                "use_centroid": True,
            },
        ),
        (
            "fft_psf_line_edge_spread",
            {
                "field": 1,
                "wave": "opsys.primary_wavelength",
                "spread": "edge",
                "psf_type": "y-phase",
                "sampling": "256x256",
                "use_coherence": True,
            },
        ),
        (
            "rms_field",
            {
                "data_type": "spot",
                "field_density": 80,
                "method": "rect_array",
                "ray_density": "256x256",
                "refer_to": "chief",
                "use_pol": True,
                "remove_vign": False,
            },
        ),
        (
            "rms_focus",
            {
                "data_type": "spot",
                "focus_density": 50,
                "method": "rect_array",
                "ray_density": "256x256",
                "refer_to": "chief",
                "use_pol": True,
                "min_defocus": "-100 um",
                "max_defocus": "100 um",
            },
        ),
        (
            "rms_wavelength",
            {
                "data_type": "spot",
                "wave_density": 95,
                "method": "rect_array",
                "ray_density": "1024x1024",
                "refer_to": "chief",
                "use_pol": True,
            },
        ),
        (
            "rms_field_map",
            {
                "data_type": "spot",
                "x_field_size": 10,
                "y_field_size": 10,
                "x_field_sampling": 11,
                "y_field_sampling": 11,
                "ref_field": "opsys.system_data.fields.maximum_mag",
            },
        ),
        (
            "wavefront_map",
            {
                "field": 1,
                "wave": 1,
                "sampling": "256x256",
                "polarization": "ey",
                "ref_to_primary": True,
                "remove_tilt": True,
            },
        ),
        (
            "physical_optics_propagation",
            {
                "x_sampling": 64,
                "y_sampling": 128,
                "beam_type": "gaussian_waist",
                "waist_x": 0.01,
                "waist_y": 0.02,
                "data_type": "phase",
                "zoom": 1,
            },
        ),
        (
            "relative_illumination",
            {
                "wave": "opsys.primary_wavelength",
                "scan_type": "+y",
                "ray_density": 10,
                "field_density": 20,
                "used_pol": False,
                "remove_vignetting": True,
            },
        ),
        (
            "coating_reflection_vs_angle",
            {
                "surf": "opsys.stop_surface",
                "wave": "opsys.primary_wavelength",
                "min_angle": 10,
                "max_angle": 80,
            },
        ),
        (
            "coating_transmission_vs_angle",
            {
                "surf": "opsys.stop_surface",
                "wave": "opsys.primary_wavelength",
                "min_angle": 5,
                "max_angle": 70,
            },
        ),
        (
            "coating_absorption_vs_angle",
            {
                "surf": "opsys.stop_surface",
                "wave": "opsys.primary_wavelength",
                "min_angle": 15,
                "max_angle": 75,
            },
        ),
        (
            "coating_reflection_vs_wavelength",
            {
                "surf": "opsys.stop_surface",
                "min_wave": 0.45,
                "max_wave": 0.65,
                "angle": 20,
            },
        ),
        (
            "coating_transmission_vs_wavelength",
            {
                "surf": "opsys.stop_surface",
                "min_wave": 0.42,
                "max_wave": 0.68,
                "angle": 15,
            },
        ),
        (
            "coating_absorption_vs_wavelength",
            {
                "surf": "opsys.stop_surface",
                "min_wave": 0.4,
                "max_wave": 0.7,
                "angle": 10,
            },
        ),
    ),
)
def test_analysis_export_import_settings_json(seq_sys_for_analyses, analysis_name_settings, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    name, settings = analysis_name_settings
    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with getattr(opsys.analyses, f"open_{name}")() as an:
        assert_export_import_task_settings_json(an, tmp_path, **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name_settings",
    (
        (
            "surface_phase",
            {
                "surf": 2,
                "sampling": "257x257",
                "remove_piston": True,
                "remove_tilt_x": True,
            },
        ),
        (
            "surface_phase_cross",
            {
                "surf": 2,
                "angle": 35.5,
                "sampling": "513",
                "remove_tilt_x": True,
                "remove_tilt_y": True,
            },
        ),
        (
            "surface_phase_slope",
            {
                "surf": 2,
                "sampling": "129x129",
                "remove_piston": True,
                "remove_power": True,
            },
        ),
        (
            "surface_phase_slope_cross",
            {
                "surf": 2,
                "angle": 35.5,
                "sampling": "257",
                "remove_tilt_x": True,
                "remove_tilt_y": True,
                "remove_power": True,
            },
        ),
    ),
)
def test_phase_analysis_export_import_settings_json(
    seq_sys_for_phase_analyses, analysis_name_settings, tmp_path, caplog
):
    opsys, surf = seq_sys_for_phase_analyses

    name, settings = analysis_name_settings
    settings = evaluate_lazy_settings(settings, opsys=opsys)
    if settings.get("surf") and settings.get("surf") != surf:
        settings["surf"] = surf

    with getattr(opsys.analyses, f"open_{name}")() as an:
        assert_export_import_task_settings_json(an, tmp_path, **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "single_ray_trace",
        "seidel_coefficients",
        "standard_spot",
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "full_field_aberration",
        "longitudinal_aberration",
        "lateral_color",
        "field_curvature_and_distortion",
        "chromatic_focal_shift",
        "fft_mtf",
        "huygens_mtf",
        "huygens_tfm",
        "geometric_mtf",
        "geometric_tfm",
        "fft_psf",
        "huygens_psf",
        "fft_psf_line_edge_spread",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "rms_field_map",
        "wavefront_map",
        "surface_sag",
        "surface_sag_cross",
        "surface_slope",
        "surface_slope_cross",
        "surface_curvature",
        "surface_curvature_cross",
        "surface_phase",
        "surface_phase_cross",
        "surface_phase_slope",
        "surface_phase_slope_cross",
        "relative_illumination",
        "coating_reflection_vs_angle",
        "coating_transmission_vs_angle",
        "coating_absorption_vs_angle",
        "coating_reflection_vs_wavelength",
        "coating_transmission_vs_wavelength",
        "coating_absorption_vs_wavelength",
    ),
)
def test_analysis_output_metadata_str(seq_sys_for_slow_analyses, analysis_name, caplog):
    opsys = seq_sys_for_slow_analyses

    out = getattr(opsys.analyses, f"run_{analysis_name}")()

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_fft_tfm_analysis_output_metadata_str(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    if opsys.filepath.name == "Wide angle lens 100 degree field.zmx":
        with pytest.raises(RuntimeError) as excinfo:
            out = getattr(opsys.analyses, f"run_fft_tfm")()
        assert "No data series found in the results." in str(excinfo.value)
    else:
        out = getattr(opsys.analyses, f"run_fft_tfm")()
        assert_entries_in_data_str(str(out), type(out.metadata))
        assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "fft_mtf_vs_field",
        "huygens_mtf_vs_field",
        "geometric_mtf_vs_field",
    ),
)
def test_mtf_vs_field_analysis_output_metadata_str(seq_sys_for_analyses, analysis_name, caplog):
    opsys = seq_sys_for_analyses

    out = getattr(opsys.analyses, f"run_{analysis_name}")(freq_1=20)

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "full_field_aberration",
        "longitudinal_aberration",
        "lateral_color",
        "field_curvature_and_distortion",
        "chromatic_focal_shift",
        "fft_mtf",
        "fft_mtf_vs_field",
        "huygens_mtf",
        "huygens_mtf_vs_field",
        "huygens_tfm",
        "geometric_mtf",
        "geometric_mtf_vs_field",
        "geometric_tfm",
        "fft_psf",
        "huygens_psf",
        "fft_psf_line_edge_spread",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "rms_field_map",
        "wavefront_map",
        "surface_sag",
        "surface_sag_cross",
        "surface_slope",
        "surface_slope_cross",
        "surface_curvature",
        "surface_curvature_cross",
        "surface_phase",
        "surface_phase_cross",
        "surface_phase_slope",
        "surface_phase_slope_cross",
        "relative_illumination",
        "coating_reflection_vs_angle",
        "coating_transmission_vs_angle",
        "coating_absorption_vs_angle",
        "coating_reflection_vs_wavelength",
        "coating_transmission_vs_wavelength",
        "coating_absorption_vs_wavelength",
    ),
)
@pytest.mark.parametrize("ext", (".json", ".pkl"))
def test_analysis_output_serialize(seq_sys_for_analyses, analysis_name, ext, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        assert_task_output_serialization_correct(an, (tmp_path / analysis_name).with_suffix(ext))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "single_ray_trace",
        "seidel_coefficients",
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "longitudinal_aberration",
        "lateral_color",
        "field_curvature_and_distortion",
        "chromatic_focal_shift",
        "fft_mtf",
        "huygens_mtf",
        "huygens_tfm",
        "geometric_mtf",
        "geometric_tfm",
        "fft_psf",
        "huygens_psf",
        "fft_psf_line_edge_spread",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "rms_field_map",
        "wavefront_map",
        "surface_sag",
        "surface_sag_cross",
        "surface_slope",
        "surface_slope_cross",
        "surface_curvature",
        "surface_curvature_cross",
        "surface_phase",
        "surface_phase_cross",
        "surface_phase_slope",
        "surface_phase_slope_cross",
        "relative_illumination",
        "coating_reflection_vs_angle",
        "coating_transmission_vs_angle",
        "coating_absorption_vs_angle",
        "coating_reflection_vs_wavelength",
        "coating_transmission_vs_wavelength",
        "coating_absorption_vs_wavelength",
    ),
)
def test_analysis_output_retrieve_results_text(seq_sys_for_analyses, analysis_name, caplog):
    opsys = seq_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        out = an.run()

        assert out.retrieve_results_text() != ""

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("ext", (".json", ".pkl"))
def test_fft_tfm_analysis_output_serialize(seq_sys_for_analyses, ext, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    if opsys.filepath.name == "Wide angle lens 100 degree field.zmx":
        with pytest.raises(RuntimeError) as excinfo:
            with getattr(opsys.analyses, f"open_fft_tfm")() as an:
                assert_task_output_serialization_correct(an, (tmp_path / "fft_tfm").with_suffix(ext))
        assert "No data series found in the results." in str(excinfo.value)
    else:
        with getattr(opsys.analyses, f"open_fft_tfm")() as an:
            assert_task_output_serialization_correct(an, (tmp_path / "fft_tfm").with_suffix(ext))
        assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name_plot_settings",
    (
        "single_ray_trace",
        ("single_ray_trace", {"plot_type": ("z", "n")}),
        ("single_ray_trace", {"plot_type": ("surf", "angle")}),
        "seidel_coefficients",
        ("seidel_coefficients", {"plot_type": "longitudinal"}),
        "standard_spot",
        ("standard_spot", {"split": None}),
        ("standard_spot", {"split": "field + wave"}),
        ("standard_spot", {"split": "wave + field"}),
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "full_field_aberration",
        "longitudinal_aberration",
        "lateral_color",
        "field_curvature_and_distortion",
        "chromatic_focal_shift",
        "fft_mtf",
        ("fft_mtf", {"logy": True}),
        "fft_mtf_vs_field",
        ("fft_mtf_vs_field", {"logy": True}),
        "huygens_mtf",
        ("huygens_mtf", {"logy": True}),
        "huygens_mtf_vs_field",
        ("huygens_mtf_vs_field", {"logy": True}),
        "huygens_tfm",
        ("huygens_tfm", {"logy": True}),
        "geometric_mtf",
        ("geometric_mtf", {"logy": True}),
        "geometric_mtf_vs_field",
        ("geometric_mtf_vs_field", {"logy": True}),
        "geometric_tfm",
        "fft_psf",
        ("fft_psf", {"plot_type": "surface"}),
        "huygens_psf",
        ("huygens_psf", {"plot_type": "contourf"}),
        "fft_psf_line_edge_spread",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "rms_field_map",
        "wavefront_map",
        ("wavefront_map", {"plot_type": "contour"}),
        "relative_illumination",
        ("relative_illumination", {"logy": True}),
        "coating_reflection_vs_angle",
        "coating_transmission_vs_angle",
        "coating_absorption_vs_angle",
        "coating_reflection_vs_wavelength",
        "coating_transmission_vs_wavelength",
        "coating_absorption_vs_wavelength",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_analysis_output_generate_plot_image(seq_sys_for_analyses, analysis_name_plot_settings, ext, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    try:
        name, settings = analysis_name_plot_settings
    except ValueError:
        name = analysis_name_plot_settings
        settings = {}

    with getattr(opsys.analyses, f"open_{name}")() as an:
        if name == "single_ray_trace":  # single ray trace needs global coordinates to plot rays currently
            an.use_global = True
        assert_task_output_generate_plot_image(an, (tmp_path / name).with_suffix(ext), **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "fft_psf",
        "huygens_psf",
        "wavefront_map",
        "surface_sag",
        "surface_curvature",
        "surface_phase",
        "surface_slope",
        "rms_field_map",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_analysis_output_generate_pyvista_plot_image(seq_sys_for_analyses, analysis_name, ext, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        assert_task_output_generate_pyvista_plot_image(an, (tmp_path / analysis_name).with_suffix(ext))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("ext", (".png",))
def test_fft_tfm_analysis_output_generate_plot_image(seq_sys_for_analyses, ext, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    if opsys.filepath.name == "Wide angle lens 100 degree field.zmx":
        with pytest.raises(RuntimeError) as excinfo:
            with getattr(opsys.analyses, f"open_fft_tfm")() as an:
                assert_task_output_generate_plot_image(an, (tmp_path / "fft_tfm").with_suffix(ext))
        assert "No data series found in the results." in str(excinfo.value)
    else:
        with getattr(opsys.analyses, f"open_fft_tfm")() as an:
            assert_task_output_generate_plot_image(an, (tmp_path / "fft_tfm").with_suffix(ext))

        assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name_plot_settings",
    (
        "surface_sag",
        ("surface_sag", {"plot_type": "contour"}),
        "surface_sag_cross",
        "surface_slope",
        ("surface_slope", {"plot_type": "contour"}),
        "surface_slope_cross",
        "surface_curvature",
        ("surface_curvature", {"plot_type": "contour"}),
        "surface_curvature_cross",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_sag_analysis_output_generate_plot_image(
    seq_sys_for_analyses, analysis_name_plot_settings, ext, tmp_path, caplog
):
    opsys = seq_sys_for_analyses

    try:
        name, settings = analysis_name_plot_settings
    except ValueError:
        name = analysis_name_plot_settings
        settings = {}

    with getattr(opsys.analyses, f"open_{name}")() as an:
        an.settings(surf=2)
        assert_task_output_generate_plot_image(an, (tmp_path / name).with_suffix(ext), **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name_plot_settings",
    (
        "surface_phase",
        ("surface_phase", {"plot_type": "contour"}),
        "surface_phase_cross",
        "surface_phase_slope",
        ("surface_phase_slope", {"plot_type": "contour"}),
        "surface_phase_slope_cross",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_phase_analysis_output_generate_plot_image(
    seq_sys_for_phase_analyses, analysis_name_plot_settings, ext, tmp_path, caplog
):
    opsys, surf = seq_sys_for_phase_analyses

    try:
        name, settings = analysis_name_plot_settings
    except ValueError:
        name = analysis_name_plot_settings
        settings = {}

    with getattr(opsys.analyses, f"open_{name}")() as an:
        an.settings(surf=surf)
        assert_task_output_generate_plot_image(an, (tmp_path / name).with_suffix(ext), **settings)

    assert_max_log_level(caplog.records, logging.INFO)
