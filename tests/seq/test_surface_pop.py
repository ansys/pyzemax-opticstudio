# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Test surface-specific physical optics propagation settings."""

import math
from types import SimpleNamespace
from unittest.mock import Mock, PropertyMock

import numpy as np
from pint.errors import DimensionalityError
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.surfaces.pop import PhysicalOpticsSurfaceSettings
from ansys.zemax.opticstudio.utilities.net import get_zosapi_symbol


@pytest.fixture
def surface(zos_conn):
    zos_conn.reset_system(mode="seq")
    return zos_conn.primary_system[1]


def test_surface_settings_access(surface):
    settings = surface.physical_optics_settings
    assert isinstance(settings, PhysicalOpticsSurfaceSettings)
    assert zmx.surfaces.PhysicalOpticsSurfaceSettings is PhysicalOpticsSurfaceSettings
    assert zmx.typing.PhysicalOpticsSurfaceSettings is PhysicalOpticsSurfaceSettings
    assert surface.physical_optics_settings is settings
    assert settings.owner is surface
    assert settings.pilot_radius_mode == "best_fit"
    assert settings.sampling_x == settings.sampling_y == 32
    assert settings.width_x == settings.width_y == zmx.Quantity(1, "mm")
    assert settings.pilot_radius_x == settings.pilot_radius_y == zmx.Quantity(0, "mm")
    assert "Physical Optics Surface Settings" in str(settings)

    for surf in surface.opsys:
        assert surf.physical_optics_settings.owner is surf
        assert surf.physical_optics_settings is not settings or surf is surface
        assert surf.physical_optics_settings.ThePhysicalOpticsData is not None


@pytest.mark.parametrize(
    "name,api_name,inverted",
    (
        ("use_rays", "UseRaysToPropagateToNextSurface", False),
        ("rescale_beam", "DoNotRescaleBeamSizeUsingRayData", True),
        ("use_angular_spectrum", "UseAngularSpectrumPropagator", False),
        ("draw_beam", "DrawThisLensOnShadedModel", False),
        ("recompute_pilot_beam", "ReComputePilotBeamParameters", False),
        ("use_x_axis_reference", "UseXaxisReference", False),
        ("resample", "ResampleAfterRefraction", False),
        ("auto_resample", "AutoResample", False),
    ),
)
def test_boolean_settings(surface, name, api_name, inverted):
    settings = surface.physical_optics_settings
    if name == "auto_resample":
        settings.resample = True
    api = surface.TheLDERow.PhysicalOpticsData
    assert getattr(settings, name) is inverted
    for value in (True, False):
        setattr(settings, name, value)
        assert getattr(settings, name) is value
        assert bool(getattr(api, api_name)) is (not value if inverted else value)

        setattr(api, api_name, not value)
        assert getattr(settings, name) is (value if inverted else not value)


@pytest.mark.parametrize("axis", ("x", "y"))
def test_sampling_settings(surface, axis):
    settings = surface.physical_optics_settings
    settings.resample = True
    api = surface.TheLDERow.PhysicalOpticsData
    for value in (32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, np.int64(256)):
        setattr(settings, f"sampling_{axis}", value)
        assert getattr(settings, f"sampling_{axis}") == value
        assert str(getattr(api, f"{axis.upper()}Sampling")) == f"S{value}"

    setattr(api, f"{axis.upper()}Sampling", get_zosapi_symbol("Editors.LDE.XYSampling.S64"))
    assert getattr(settings, f"sampling_{axis}") == 64


@pytest.mark.parametrize("axis", ("x", "y"))
@pytest.mark.parametrize(
    "value,error",
    (
        (0, ValueError),
        (16, ValueError),
        (100, ValueError),
        (32768, ValueError),
        (True, TypeError),
        (64.0, TypeError),
        ("64", TypeError),
        (None, TypeError),
    ),
)
def test_invalid_sampling(surface, axis, value, error):
    settings = surface.physical_optics_settings
    with pytest.raises(error, match="Surface POP sampling"):
        setattr(settings, f"sampling_{axis}", value)
    assert getattr(settings, f"sampling_{axis}") == 32


@pytest.mark.parametrize(
    "name,api_name",
    (("width_x", "XWidth"), ("width_y", "YWidth"), ("pilot_radius_x", "XRadius"), ("pilot_radius_y", "YRadius")),
)
@pytest.mark.parametrize("value", (2.5, "2500 um", zmx.Quantity(0.25, "cm")))
def test_length_settings(surface, name, api_name, value):
    settings = surface.physical_optics_settings
    settings.resample = True
    settings.pilot_radius_mode = "user"
    setattr(settings, name, value)
    actual = getattr(settings, name)
    assert actual.units == surface.opsys.lens_units
    assert actual.magnitude == pytest.approx(2.5)
    assert float(getattr(surface.TheLDERow.PhysicalOpticsData, api_name)) == pytest.approx(2.5)

    setattr(surface.TheLDERow.PhysicalOpticsData, api_name, 4.0)
    assert getattr(settings, name) == zmx.Quantity(4, "mm")


@pytest.mark.parametrize("name", ("width_x", "width_y", "pilot_radius_x", "pilot_radius_y"))
def test_length_units_follow_owning_system(surface, name):
    surface.opsys.lens_units = "cm"
    settings = surface.physical_optics_settings
    settings.resample = True
    settings.pilot_radius_mode = "user"
    setattr(settings, name, "25 mm")
    assert getattr(settings, name).units == zmx.Unit("cm")
    assert getattr(settings, name).magnitude == pytest.approx(2.5)


@pytest.mark.parametrize("name", ("width_x", "width_y", "pilot_radius_x", "pilot_radius_y"))
@pytest.mark.parametrize("value", (math.inf, -math.inf, math.nan))
def test_nonfinite_lengths_rejected(surface, name, value):
    settings = surface.physical_optics_settings
    original = getattr(settings, name)
    with pytest.raises(ValueError, match="must be finite"):
        setattr(settings, name, value)
    assert getattr(settings, name) == original


@pytest.mark.parametrize("name", ("width_x", "width_y"))
@pytest.mark.parametrize("value", (0, -1))
def test_nonpositive_widths_rejected(surface, name, value):
    with pytest.raises(ValueError, match="widths must be positive"):
        setattr(surface.physical_optics_settings, name, value)


@pytest.mark.parametrize("name", ("width_x", "width_y", "pilot_radius_x", "pilot_radius_y"))
def test_incompatible_length_units_rejected(surface, name):
    with pytest.raises(DimensionalityError):
        setattr(surface.physical_optics_settings, name, "1 deg")


@pytest.mark.parametrize(
    "mode,api_name",
    (
        ("best_fit", "BestFit"),
        ("shorter", "Shorter"),
        ("longer", "Longer"),
        ("x", "X"),
        ("y", "Y"),
        ("plane", "Plane"),
        ("user", "User"),
    ),
)
def test_pilot_radius_modes(surface, mode, api_name):
    settings = surface.physical_optics_settings
    settings.pilot_radius_mode = mode
    assert settings.pilot_radius_mode == mode
    assert str(surface.TheLDERow.PhysicalOpticsData.OutputPilotRadius) == api_name

    surface.TheLDERow.PhysicalOpticsData.OutputPilotRadius = get_zosapi_symbol("Editors.LDE.PilotRadiusMode.Plane")
    assert settings.pilot_radius_mode == "plane"


@pytest.mark.parametrize("mode", ("invalid", "BestFit", "", None, 0))
def test_invalid_pilot_radius_modes(surface, mode):
    with pytest.raises(ValueError, match="pilot radius mode must be one of"):
        surface.physical_optics_settings.pilot_radius_mode = mode
    assert surface.physical_optics_settings.pilot_radius_mode == "best_fit"


@pytest.mark.parametrize("axis", ("x", "y"))
@pytest.mark.parametrize("value", (-25, 0, 25))
def test_signed_and_infinite_pilot_radii(surface, axis, value):
    settings = surface.physical_optics_settings
    settings.pilot_radius_mode = "user"
    setattr(settings, f"pilot_radius_{axis}", value)
    assert getattr(settings, f"pilot_radius_{axis}") == zmx.Quantity(value, "mm")
    assert float(getattr(surface.TheLDERow.PhysicalOpticsData, f"{axis.upper()}Radius")) == value


def test_retained_settings_follow_surface_insertion_and_removal(surface):
    opsys = surface.opsys
    settings = surface.physical_optics_settings
    settings.resample = True
    settings.sampling_x = 512
    new_surface = opsys.insert(1, data=zmx.surfaces.StandardData())
    assert surface.number == 2
    assert settings is surface.physical_optics_settings
    assert settings.sampling_x == 512
    settings.width_y = "2500 um"
    assert float(opsys[2].TheLDERow.PhysicalOpticsData.YWidth) == pytest.approx(2.5)
    assert new_surface.physical_optics_settings.width_y == zmx.Quantity(1, "mm")

    opsys.remove(new_surface)
    assert surface.number == 1
    assert settings.sampling_x == 512
    assert settings.width_y == zmx.Quantity(2.5, "mm")


def test_retained_settings_follow_surface_type_change(surface):
    settings = surface.physical_optics_settings
    settings.recompute_pilot_beam = True
    surface.change_type(zmx.SurfaceType.EvenAspheric)
    assert settings is surface.physical_optics_settings
    assert settings.recompute_pilot_beam
    settings.pilot_radius_mode = "plane"
    assert str(surface.TheLDERow.PhysicalOpticsData.OutputPilotRadius) == "Plane"


def test_removed_surface_settings_raise(surface):
    settings = surface.physical_optics_settings
    surface.opsys.remove(surface)
    with pytest.raises(RuntimeError, match="has been removed"):
        _ = settings.use_rays
    with pytest.raises(RuntimeError, match="has been removed"):
        settings.use_rays = True


def test_destroyed_owner_settings_raise():
    owner = Mock()
    settings = PhysicalOpticsSurfaceSettings(owner)
    del owner
    with pytest.raises(RuntimeError, match="surface.*has been deleted"):
        _ = settings.owner


def test_disconnected_settings_raise(surface, monkeypatch):
    settings = surface.physical_optics_settings
    monkeypatch.setattr(zmx, "_SESSION", SimpleNamespace(active=False, attempting_connection=False))
    with pytest.raises(RuntimeError, match="Not connected to ZOS-API"):
        _ = settings.ThePhysicalOpticsData


@pytest.mark.parametrize("name,value", (("sampling_x", 64), ("sampling_y", 64), ("width_x", 2), ("width_y", 2)))
@pytest.mark.parametrize("auto_resample", (False, True))
def test_manual_resampling_requires_active_controls(surface, name, value, auto_resample):
    settings = surface.physical_optics_settings
    if auto_resample:
        settings.resample = True
        settings.auto_resample = True
    with pytest.raises(RuntimeError, match="Enable resample and disable auto_resample"):
        setattr(settings, name, value)


def test_auto_resampling_requires_resampling(surface):
    with pytest.raises(RuntimeError, match="Enable resample before"):
        surface.physical_optics_settings.auto_resample = True
    assert not surface.physical_optics_settings.auto_resample


@pytest.mark.parametrize("name", ("pilot_radius_x", "pilot_radius_y"))
def test_pilot_radii_require_user_mode(surface, name):
    with pytest.raises(RuntimeError, match="Set pilot_radius_mode to 'user'"):
        setattr(surface.physical_optics_settings, name, 25)
    assert getattr(surface.physical_optics_settings, name) == zmx.Quantity(0, "mm")


def test_auto_resampling_preserves_sampling_counts(surface):
    settings = surface.physical_optics_settings
    settings.resample = True
    settings.sampling_x = 128
    settings.sampling_y = 256
    settings.auto_resample = True
    assert settings.auto_resample
    assert settings.sampling_x == 128
    assert settings.sampling_y == 256


def test_native_write_refusal_raises():
    owner = Mock()
    data = owner.TheLDERow.PhysicalOpticsData
    type(data).UseAngularSpectrumPropagator = PropertyMock(return_value=False)
    settings = PhysicalOpticsSurfaceSettings(owner)
    with pytest.raises(RuntimeError, match="OpticStudio did not set.*UseAngularSpectrumPropagator"):
        settings.use_angular_spectrum = True


def test_surface_settings_are_used_by_pop(zos_conn):
    opsys = zos_conn.load_seq_sample(r"Physical Optics\Basic Propagation.zmx")
    settings = opsys.image_surface.physical_optics_settings
    settings.resample = True
    settings.auto_resample = False
    settings.sampling_x = 64
    settings.sampling_y = 128
    settings.width_x = "2 mm"
    settings.width_y = "3 mm"
    settings.pilot_radius_mode = "user"
    settings.pilot_radius_x = "100 mm"
    settings.pilot_radius_y = 0

    output = opsys.analyses.run_physical_optics_propagation(
        x_sampling=32, y_sampling=32, data_type="phase", separate_xy=True, zoom=1
    )
    assert output.shape == (128, 64)
    assert settings.pilot_radius_mode == "user"
    assert settings.pilot_radius_x == zmx.Quantity(100, "mm")
    assert settings.pilot_radius_y == zmx.Quantity(0, "mm")
