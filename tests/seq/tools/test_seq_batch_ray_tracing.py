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

"""Test sequential batch ray tracing tools across all execution modes."""

import pytest

from ansys.zemax.opticstudio.enums.tracing import BatchRayTraceMode


@pytest.mark.parametrize(
    ("pupil", "polarization", "kwargs", "expect_mode", "expect_num_rays_per_wave", "expect_polarized"),
    (
        pytest.param(
            True,
            False,
            {
                "field": 1,
                "px": (-0.2, 0.2),
                "py": (-0.1, 0.1),
                "wave": 1,
            },
            BatchRayTraceMode.NormalizedPupilUnpolarized,
            2,
            False,
            id="pupil-unpolarized",
        ),
        pytest.param(
            True,
            True,
            {
                "field": 1,
                "px": (-0.35, 0.35),
                "py": (-0.25, 0.25),
                "jx": 1 + 0j,
                "jy": 0 + 1j,
                "ex": (1 + 0j, 0.5 + 0.5j),
                "ey": (0.0 + 1j, 1 + 0j),
                "ez": (0.0 + 0j, 0.2 + 0j),
                "wave": 1,
            },
            BatchRayTraceMode.NormalizedPupilPolarized,
            4,
            True,
            id="pupil-polarized",
        ),
        pytest.param(
            False,
            False,
            {
                "x": (0.0, 0.05),
                "y": (0.0, 0.0),
                "z": (0.0, 0.0),
                "l": 0.0,
                "m": 0.0,
                "n": 1.0,
                "wave": 1,
            },
            BatchRayTraceMode.DirectUnpolarized,
            2,
            False,
            id="direct-unpolarized",
        ),
        pytest.param(
            False,
            True,
            {
                "x": (0.0, 0.05),
                "y": (0.0, 0.0),
                "z": (0.0, 0.0),
                "l": 0.0,
                "m": 0.0,
                "n": 1.0,
                "jx": 1 + 0j,
                "jy": 0 + 1j,
                "wave": 1,
            },
            BatchRayTraceMode.DirectPolarized,
            2,
            True,
            id="direct-polarized",
        ),
    ),
)
def test_run_batch_ray_trace_all_modes(
    seq_sys_for_tools,
    pupil,
    polarization,
    kwargs,
    expect_mode,
    expect_num_rays_per_wave,
    expect_polarized,
):
    out = seq_sys_for_tools.tools.run_batch_ray_trace(
        pupil=pupil,
        polarization=polarization,
        **kwargs,
    )

    assert out.metadata.mode == expect_mode
    assert out.metadata.num_rays == expect_num_rays_per_wave
    assert len(out.metadata.waves) == 1

    data = out["*"]
    assert data.num_rays == expect_num_rays_per_wave
    assert data.has_polarization_data == expect_polarized

    assert data.error_code.size == expect_num_rays_per_wave
    assert data.x.size == expect_num_rays_per_wave
    assert data.y.size == expect_num_rays_per_wave
    assert data.z.size == expect_num_rays_per_wave
    assert data.intensity.size == expect_num_rays_per_wave

    if expect_polarized:
        assert data.ex.size == expect_num_rays_per_wave
        assert data.ey.size == expect_num_rays_per_wave
        assert data.ez.size == expect_num_rays_per_wave
    else:
        with pytest.raises(AttributeError, match="only available for polarized"):
            _ = data.ex


def test_run_batch_ray_trace_wave_all_has_data_per_wave(seq_sys_for_tools):
    out = seq_sys_for_tools.tools.run_batch_ray_trace(
        pupil=False,
        polarization=False,
        wave="all",
        x=(0.0, 0.04),
        y=(0.0, 0.0),
        z=(0.0, 0.0),
        l=0.0,
        m=0.0,
        n=1.0,
    )

    expected_waves = tuple(seq_sys_for_tools.system_data.wavelengths)
    rays_per_wave = 2

    assert len(out.data) == len(expected_waves)
    assert out.metadata.num_rays == len(expected_waves) * rays_per_wave

    for wave in expected_waves:
        wave_data = out[wave]
        assert wave_data.num_rays == rays_per_wave

        assert out.get(wave) is wave_data


@pytest.mark.parametrize(
    "kwargs, err_msg",
    (
        pytest.param(
            {"field": None, "hx": None, "hy": None, "px": 0.0, "py": 0.0},
            "Either 'field' or both 'hx' and 'hy' must be specified",
            id="pupil-missing-field-and-hxhy",
        ),
        pytest.param(
            {"field": 1, "hx": (0.0, 0.1), "hy": (0.0, 0.1), "px": 0.0, "py": 0.0},
            "cannot be specified together",
            id="pupil-field-and-hxhy-conflict",
        ),
        pytest.param(
            {"field": None, "hx": (0.0, 0.1), "hy": (0.0,), "px": 0.0, "py": 0.0},
            "hx and hy must have the same shape",
            id="pupil-hx-hy-shape-mismatch",
        ),
        pytest.param(
            {"field": 1, "px": (0.0, 0.1), "py": (0.0,)},
            "px and py must have the same shape",
            id="pupil-px-py-shape-mismatch",
        ),
    ),
)
def test_run_batch_ray_trace_pupil_validation_errors(seq_sys_for_tools, kwargs, err_msg):
    with seq_sys_for_tools.tools.open_batch_ray_trace(pupil=True, polarization=False) as tool:
        if kwargs.get("field") is None:
            tool.field = None

        with pytest.raises(ValueError, match=err_msg):
            tool.run(**kwargs)


def test_run_batch_ray_trace_pupil_polarized_e_field_shape_mismatch(seq_sys_for_tools):
    with pytest.raises(ValueError, match="ex, ey, ez must have the same shapes"):
        seq_sys_for_tools.tools.run_batch_ray_trace(
            pupil=True,
            polarization=True,
            field=1,
            px=0.0,
            py=0.0,
            ex=(1 + 0j, 0 + 1j),
            ey=(1 + 0j,),
            ez=(0 + 0j,),
        )


@pytest.mark.parametrize(
    "kwargs, err_msg",
    (
        pytest.param(
            {"x": (0.0, 0.1), "y": (0.0,), "z": (0.0,), "l": 0.0, "m": 0.0, "n": 1.0},
            "x, y, z must have the same shapes",
            id="direct-position-shape-mismatch",
        ),
        pytest.param(
            {"x": 0.0, "y": 0.0, "z": 0.0, "l": (0.0, 0.1), "m": (0.0,), "n": (1.0,)},
            "l, m, n must have the same shapes",
            id="direct-direction-shape-mismatch",
        ),
    ),
)
def test_run_batch_ray_trace_direct_validation_errors(seq_sys_for_tools, kwargs, err_msg):
    with pytest.raises(ValueError, match=err_msg):
        seq_sys_for_tools.tools.run_batch_ray_trace(pupil=False, polarization=False, **kwargs)


def test_run_full_sequential_ray_path_builds_stitched_rays(seq_sys_for_tools):
    surface_path = tuple(range(seq_sys_for_tools.object_surface.number, 3 + 1))

    out = seq_sys_for_tools.tools.run_full_sequential_ray_path(
        pupil=False,
        polarization=False,
        wave=1,
        end_surf=3,
        x=(0.0, 0.04),
        y=(0.0, 0.0),
        z=(0.0, 0.0),
        l=0.0,
        m=0.0,
        n=1.0,
    )

    assert out.metadata.mode == BatchRayTraceMode.DirectUnpolarized
    assert out.metadata.surfaces == surface_path
    assert out.num_rays == 2
    assert out.wavelengths.m.size == out.num_rays
    assert out.num_segs_per_ray.size == out.num_rays
    assert out.metadata.num_segments == int(sum(out.num_segs_per_ray))

    first_ray = out[0]
    assert first_ray.num_segments == out.num_segs_per_ray[0]


def test_run_full_sequential_ray_path_direct_start_surface_mismatch(seq_sys_for_tools):
    with pytest.raises(ValueError, match="must be before"):
        seq_sys_for_tools.tools.run_full_sequential_ray_path(
            pupil=False,
            polarization=False,
            end_surf=1,
            start_surf=2,
            wave=1,
            x=0.0,
            y=0.0,
            z=0.0,
            l=0.0,
            m=0.0,
            n=1.0,
        )
