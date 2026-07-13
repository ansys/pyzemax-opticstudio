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

"""Tests for NSC detector data extraction, plotting, and related properties."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib.axes import Axes
import matplotlib.pyplot as plt
import numpy as np
from numpy.testing import assert_allclose
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.nsc_objects.detectors.rectangle import BaseDetectorRectangleObjectData

_SAMPLE_PATH = "Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx"
_NUM_RAYS_PER_SOURCE = 100
_FLUX_DATA_TYPES = (
    "flux",
    "flux / area",
    "flux / solid angle",
    "absorbed flux",
    "absorbed flux / area",
)
_POLAR_DATA_QUANTITY_TYPES = (
    "power",
    "power / solid angle",
    "lumens",
    "lumens / solid angle",
    "CIE 1931 tristimulus xyz",
)


@pytest.fixture(scope="module")
def nsc_data_sys(zos_conn):
    zos_conn.load_sample(_SAMPLE_PATH)
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system

    for source in opsys_.filter_sources():
        source.num_analysis_rays = _NUM_RAYS_PER_SOURCE

    opsys_.tools.run_nsc_ray_trace()

    yield opsys_


@pytest.fixture(scope="module")
def rect_detector(nsc_data_sys):
    detector = nsc_data_sys.find(lambda obj: obj.data_type == zmx.NscObjectType.DetectorRectangle)
    if detector is None:
        pytest.skip("No DetectorRectangle object found in sample file")

    yield detector.infer_as(zmx.NscObjectType.DetectorRectangle)


@pytest.fixture(scope="module")
def color_detector(nsc_data_sys):
    with nsc_data_sys.make_copy() as opsys_copy:
        color_det = opsys_copy.append(obj_type=zmx.NscObjectType.DetectorColor)
        opsys_copy.tools.run_nsc_ray_trace()

        # If color detector extraction is not supported in the current environment/version,
        # skip the color-only tests.
        try:
            color_det.extract_color_data("power")
        except Exception as ex:  # pragma: no cover
            pytest.skip(f"Color detector extraction unavailable: {ex}")

        yield color_det


@pytest.fixture(scope="module")
def polar_detector(nsc_data_sys):
    with nsc_data_sys.make_copy() as opsys_copy:
        polar_det = opsys_copy.append(obj_type=zmx.NscObjectType.DetectorPolar)
        opsys_copy.tools.run_nsc_ray_trace()

        try:
            polar_det.extract_polar_data("power")
        except Exception as ex:  # pragma: no cover
            pytest.skip(f"Polar detector extraction unavailable: {ex}")

        yield polar_det


def _as_ndarray(data):
    return np.asarray(data.m if hasattr(data, "m") else data)


def test_detector_is_detector_not_source(rect_detector):
    assert rect_detector.is_detector
    assert not rect_detector.is_source


def test_resolution_returns_positive_int_tuple(rect_detector):
    nx, ny = rect_detector.resolution
    assert isinstance(nx, int)
    assert isinstance(ny, int)
    assert nx > 0
    assert ny > 0


def test_num_pixels_equals_resolution_product(rect_detector):
    nx, ny = rect_detector.resolution
    assert rect_detector.num_pixels == nx * ny


def test_num_incident_rays_is_nonnegative_int(rect_detector):
    assert isinstance(rect_detector.num_incident_rays, int)
    assert rect_detector.num_incident_rays >= 0


@pytest.mark.parametrize("data_type", _FLUX_DATA_TYPES)
def test_extract_flux_data_returns_quantity_array(rect_detector, data_type):
    flux = rect_detector.extract_flux_data(data_type)

    assert hasattr(flux, "m")
    values = _as_ndarray(flux)
    assert values.size == rect_detector.num_pixels
    assert np.isfinite(values).all()


def test_extract_flux_data_invalid_type_raises(rect_detector):
    with pytest.raises(ValueError, match="Invalid data_type"):
        rect_detector.extract_flux_data("not-a-real-flux-type")


def test_extract_coherent_data_real_and_imaginary(rect_detector):
    real = rect_detector.extract_coherent_data("real")
    imag = rect_detector.extract_coherent_data("imaginary")

    assert isinstance(real, np.ndarray)
    assert isinstance(imag, np.ndarray)
    assert real.size == rect_detector.num_pixels
    assert imag.size == rect_detector.num_pixels


def test_extract_coherent_data_complex_combines_real_and_imag(rect_detector):
    real = rect_detector.extract_coherent_data("real")
    imag = rect_detector.extract_coherent_data("imaginary")
    complex_data = rect_detector.extract_coherent_data("complex")

    assert complex_data.dtype.kind == "c"
    assert complex_data.size == rect_detector.num_pixels
    assert_allclose(complex_data.real, real)
    assert_allclose(complex_data.imag, imag)


@pytest.mark.parametrize("data_type", ("amplitude", "power"))
def test_extract_coherent_data_quantity_types(rect_detector, data_type):
    data = rect_detector.extract_coherent_data(data_type)

    assert hasattr(data, "m")
    values = _as_ndarray(data)
    assert values.size == rect_detector.num_pixels
    assert np.isfinite(values).all()


def test_total_coherent_values_are_scalar_quantities(rect_detector):
    amp = rect_detector.total_coherent_amplitude
    power = rect_detector.total_coherent_power

    assert np.isscalar(amp.m)
    assert np.isscalar(power.m)


def test_extract_flux_data_from_file_matches_current(rect_detector, tmp_path):
    baseline = rect_detector.extract_flux_data("flux")
    ddr_path = rect_detector.save_data(tmp_path / "extract_from_file.ddr", on_overwrite="pass")

    loaded = rect_detector.extract_flux_data("flux", from_file=ddr_path)
    assert_allclose(_as_ndarray(loaded), _as_ndarray(baseline))


def test_extract_coherent_data_from_file_matches_current(rect_detector, tmp_path):
    baseline = rect_detector.extract_coherent_data("real")
    ddr_path = rect_detector.save_data(tmp_path / "coherent_from_file.ddr", on_overwrite="pass")

    loaded = rect_detector.extract_coherent_data("real", from_file=ddr_path)
    assert_allclose(loaded, baseline)


def test_save_data_writes_file(rect_detector, tmp_path):
    out = rect_detector.save_data(tmp_path / "detector_data.ddr", on_overwrite="pass")
    assert isinstance(out, Path)
    assert out.is_file()


def test_save_data_on_overwrite_warn_logs_warning(rect_detector, tmp_path, caplog):
    out = rect_detector.save_data(tmp_path / "overwrite_warn.ddr", on_overwrite="pass")
    assert out.is_file()

    with caplog.at_level("WARNING"):
        rect_detector.save_data(out, on_overwrite="warn")

    assert "will be overwritten" in caplog.text


def test_save_data_on_overwrite_raise_raises(rect_detector, tmp_path):
    out = rect_detector.save_data(tmp_path / "overwrite_raise.ddr", on_overwrite="pass")
    assert out.is_file()

    with pytest.raises(FileExistsError, match="File already exists"):
        rect_detector.save_data(out, on_overwrite="raise")


def test_save_data_invalid_extension_raises(rect_detector, tmp_path):
    with pytest.raises(ValueError, match="Invalid file extension"):
        rect_detector.save_data(tmp_path / "invalid.txt")


def test_load_data_invalid_extension_raises(rect_detector, tmp_path):
    with pytest.raises(ValueError, match="Invalid file extension"):
        rect_detector.load_data(tmp_path / "invalid.txt")


def test_load_data_missing_file_raises(rect_detector, tmp_path):
    with pytest.raises(FileNotFoundError, match="Detector data file not found"):
        rect_detector.load_data(tmp_path / "missing.ddr")


def test_temp_load_data_restores_detector_state(rect_detector, tmp_path):
    before = rect_detector.extract_flux_data("flux")
    ddr_path = rect_detector.save_data(tmp_path / "temp_load_restore.ddr", on_overwrite="pass")

    with rect_detector.temp_load_data(ddr_path):
        inside = rect_detector.extract_flux_data("flux")
        assert_allclose(_as_ndarray(inside), _as_ndarray(before))

    after = rect_detector.extract_flux_data("flux")
    assert_allclose(_as_ndarray(after), _as_ndarray(before))


@pytest.mark.parametrize("data_type", _FLUX_DATA_TYPES)
def test_plot_flux_data_returns_figure_and_axes(rect_detector, data_type):
    fig, ax = rect_detector.plot_flux_data(data_type=data_type, show=False)
    assert isinstance(ax, Axes)
    plt.close(fig)


@pytest.mark.parametrize("data_type", ("real", "imaginary", "amplitude", "power", "phase"))
def test_plot_coherent_data_returns_figure_and_axes(rect_detector, data_type):
    fig, ax = rect_detector.plot_coherent_data(data_type=data_type, show=False)
    assert isinstance(ax, Axes)
    plt.close(fig)


def test_plot_coherent_data_honors_custom_title(rect_detector):
    fig, ax = rect_detector.plot_coherent_data(data_type="real", title="Custom Detector Title", show=False)
    assert ax.get_title() == "Custom Detector Title"
    plt.close(fig)


def test_plot_coherent_data_title_false_leaves_axes_title_empty(rect_detector):
    fig, ax = rect_detector.plot_coherent_data(data_type="real", title=False, show=False)
    assert ax.get_title() == ""
    plt.close(fig)


@pytest.mark.parametrize("value", (0, -1, 1.5))
def test_detector_data_invalid_num_x_pixels_raises(value):
    with pytest.raises(ValueError, match="num_x_pixels must be a positive integer"):
        BaseDetectorRectangleObjectData(num_x_pixels=value)


@pytest.mark.parametrize("value", (0, -1, 1.5))
def test_detector_data_invalid_num_y_pixels_raises(value):
    with pytest.raises(ValueError, match="num_y_pixels must be a positive integer"):
        BaseDetectorRectangleObjectData(num_y_pixels=value)


def test_detector_data_defaults():
    data = BaseDetectorRectangleObjectData()

    assert data.num_x_pixels == 1
    assert data.num_y_pixels == 1
    assert data.min_x_angle.m == -90
    assert data.max_x_angle.m == 90
    assert data.min_y_angle.m == -90
    assert data.max_y_angle.m == 90
    assert data.polarization == zmx.DetectorPolarizationMode.IGNORE
    assert data.mirroring == zmx.DetectorMirroringMode.OFF


def test_rect_detector_shape_aliases(rect_detector):
    assert rect_detector.shape == (rect_detector.nx, rect_detector.ny)
    assert rect_detector.shape == rect_detector.resolution


def test_rect_detector_dx_dy_match_definition(rect_detector):
    assert rect_detector.dx == (2 * rect_detector.x_half_width.value) / rect_detector.nx
    assert rect_detector.dy == (2 * rect_detector.y_half_width.value) / rect_detector.ny


@pytest.mark.parametrize(
    "data_type",
    ("power", "power / area", "power lumens", "power / area lumens", "CIE 1931 tristimulus xyz"),
)
def test_extract_color_data_quantity_types(color_detector, data_type):
    data = color_detector.extract_color_data(data_type)
    assert hasattr(data, "m")
    values = _as_ndarray(data)
    assert values.size > 0
    assert np.isfinite(values).all()


@pytest.mark.parametrize("data_type", ("CIE 1931 xy", "CIE 1976 u'v'"))
def test_extract_color_data_chromaticity_types(color_detector, data_type):
    data = color_detector.extract_color_data(data_type)
    assert isinstance(data, np.ndarray)
    assert data.shape[0] == 2
    assert data.shape[1:] == color_detector.shape[::-1]


def test_extract_color_data_angle_space_units_change(color_detector):
    position_space = color_detector.extract_color_data("power / area", angle_space=False)
    angle_space = color_detector.extract_color_data("power / area", angle_space=True)

    assert str(position_space.u) != str(angle_space.u)


def test_extract_color_data_invalid_type_raises(color_detector):
    with pytest.raises(ValueError, match="Invalid data_type"):
        color_detector.extract_color_data("not-a-real-color-data-type")


@pytest.mark.parametrize("data_type", _POLAR_DATA_QUANTITY_TYPES)
def test_extract_polar_data_quantity_types(polar_detector, data_type):
    data = polar_detector.extract_polar_data(data_type)
    assert hasattr(data, "m")
    values = _as_ndarray(data)
    assert values.size > 0
    assert np.isfinite(values).all()


@pytest.mark.parametrize("data_type", ("CIE 1931 xy", "CIE 1976 u'v'"))
def test_extract_polar_data_chromaticity_types(polar_detector, data_type):
    data = polar_detector.extract_polar_data(data_type)
    assert isinstance(data, np.ndarray)
    assert data.shape[0] == 2
    assert data.shape[1:] == polar_detector.shape[::-1]


def test_extract_polar_data_invalid_type_raises(polar_detector):
    with pytest.raises(ValueError, match="Invalid data_type"):
        polar_detector.extract_polar_data("not-a-real-polar-data-type")


def test_extract_polar_data_from_file_matches_current(polar_detector, tmp_path):
    baseline = polar_detector.extract_polar_data("power")
    ddp_path = polar_detector.save_data(tmp_path / "polar_extract_from_file.ddp", on_overwrite="pass")

    loaded = polar_detector.extract_polar_data("power", from_file=ddp_path)
    assert_allclose(_as_ndarray(loaded), _as_ndarray(baseline))


def test_plot_color_data_power_returns_single_axes(color_detector):
    fig, axes = color_detector.plot_color_data(data_type="power", show=False)
    assert len(axes) == 1
    assert isinstance(axes[0], Axes)
    plt.close(fig)


def test_plot_color_data_xy_returns_two_axes(color_detector):
    fig, axes = color_detector.plot_color_data(data_type="CIE 1931 xy", show=False)
    assert len(axes) == 2
    assert all(isinstance(ax, Axes) for ax in axes)
    plt.close(fig)


def test_plot_color_data_xyz_returns_three_axes(color_detector):
    fig, axes = color_detector.plot_color_data(data_type="CIE 1931 tristimulus xyz", show=False)
    assert len(axes) == 3
    assert all(isinstance(ax, Axes) for ax in axes)
    plt.close(fig)
