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
