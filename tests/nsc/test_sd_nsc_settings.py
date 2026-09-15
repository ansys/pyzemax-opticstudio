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

"""Test NSC system explorer settings."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ..utils import assert_count_log_level, assert_max_log_level


@pytest.fixture(scope="module")
def default_nsc_sys(zos_conn):
    zos_conn.reset_system(mode="nsc")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_nsc_sys):
    yield default_nsc_sys
    zos_conn.reset_system(default_nsc_sys, mode="nsc")


def test_nsc_setting_defaults(default_nsc_sys):
    """Test that NSC settings have expected default values."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings

    assert settings.max_intersections_per_ray == 100
    assert settings.max_segments_per_ray == 500
    assert settings.max_nested_touching_objects == 10
    assert settings.max_source_file_rays_in_memory == 1000000
    assert settings.min_relative_ray_intensity == 1e-3
    assert settings.min_absolute_ray_intensity.m == 0
    assert settings.min_absolute_ray_intensity.u == opsys.system_data.units.source_units
    assert settings.glue_distance.m == 1e-6
    assert settings.glue_distance.u == opsys.lens_units
    assert settings.missed_ray_draw_distance.m == 0
    assert settings.missed_ray_draw_distance.u == opsys.lens_units
    assert settings.use_simple_ray_splitting is False
    assert settings.retrace_source_file_rays_on_open is False


def test_bad_max_intersections_per_ray(default_nsc_sys):
    """Test that setting max intersections per ray to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.max_intersections_per_ray

    with pytest.raises(ValueError):
        settings.max_intersections_per_ray = 0
    with pytest.raises(ValueError):
        settings.max_intersections_per_ray = -1
    with pytest.raises(ValueError):
        settings.max_intersections_per_ray = 5000

    assert settings.max_intersections_per_ray == curr


def test_bad_max_segments_per_ray(default_nsc_sys):
    """Test that setting max segments per ray to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.max_segments_per_ray

    with pytest.raises(ValueError):
        settings.max_segments_per_ray = 0
    with pytest.raises(ValueError):
        settings.max_segments_per_ray = -1
    with pytest.raises(ValueError):
        settings.max_segments_per_ray = int(2e8)

    assert settings.max_segments_per_ray == curr


def test_bad_max_nested_touching_objects(default_nsc_sys):
    """Test that setting max nested touching objects to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.max_nested_touching_objects

    with pytest.raises(ValueError):
        settings.max_nested_touching_objects = 0
    with pytest.raises(ValueError):
        settings.max_nested_touching_objects = -1

    assert settings.max_nested_touching_objects == curr


def test_bad_max_source_file_rays_in_memory(default_nsc_sys):
    """Test that setting max source file rays in memory to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.max_source_file_rays_in_memory

    with pytest.raises(ValueError):
        settings.max_source_file_rays_in_memory = -1
    with pytest.raises(ValueError):
        settings.max_source_file_rays_in_memory = 4999

    assert settings.max_source_file_rays_in_memory == curr


def test_bad_min_relative_ray_intensity(default_nsc_sys):
    """Test that setting min relative ray intensity to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.min_relative_ray_intensity

    with pytest.raises(ValueError):
        settings.min_relative_ray_intensity = -0.1
    with pytest.raises(ValueError):
        settings.min_relative_ray_intensity = 1.1

    assert settings.min_relative_ray_intensity == curr


def test_bad_min_absolute_ray_intensity(default_nsc_sys):
    """Test that setting min absolute ray intensity to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.min_absolute_ray_intensity

    with pytest.raises(ValueError):
        settings.min_absolute_ray_intensity = -1

    assert settings.min_absolute_ray_intensity == curr


def test_bad_glue_distance(default_nsc_sys):
    """Test that setting glue distance to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.glue_distance

    with pytest.raises(ValueError):
        settings.glue_distance = -1
    with pytest.raises(ValueError):
        settings.glue_distance = 1e-11
    with pytest.raises(ValueError):
        settings.glue_distance = 1e-2
    with pytest.raises(ValueError):
        settings.glue_distance = zmx.Quantity(1e-9, "nm")
    with pytest.raises(ValueError):
        settings.glue_distance = zmx.Quantity(2, "um")

    assert settings.glue_distance == curr


def test_bad_missed_ray_draw_distance(default_nsc_sys):
    """Test that setting missed ray draw distance to an invalid value raises an error."""
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.missed_ray_draw_distance

    with pytest.raises(ValueError):
        settings.missed_ray_draw_distance = -1

    assert settings.missed_ray_draw_distance == curr


@pytest.mark.parametrize("flag", [True, False])
def test_set_use_simple_ray_splitting(default_nsc_sys, flag, caplog):
    opsys = default_nsc_sys
    settings = opsys.system_data.nsc_settings
    curr = settings.use_simple_ray_splitting

    settings.use_simple_ray_splitting = flag
    assert settings.use_simple_ray_splitting == flag

    if flag:
        assert_count_log_level(caplog.records, logging.WARNING, 1)
    else:
        assert_max_log_level(caplog.records, logging.INFO)

    settings.use_simple_ray_splitting = curr
    assert settings.use_simple_ray_splitting == curr
