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

"""Test Coating RTA analyses."""

import logging

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.results.outputs.analyses.coatings import (
    BaseRTAAngleOutput,
    BaseRTAWavelengthOutput,
)

from ...utils import assert_max_log_level, assert_no_nan_or_inf, evaluate_lazy_settings


def _assert_rta_output_shape(out):
    if isinstance(out, BaseRTAAngleOutput):
        assert out.units_x == zmx.Unit("degrees")
    if isinstance(out, BaseRTAWavelengthOutput):
        assert out.units_x == zmx.Unit("um")
    assert out.units_y.dimensionless
    assert out.keys() == ("s", "p", "avg")
    assert out.x.shape == out.y.shape

    assert_no_nan_or_inf(out.y.m["avg"])


##### Reflection vs Angle #####


def test_verify_coating_reflection_vs_angle_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_coating_reflection_vs_angle() as an:
        assert an.is_open

        assert an.surf is opsys[1]
        assert an.wave is opsys.wavelengths[1]
        assert an.min_angle == zmx.Quantity(0, "degrees")
        assert an.max_angle == zmx.Quantity(90, "degrees")
        assert an.angle_range == (zmx.Quantity(0, "degrees"), zmx.Quantity(90, "degrees"))

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"wave": 1},
        {"surf": 3, "min_angle": 10, "max_angle": 80},
        {"surf": 4, "wave": 2, "min_angle": 5, "max_angle": 70},
    ),
)
def test_exec_coating_reflection_vs_angle(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_coating_reflection_vs_angle(**settings)

    _assert_rta_output_shape(out)

    expected_surf = opsys[settings["surf"]] if "surf" in settings else opsys[1]
    assert out.metadata.surf_info.number == expected_surf.number

    expected_wave = opsys.get_wavelength(settings["wave"]) if "wave" in settings else opsys.primary_wavelength
    assert out.metadata.wave == expected_wave.getdata()

    assert np.isclose(out.x.m.min(), settings.get("min_angle", 0))
    assert np.isclose(out.x.m.max(), settings.get("max_angle", 90))

    assert_max_log_level(caplog.records, logging.INFO)


def test_coating_reflection_vs_angle_invalid_range_raises(seq_sys_for_analyses):
    opsys = seq_sys_for_analyses

    with pytest.raises(ValueError, match="min_angle should be less than or equal to max_angle"):
        opsys.analyses.run_coating_reflection_vs_angle(min_angle=80, max_angle=10)


##### Transmission vs Angle #####


def test_verify_coating_transmission_vs_angle_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_coating_transmission_vs_angle() as an:
        assert an.is_open

        assert an.surf is opsys[1]
        assert an.wave is opsys.wavelengths[1]
        assert an.min_angle == zmx.Quantity(0, "degrees")
        assert an.max_angle == zmx.Quantity(90, "degrees")
        assert an.angle_range == (zmx.Quantity(0, "degrees"), zmx.Quantity(90, "degrees"))

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"wave": 1},
        {"surf": 3, "min_angle": 10, "max_angle": 80},
        {"surf": 4, "wave": 2, "min_angle": 5, "max_angle": 70},
    ),
)
def test_exec_coating_transmission_vs_angle(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_coating_transmission_vs_angle(**settings)

    _assert_rta_output_shape(out)

    expected_surf = opsys[settings["surf"]] if "surf" in settings else opsys[1]
    assert out.metadata.surf_info.number == expected_surf.number

    expected_wave = opsys.get_wavelength(settings["wave"]) if "wave" in settings else opsys.primary_wavelength
    assert out.metadata.wave == expected_wave.getdata()

    assert np.isclose(out.x.m.min(), settings.get("min_angle", 0))
    assert np.isclose(out.x.m.max(), settings.get("max_angle", 90))

    assert_max_log_level(caplog.records, logging.INFO)


##### Absorption vs Angle #####


def test_verify_coating_absorption_vs_angle_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_coating_absorption_vs_angle() as an:
        assert an.is_open

        assert an.wave is opsys.wavelengths[1]
        assert an.min_angle == zmx.Quantity(0, "degrees")
        assert an.max_angle == zmx.Quantity(90, "degrees")
        assert an.angle_range == (zmx.Quantity(0, "degrees"), zmx.Quantity(90, "degrees"))

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"wave": 1},
        {"surf": 3, "min_angle": 10, "max_angle": 80},
        {"surf": 4, "wave": 2, "min_angle": 5, "max_angle": 70},
    ),
)
def test_exec_coating_absorption_vs_angle(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_coating_absorption_vs_angle(**settings)

    _assert_rta_output_shape(out)

    expected_surf = opsys[settings["surf"]] if "surf" in settings else opsys[1]
    assert out.metadata.surf_info.number == expected_surf.number

    expected_wave = opsys.get_wavelength(settings["wave"]) if "wave" in settings else opsys.primary_wavelength
    assert out.metadata.wave == expected_wave.getdata()

    assert np.isclose(out.x.m.min(), settings.get("min_angle", 0))
    assert np.isclose(out.x.m.max(), settings.get("max_angle", 90))

    assert_max_log_level(caplog.records, logging.INFO)


##### Reflection vs Wavelength #####


def test_verify_coating_reflection_vs_wavelength_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_coating_reflection_vs_wavelength() as an:
        assert an.is_open

        min_w = opsys.wavelengths.minimum.getdata().wavelength
        max_w = opsys.wavelengths.maximum.getdata().wavelength
        assert an.surf is opsys[1]
        assert an.min_wave == min_w
        assert an.max_wave == max_w
        assert an.angle == zmx.Quantity(0, "degrees")
        assert an.wave_range == (min_w, max_w)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"surf": 3, "min_wave": 0.45, "max_wave": 0.65},
        {"surf": 4, "angle": 20},
        {"min_wave": 0.42, "max_wave": 0.68, "angle": 15},
    ),
)
def test_exec_coating_reflection_vs_wavelength(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_coating_reflection_vs_wavelength(**settings)

    _assert_rta_output_shape(out)

    expected_surf = opsys[settings["surf"]] if "surf" in settings else opsys[1]
    assert out.metadata.surf_info.number == expected_surf.number
    assert out.metadata.angle == zmx.Quantity(settings.get("angle", 0), "degrees")

    min_w = opsys.wavelengths.minimum.getdata().wavelength.m
    max_w = opsys.wavelengths.maximum.getdata().wavelength.m

    expected_min = settings.get("min_wave", min_w) if settings.get("min_wave", min_w) > min_w else min_w
    expected_max = settings.get("max_wave", max_w) if settings.get("max_wave", max_w) < max_w else max_w

    assert np.isclose(out.x.m.min(), expected_min)
    assert np.isclose(out.x.m.max(), expected_max)

    assert_max_log_level(caplog.records, logging.INFO)


def test_coating_reflection_vs_wavelength_invalid_range_raises(seq_sys_for_analyses):
    opsys = seq_sys_for_analyses

    with pytest.raises(ValueError, match="min_wave should be less than or equal to max_wave"):
        opsys.analyses.run_coating_reflection_vs_wavelength(min_wave=0.7, max_wave=0.4)


##### Transmission vs Wavelength #####


def test_verify_coating_transmission_vs_wavelength_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_coating_transmission_vs_wavelength() as an:
        assert an.is_open

        min_w = opsys.wavelengths.minimum.getdata().wavelength
        max_w = opsys.wavelengths.maximum.getdata().wavelength

        assert an.surf is opsys[1]
        assert an.min_wave == min_w
        assert an.max_wave == max_w
        assert an.angle == zmx.Quantity(0, "degrees")
        assert an.wave_range == (min_w, max_w)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"surf": 3, "min_wave": 0.45, "max_wave": 0.65},
        {"surf": 4, "angle": 20},
        {"min_wave": 0.42, "max_wave": 0.68, "angle": 15},
    ),
)
def test_exec_coating_transmission_vs_wavelength(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_coating_transmission_vs_wavelength(**settings)

    _assert_rta_output_shape(out)

    expected_surf = opsys[settings["surf"]] if "surf" in settings else opsys[1]
    assert out.metadata.surf_info.number == expected_surf.number
    assert out.metadata.angle == zmx.Quantity(settings.get("angle", 0), "degrees")

    min_w = opsys.wavelengths.minimum.getdata().wavelength.m
    max_w = opsys.wavelengths.maximum.getdata().wavelength.m

    expected_min = settings.get("min_wave", min_w) if settings.get("min_wave", min_w) > min_w else min_w
    expected_max = settings.get("max_wave", max_w) if settings.get("max_wave", max_w) < max_w else max_w

    assert np.isclose(out.x.m.min(), expected_min)
    assert np.isclose(out.x.m.max(), expected_max)

    assert_max_log_level(caplog.records, logging.INFO)


##### Absorption vs Wavelength #####


def test_verify_coating_absorption_vs_wavelength_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_coating_absorption_vs_wavelength() as an:
        assert an.is_open

        min_w = opsys.wavelengths.minimum.getdata().wavelength
        max_w = opsys.wavelengths.maximum.getdata().wavelength

        assert an.surf is opsys[1]
        assert an.min_wave == min_w
        assert an.max_wave == max_w
        assert an.angle == zmx.Quantity(0, "degrees")
        assert an.wave_range == (min_w, max_w)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"surf": 3, "min_wave": 0.45, "max_wave": 0.65},
        {"surf": 4, "angle": 20},
        {"min_wave": 0.42, "max_wave": 0.68, "angle": 15},
    ),
)
def test_exec_coating_absorption_vs_wavelength(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_coating_absorption_vs_wavelength(**settings)

    _assert_rta_output_shape(out)

    expected_surf = opsys[settings["surf"]] if "surf" in settings else opsys[1]
    assert out.metadata.surf_info.number == expected_surf.number
    assert out.metadata.angle == zmx.Quantity(settings.get("angle", 0), "degrees")

    min_w = opsys.wavelengths.minimum.getdata().wavelength.m
    max_w = opsys.wavelengths.maximum.getdata().wavelength.m

    expected_min = settings.get("min_wave", min_w) if settings.get("min_wave", min_w) > min_w else min_w
    expected_max = settings.get("max_wave", max_w) if settings.get("max_wave", max_w) < max_w else max_w

    assert np.isclose(out.x.m.min(), expected_min)
    assert np.isclose(out.x.m.max(), expected_max)

    assert_max_log_level(caplog.records, logging.INFO)
