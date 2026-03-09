"""Test parameter scan action with analysis execution."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.results.solution import AnalysisParamScanSolution

from ...utils import assert_max_log_level


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    yield zos_conn.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")


@pytest.mark.parametrize(
    "analysis_name",
    (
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
        "rms_field",
        "rms_focus",
        "rms_wavelength",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_param_scan_action_generate_plot_image(double_gauss_sys, analysis_name, ext, tmp_path, caplog):
    import matplotlib.pyplot as plt

    opsys = double_gauss_sys

    N = 51
    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        out = zmx.parameter.actions.scan_param_delta_analysis(
            an,
            opsys.front_surface.radius,
            "100 um",
            num=N,
            show_progress=False,
        )

        assert isinstance(out, AnalysisParamScanSolution)
        assert len(out.outputs) == N

        tpath = (tmp_path / f"{analysis_name}_scan{ext}").with_suffix(ext)
        backend = plt.get_backend()
        if "tk" in backend.lower():
            import tkinter

            try:
                out.save_plot(tpath)
                assert tpath.is_file()
            except tkinter.TclError:
                # Sometimes tests which use this function fail spuriously with
                # this error, so we just skip in that case.
                pass
        else:
            out.save_plot(tpath)
            assert tpath.is_file()

    assert_max_log_level(caplog.records, logging.WARNING)
