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

"""User-facing specification objects for sequential-system construction workflows."""

from dataclasses import dataclass
import logging
from typing import Literal

from .surfaces import StandardData, SurfaceData
from .utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from .utilities.data import BaseFrozenData
from .utilities.units import lens_quantity, to_quantity

logger = logging.getLogger(__name__)


def _copy_surface_data(data: SurfaceData, **overrides) -> SurfaceData:
    kwargs = {f.name: getattr(data, f.name) for f in data.active_nonaux_fields()}
    kwargs.update(overrides)
    return type(data)(**kwargs)


@dataclass(frozen=True, init=False)
class Gap(BaseFrozenData):
    """Explicit inter-surface spacing specification for sequential construction."""

    thickness: RealQuantityTy
    """Thickness of the gap."""

    def __init__(self, thickness: ConvertableToRealScalarQuantityTy):
        """Initialize the gap specification.

        Parameters
        ----------
        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the gap.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.
        """
        object.__setattr__(self, "thickness", lens_quantity(thickness))


@dataclass(frozen=True, init=False)
class BaseCementedLensElementSpec(BaseFrozenData):
    """Base class for cemented lens element specifications for sequential construction."""

    surfaces: dict[str, SurfaceData]
    """Mapping of surface identifiers to their corresponding surface data."""
    stop_surface: str | None
    """Identifier of the stop surface, if any."""

    def __init__(
        self,
        surfaces: tuple[SurfaceData | tuple[str | None, SurfaceData], ...],
        inner_materials: tuple[str, ...] | str,
        inner_thicknesses: tuple[ConvertableToRealScalarQuantityTy, ...] | ConvertableToRealScalarQuantityTy,
        stop_surface: int | None = None,
    ):
        """Initialize the cemented lens element specification.

        Parameters
        ----------
        surfaces : tuple[:class:`.SurfaceData` | tuple[str | None, :class:`.SurfaceData`], ...]
            The surfaces that make up the cemented lens element. Each surface can be specified
            either as a :class:`.SurfaceData` instance or as a tuple containing an optional
            identifier and a :class:`.SurfaceData` instance.

        inner_materials : tuple[str, ...] | str
            The materials for the inner surfaces between the specified surfaces. If a single
            string is provided, it will be applied to all inner surfaces.

        inner_thicknesses : tuple[pint.Quantity | float | int | str, ...] | pint.Quantity | float | int | str
            The thicknesses of the inner surfaces between the specified surfaces. If a single
            value is provided, it will be applied to all inner surfaces.

        stop_surface : int | None, optional
            The index of the stop surface, if any.

            Default: None
        """
        if len(surfaces) < 2:
            raise ValueError("Cemented lens element must have at least two surfaces")

        if not isinstance(inner_materials, tuple):
            inner_materials = (inner_materials,) * (len(surfaces) - 1)
        if not isinstance(inner_thicknesses, tuple):
            inner_thicknesses = (inner_thicknesses,) * (len(surfaces) - 1)
        if len(inner_materials) != len(inner_thicknesses):
            raise ValueError("Number of inner materials must match number of inner thicknesses")
        if len(inner_materials) != len(surfaces) - 1:
            raise ValueError("Number of inner materials must be one less than number of surfaces")

        processed_surfaces: dict[str, SurfaceData] = {}
        for surf, mat, thick in zip(surfaces, inner_materials + ("",), inner_thicknesses + (0,)):
            if isinstance(surf, tuple):
                key, surf = surf
            else:
                key = None

            if key is None:
                key = f"__*_{len(processed_surfaces)}"

            if not isinstance(surf, SurfaceData):
                raise TypeError(f"Expected 'surfaces' to be SurfaceData, got {type(surf)}")

            mat = str(mat).strip()
            if mat:
                if surf.material and "material" not in surf.inactive_properties:
                    if surf.material.casefold() != mat.casefold():
                        logger.warning(
                            "Surface material '%s' does not match inner material '%s'. Using inner material.",
                            surf.material,
                            mat,
                        )
            else:
                if "material" not in surf.inactive_properties:
                    mat = surf.material

            tce = surf.tce
            if mat and tce.m == 0 and "tce" not in surf.inactive_properties:
                tce = to_quantity(float("inf"), tce.units)

            thick = lens_quantity(thick)
            if thick.m != 0:
                if surf.thickness.m != 0 and "thickness" not in surf.inactive_properties:
                    logger.warning(
                        "Surface thickness '%s' is non-zero, but inner thickness is '%s'. Using inner thickness.",
                        surf.thickness,
                        thick,
                    )
            else:
                if "thickness" not in surf.inactive_properties:
                    thick = surf.thickness

            mech_sdia = surf.mech_sdia
            if "mech_sdia" not in surf.inactive_properties and "clear_sdia" not in surf.inactive_properties:
                if mech_sdia.m == 0 and surf.clear_sdia.m != 0:
                    mech_sdia = surf.clear_sdia

            processed_surfaces[key] = _copy_surface_data(
                surf,
                material=mat,
                thickness=thick,
                tce=tce,
                mech_sdia=mech_sdia,
            )

        object.__setattr__(self, "surfaces", processed_surfaces)
        object.__setattr__(
            self,
            "stop_surface",
            None if stop_surface is None else list(processed_surfaces.keys())[stop_surface],
        )


@dataclass(frozen=True, init=False)
class SingletLensElement(BaseCementedLensElementSpec):
    """Two-surface lens element specification for sequential construction."""

    def __init__(
        self,
        front: SurfaceData,
        back: SurfaceData,
        material: str,
        center_thickness: ConvertableToRealScalarQuantityTy,
        stop_surface: Literal["front", "back"] | None = None,
        front_key: str | None = None,
        back_key: str | None = None,
    ):
        """Initialize the lens element specification.

        Parameters
        ----------
        front : :class:`.SurfaceData`
            The front surface of the singlet lens element.

        back : :class:`.SurfaceData`
            The back surface of the singlet lens element.

        material : str
            The material of the lens element.

        center_thickness : pint.Quantity | float | int | str
            The center thickness of the lens element.

        stop_surface : {"front", "back"} | None
            The stop surface of the lens element.

            Default: None

        front_key : str | None
            The identifier for the front surface.

            Default: None

        back_key : str | None
            The identifier for the back surface.

            Default: None
        """
        match stop_surface:
            case "front":
                stop_surf = 0
            case "back":
                stop_surf = 1
            case _:
                stop_surf = None

        super().__init__(
            surfaces=((front_key, front), (back_key, back)),
            inner_materials=material,
            inner_thicknesses=center_thickness,
            stop_surface=stop_surf,
        )


@dataclass(frozen=True, init=False)
class DoubletLensElement(BaseCementedLensElementSpec):
    """Three-surface cemented doublet lens element specification for sequential construction."""

    def __init__(
        self,
        front: SurfaceData,
        middle: SurfaceData,
        back: SurfaceData,
        materials: tuple[str, str] | str,
        thicknesses: (
            tuple[ConvertableToRealScalarQuantityTy, ConvertableToRealScalarQuantityTy]
            | ConvertableToRealScalarQuantityTy
        ),
        stop_surface: Literal["front", "middle", "back"] | None = None,
        front_key: str | None = None,
        middle_key: str | None = None,
        back_key: str | None = None,
    ):
        """Initialize the doublet lens element specification.

        Parameters
        ----------
        front : :class:`.SurfaceData`
            The front surface of the doublet lens element.

        middle : :class:`.SurfaceData`
            The middle surface of the doublet lens element.

        back : :class:`.SurfaceData`
            The back surface of the doublet lens element.

        materials : tuple[str, str] | str
            The materials of the lens element. If a single material is provided, it is applied
            to both lens elements.

        thicknesses : (
            tuple[pint.Quantity | float | int | str, pint.Quantity | float | int | str]
            | pint.Quantity | float | int | str
        )
            The thicknesses of the lens element. If a single value is provided, it is applied
            to both lens elements.

        stop_surface : {"front", "middle", "back"} | None
            The stop surface of the lens element.

            Default: None

        front_key : str | None
            The identifier for the front surface.

            Default: None

        middle_key : str | None
            The identifier for the middle surface.

            Default: None

        back_key : str | None
            The identifier for the back surface.

            Default: None
        """
        match stop_surface:
            case "front":
                stop_surf = 0
            case "middle":
                stop_surf = 1
            case "back":
                stop_surf = 2
            case _:
                stop_surf = None

        super().__init__(
            surfaces=((front_key, front), (middle_key, middle), (back_key, back)),
            inner_materials=materials,
            inner_thicknesses=thicknesses,
            stop_surface=stop_surf,
        )


@dataclass(frozen=True, init=False)
class FlatStopElement(BaseFrozenData):
    """Flat stop element specification for sequential construction."""

    data: StandardData
    """Flat stop element data as a Standard surface."""

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy,
        mech_sdia: ConvertableToRealScalarQuantityTy | None = None,
    ):
        """Initialize the flat stop element specification.

        Parameters
        ----------
        clear_sdia : pint.Quantity | float | int | str
            The clear stop diameter of the flat stop element.

        mech_sdia : pint.Quantity | float | int | str | None
            The mechanical stop diameter of the flat stop element. If not provided, it defaults
            to the value of `clear_sdia`.

            Default: None
        """
        if mech_sdia is None:
            mech_sdia = clear_sdia
        object.__setattr__(self, "data", StandardData(clear_sdia=clear_sdia, mech_sdia=mech_sdia))
