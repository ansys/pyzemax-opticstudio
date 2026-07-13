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

"""Test PSF analyses."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_at_center,
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
)


def test_verify_fft_psf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_fft_psf() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field is opsys.get_field(1)
        assert an.wave == "all"
        assert an.psf_type == "intensity"
        assert an.sampling == "64x64"
        assert an.rotation == 0
        assert an.image_delta.m == 0
        assert not an.use_pol
        assert not an.normalize

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "use_pol": True},
        {"wave": "opsys.primary_wavelength", "normalize": True, "sampling": "512x512"},
        {"field": 1, "psf_type": "phase", "surf": "opsys.stop_surface", "sampling": "256x256"},
        {"psf_type": "real", "image_delta": 0.1, "sampling": "1024x1024"},
        {"wave": "opsys.system_data.wavelengths.minimum", "field": 2, "use_pol": True},
    ),
)
def test_exec_fft_psf(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_fft_psf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.psf_type == settings.get("psf_type", "intensity")
    assert out.units_x == zmx.Unit("um")
    assert out.units_y == zmx.Unit("um")
    if settings.get("psf_type", "intensity") == "phase":
        assert out.units_z == zmx.Unit("degrees")
    else:
        assert out.units_z.dimensionless

    assert len(out.metadata.field) == 1
    field_data = tuple(out.metadata.field.values())[0]

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    if (
        settings.get("psf_type", "intensity") != "phase"
        and settings.get("image_delta", 0) == 0
        and out.is_polychromatic
        and field_data.x.m == 0
        and field_data.y.m == 0
    ):
        assert_max_at_center(z, off=1)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_hugyens_psf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_huygens_psf() as an:
        assert an.is_open

        assert an.field is opsys.get_field(1)
        assert an.wave == "all"
        assert an.psf_type == "intensity"
        assert an.pupil_sampling == "32x32"
        assert an.image_sampling == "32x32"
        assert an.rotation == 0
        assert an.image_delta.m == 0
        assert not an.use_pol
        assert not an.normalize
        assert not an.use_centroid

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "use_pol": True},
        {"wave": 1, "normalize": True, "image_sampling": "64x64", "pupil_sampling": "256x256"},
        {"field": 1, "psf_type": "phase"},
        {"psf_type": "real", "image_delta": 0.1, "use_centroid": True},
        {"wave": "opsys.system_data.wavelengths.minimum", "field": 2, "use_pol": True},
    ),
)
def test_exec_huygens_psf(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_huygens_psf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.psf_type == settings.get("psf_type", "intensity")
    assert out.units_x == zmx.Unit("um")
    assert out.units_y == zmx.Unit("um")
    if settings.get("psf_type", "intensity") == "phase":
        assert out.units_z == zmx.Unit("degrees")
    else:
        assert out.units_z.dimensionless

    assert len(out.metadata.field) == 1
    field_data = tuple(out.metadata.field.values())[0]

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    if (
        settings.get("psf_type", "intensity") != "phase"
        and settings.get("image_delta", 0) == 0
        and field_data.x.m == 0
        and field_data.y.m == 0
    ):
        assert_max_at_center(z)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("psf_analysis", ("fft", "huygens"))
def test_exec_psf_grid_interp_output(seq_sys_for_analyses, psf_analysis, caplog):
    opsys = seq_sys_for_analyses

    out = getattr(opsys.analyses, f"run_{psf_analysis}_psf")()
    X, Y = out.grid.m
    Z = out.z.m

    interp = out.make_grid_interp()
    Z_interp_test = interp((X, Y))

    # Check that the grid interpolator evaluates to same as data at reference points
    assert_array_almost_equal(Z_interp_test, Z)

    assert_max_log_level(caplog.records, logging.INFO)


def test_fft_psf_line_edge_spread_settings_and_temp_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_fft_psf_line_edge_spread() as an:
        orig_field = an.field
        orig_wave = an.wave
        orig_spread = an.spread
        orig_psf_type = an.psf_type
        orig_sampling = an.sampling
        orig_use_pol = an.use_pol
        orig_use_coherence = an.use_coherence

        an.settings(
            field=opsys.get_field(2),
            wave=opsys.primary_wavelength,
            spread="edge",
            psf_type="y-phase",
            sampling="256x256",
            use_pol=True,
            use_coherence=True,
        )

        assert an.field == opsys.get_field(2)
        assert an.wave == opsys.primary_wavelength
        assert an.spread == "edge"
        assert an.psf_type == "y-phase"
        assert an.sampling == "256x256"
        assert an.use_pol
        assert an.use_coherence

        with an.temp_settings(
            field=1,
            wave="all",
            spread="line",
            psf_type="x-real",
            sampling="512x512",
            use_pol=False,
            use_coherence=False,
        ):
            assert an.field == opsys.get_field(1)
            assert an.wave == "all"
            assert an.spread == "line"
            assert an.psf_type == "x-real"
            assert an.sampling == "512x512"
            assert not an.use_pol
            assert not an.use_coherence

        assert an.field == opsys.get_field(2)
        assert an.wave == opsys.primary_wavelength
        assert an.spread == "edge"
        assert an.psf_type == "y-phase"
        assert an.sampling == "256x256"
        assert an.use_pol
        assert an.use_coherence

        an.settings(
            field=orig_field,
            wave=orig_wave,
            spread=orig_spread,
            psf_type=orig_psf_type,
            sampling=orig_sampling,
            use_pol=orig_use_pol,
            use_coherence=orig_use_coherence,
        )

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {
            "field": 1,
            "wave": "all",
            "spread": "line",
            "psf_type": "x-intensity",
            "sampling": "128x128",
            "use_pol": False,
            "use_coherence": False,
        },
        {
            "field": 2,
            "wave": "opsys.primary_wavelength",
            "spread": "edge",
            "psf_type": "y-phase",
            "sampling": "256x256",
            "use_pol": True,
            "use_coherence": True,
        },
    ),
)
def test_exec_fft_psf_line_edge_spread(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    spread = settings.pop("spread", "line")
    if spread == "line":
        out = opsys.analyses.run_fft_psf_line_spread(**settings)
    else:
        out = opsys.analyses.run_fft_psf_edge_spread(**settings)

    assert out.analysis_type == zmx.AnalysisType.FftPsfLineEdgeSpread
    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.spread == spread
    assert out.metadata.psf_type == settings.get("psf_type", "x-intensity")
    assert out.metadata.used_pol == settings.get("use_pol", False)
    assert out.metadata.use_coherence == settings.get("use_coherence", False)
    assert len(out.metadata.field) == 1
    assert out.units_x == zmx.Unit("um")

    if settings.get("psf_type", "x-intensity").endswith("phase"):
        assert out.units_y == zmx.Unit("degrees")
    else:
        assert out.units_y.dimensionless

    assert out.x.shape == out.y.shape
    assert out.xlabel.startswith(settings.get("psf_type", "x-intensity")[0].upper())
    assert spread.capitalize() in out.ylabel
    assert_no_nan_or_inf(out.x.m)
    assert_no_nan_or_inf(out.y.m)

    assert_max_log_level(caplog.records, logging.INFO)
