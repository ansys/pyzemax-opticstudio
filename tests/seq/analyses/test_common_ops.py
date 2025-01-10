"""Test common analysis operations."""

import logging

import pytest

from ...utils import (
    assert_entries_in_data_str,
    assert_export_import_task_settings_json,
    assert_max_log_level,
    assert_task_output_generate_plot_image,
    assert_task_output_serialization_correct,
    evaluate_lazy_settings,
)


@pytest.mark.parametrize(
    "analysis_name_settings",
    (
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
    ),
)
def test_analysis_export_import_settings_json(
    seq_sys_for_analyses, analysis_name_settings, tmp_path, caplog
):
    opsys = seq_sys_for_analyses

    name, settings = analysis_name_settings
    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with getattr(opsys.analyses, f"open_{name}")() as an:
        assert_export_import_task_settings_json(an, tmp_path, **settings)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "standard_spot",
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "longitudinal_aberration",
        "lateral_color",
        "fft_mtf",
        "huygens_mtf",
        "geometric_mtf",
        "fft_psf",
        "huygens_psf",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "wavefront_map",
    ),
)
def test_analysis_output_metadata_str(seq_sys_for_analyses, analysis_name, caplog):
    opsys = seq_sys_for_analyses

    out = getattr(opsys.analyses, f"run_{analysis_name}")()

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name",
    (
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "longitudinal_aberration",
        "lateral_color",
        "fft_mtf",
        "huygens_mtf",
        "geometric_mtf",
        "fft_psf",
        "huygens_psf",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "wavefront_map",
    ),
)
@pytest.mark.parametrize("ext", (".json", ".pkl"))
def test_analysis_output_serialize(seq_sys_for_analyses, analysis_name, ext, tmp_path, caplog):
    opsys = seq_sys_for_analyses

    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        assert_task_output_serialization_correct(an, (tmp_path / analysis_name).with_suffix(ext))

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "analysis_name_plot_settings",
    (
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "longitudinal_aberration",
        "lateral_color",
        "fft_mtf",
        ("fft_mtf", {"logy": True}),
        "huygens_mtf",
        "geometric_mtf",
        "fft_psf",
        ("fft_psf", {"plot_type": "surface"}),
        "huygens_psf",
        ("huygens_psf", {"plot_type": "contourf"}),
        "rms_field",
        "rms_focus",
        "rms_wavelength",
        "wavefront_map",
        ("wavefront_map", {"plot_type": "contour"}),
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_analysis_output_generate_plot_image(
    seq_sys_for_analyses, analysis_name_plot_settings, ext, tmp_path, caplog
):
    opsys = seq_sys_for_analyses

    try:
        name, settings = analysis_name_plot_settings
    except ValueError:
        name = analysis_name_plot_settings
        settings = {}

    with getattr(opsys.analyses, f"open_{name}")() as an:
        assert_task_output_generate_plot_image(an, (tmp_path / name).with_suffix(ext), **settings)

    assert_max_log_level(caplog.records, logging.INFO)
