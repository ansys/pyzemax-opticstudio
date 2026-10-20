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

"""Grid Sag sequential surface type and associated logic."""

from collections.abc import Mapping
from dataclasses import dataclass
import math
from pathlib import Path
import tempfile
from typing import Literal
import warnings

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.gridsag import _GRID_FILE_UNIT_MAP, StructuredGridSagData
from ..utilities.net import get_zosapi_symbol
from ..utilities.strings import quoted
from ..utilities.units import get_lens_units, lens_quantity, to_quantity
from .surface import SurfaceData
from .zernike import (
    Ty_ZernikeCoeffs,
    ZernikeStandardSag,
    _format_zernike_coeffs,
    _parse_zernike_coeffs,
)

_TY_GRID_SAG_INTERPOLATE_METHOD = Literal[0, 1, "bicubic", "linear"]

_GRID_FIELD_ALIASES = {
    "sag": ("z", "sag"),
    "dzdx": ("dzdx", "dz_dx", "dsag_dx"),
    "dzdy": ("dzdy", "dz_dy", "dsag_dy"),
    "d2zdxdy": ("d2zdxdy", "d2z_dxdy", "d2sag_dxdy", "cross_derivative"),
    "nodata": ("nodata", "no_data", "invalid"),
}


def _parse_interpolate_method(value: int | str) -> int:
    if isinstance(value, str):
        match value.strip().lower():
            case "bicubic" | "bicubic spline":
                return 0
            case "linear":
                return 1
            case _:
                raise ValueError("Interpolation method must be 0, 1, 'bicubic', or 'linear'.")

    method = int(value)
    if method not in (0, 1):
        raise ValueError("Interpolation method must be 0, 1, 'bicubic', or 'linear'.")
    return method


def _format_interpolate_method(value: int) -> str:
    method = _parse_interpolate_method(value)
    label = "bicubic" if method == 0 else "linear"
    return quoted(label) + f" ({method})"


def _coerce_plain_array(values, dtype) -> np.ndarray:
    return np.asarray(getattr(values, "m", values), dtype=dtype)


def _coerce_grid_shape(values, *, nx: int | None, ny: int | None, field_name: str) -> tuple[np.ndarray, int, int]:
    arr = np.asarray(values)
    if arr.ndim == 2:
        arr_ny, arr_nx = arr.shape
        nx = arr_nx if nx is None else nx
        ny = arr_ny if ny is None else ny
        if nx is None or ny is None:
            raise AssertionError("Grid dimensions could not be determined.")
        if arr.shape != (ny, nx):
            raise ValueError(f"{field_name} array must have shape ({ny}, {nx}); got {arr.shape}.")
        return arr, int(nx), int(ny)

    if arr.ndim == 1:
        if nx is None or ny is None:
            raise ValueError(
                f"Flat {field_name} arrays require both 'nx' and 'ny' so they can be reshaped into the grid."
            )
        if arr.size != nx * ny:
            raise ValueError(f"Flat {field_name} array must contain nx*ny={nx * ny} elements; got {arr.size}.")
        return arr.reshape(ny, nx), nx, ny

    raise ValueError(f"{field_name} array must be 1D or 2D, but got {arr.ndim} dimensions.")


def _extract_grid_field(grid_data, field_name: str):
    aliases = _GRID_FIELD_ALIASES[field_name]
    if isinstance(grid_data, Mapping):
        names = {key.casefold(): key for key in grid_data.keys()}
        for alias in aliases:
            if alias.casefold() in names:
                return grid_data[names[alias.casefold()]]
        return None

    if isinstance(grid_data, np.ndarray) and grid_data.dtype.names is not None:
        names = {name.casefold(): name for name in grid_data.dtype.names}
        for alias in aliases:
            if alias.casefold() in names:
                return grid_data[names[alias.casefold()]]
    return None


@dataclass(init=False, frozen=True)
class GridSagData(SurfaceData):
    """Data associated with a Grid Sag surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    """First even aspheric coefficient (r² term)."""
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    """Second even aspheric coefficient (r⁴ term)."""
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    """Third even aspheric coefficient (r⁶ term)."""
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    """Fourth even aspheric coefficient (r⁸ term)."""
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    """Fifth even aspheric coefficient (r¹⁰ term)."""
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    """Sixth even aspheric coefficient (r¹² term)."""
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    """Seventh even aspheric coefficient (r¹⁴ term)."""
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    """Eighth even aspheric coefficient (r¹⁶ term)."""
    zernike_decenter_x: RealQuantityTy = Quantity(0.0, "mm")
    """Zernike decenter in the X direction."""
    zernike_decenter_y: RealQuantityTy = Quantity(0.0, "mm")
    """Zernike decenter in the Y direction."""
    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    """Normalization radius for the Zernike terms."""
    zcoeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")
    """Array of Zernike coefficients."""
    interpolate_method: Literal["bicubic", "linear"] = "bicubic"
    """Interpolation method for the grid sag surface, either 'bicubic' or 'linear'."""

    _surf_type = SurfaceType.GridSag

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (r²)",
        "a2": "Alpha 2 (r⁴)",
        "a3": "Alpha 3 (r⁶)",
        "a4": "Alpha 4 (r⁸)",
        "a5": "Alpha 5 (r¹⁰)",
        "a6": "Alpha 6 (r¹²)",
        "a7": "Alpha 7 (r¹⁴)",
        "a8": "Alpha 8 (r¹⁶)",
        "zernike_decenter_x": "Zernike Decenter X",
        "zernike_decenter_y": "Zernike Decenter Y",
        "norm_radius": "Normalization Radius",
        "zcoeffs": "Zernike Coefficients",
        "interpolate_method": "Interpolation Method",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "zcoeffs": _format_zernike_coeffs,
        "interpolate_method": _format_interpolate_method,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "zcoeffs": lambda v: tuple((f"z{i + 1}", f"A{i + 1}") for i in range(v.m.size)),
    }

    def __init__(
        self,
        *,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        zernike_decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        zernike_decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
        zcoeffs: Ty_ZernikeCoeffs | None = None,
        norm_radius: ConvertableToRealScalarQuantityTy = 100.0,
        interpolate_method: _TY_GRID_SAG_INTERPOLATE_METHOD = "bicubic",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = math.inf,
        chip_zone: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the Grid Sag surface data.

        Parameters
        ----------
        a1 : :class:`pint.Quantity` | float | int | str
            First even aspheric coefficient (r² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a2 : :class:`pint.Quantity` | float | int | str
            Second even aspheric coefficient (r⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a3 : :class:`pint.Quantity` | float | int | str
            Third even aspheric coefficient (r⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a4 : :class:`pint.Quantity` | float | int | str
            Fourth even aspheric coefficient (r⁸ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁷
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a5 : :class:`pint.Quantity` | float | int | str
            Fifth even aspheric coefficient (r¹⁰ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a6 : :class:`pint.Quantity` | float | int | str
            Sixth even aspheric coefficient (r¹² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹¹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a7 : :class:`pint.Quantity` | float | int | str
            Seventh even aspheric coefficient (r¹⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a8 : :class:`pint.Quantity` | float | int | str
            Eighth even aspheric coefficient (r¹⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        zernike_decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter of the Zernike coefficients in the x-direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        zernike_decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter of the Zernike coefficients in the y-direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        zcoeffs : :class:`numpy.ndarray` or :class:`pint.Quantity` of array or dict
            Zernike coefficients for the lens surface.

            This can be given as:

                - a dictionary with keys as coefficient numbers and values as the corresponding coefficients
                - an array containing the coefficients in order
                - a :class:`pint.Quantity` representing the coefficients as a single array

            Any values specified without units are assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: None, meaning no coefficients are specified.

        norm_radius : :class:`pint.Quantity` | float | int | str
            Normalization radius for the aspheric coefficients.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 100.0.

        interpolate_method : {"bicubic", "linear"}
            Interpolation method to use for the grid sag surface.

            - "bicubic": Use bicubic interpolation.
            - "linear": Use linear interpolation.

            Default: "bicubic".

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "a1", to_quantity(a1, get_lens_units() ** -1))
        object.__setattr__(self, "a2", to_quantity(a2, get_lens_units() ** -3))
        object.__setattr__(self, "a3", to_quantity(a3, get_lens_units() ** -5))
        object.__setattr__(self, "a4", to_quantity(a4, get_lens_units() ** -7))
        object.__setattr__(self, "a5", to_quantity(a5, get_lens_units() ** -9))
        object.__setattr__(self, "a6", to_quantity(a6, get_lens_units() ** -11))
        object.__setattr__(self, "a7", to_quantity(a7, get_lens_units() ** -13))
        object.__setattr__(self, "a8", to_quantity(a8, get_lens_units() ** -15))
        object.__setattr__(self, "zernike_decenter_x", lens_quantity(zernike_decenter_x))
        object.__setattr__(self, "zernike_decenter_y", lens_quantity(zernike_decenter_y))
        object.__setattr__(self, "norm_radius", lens_quantity(norm_radius))
        if zcoeffs is None:
            zcoeffs = lens_quantity(np.array([]))
        object.__setattr__(self, "zcoeffs", _parse_zernike_coeffs(zcoeffs, max_terms=231))
        interp_method = _parse_interpolate_method(interpolate_method)
        object.__setattr__(self, "interpolate_method", "bicubic" if interp_method == 0 else "linear")


class GridSagSurface(ZernikeStandardSag):
    """A sequential Grid Sag surface."""

    data_class_type = GridSagData

    _api_data_name = "ISurfaceGridSag"

    @property
    def extrapolate(self) -> bool:
        """Grid Sag surfaces do not expose a separate extrapolation toggle."""
        raise AttributeError("GridSagSurface does not support extrapolation.")

    @extrapolate.setter
    def extrapolate(self, value: bool):
        raise AttributeError("GridSagSurface does not support extrapolation.")

    @property
    def interpolate_method(self) -> Literal["bicubic", "linear"]:
        """Interpolation method as 0 for bicubic or 1 for linear."""
        if int(self.TheData.Interpolate) == 0:
            return "bicubic"
        return "linear"

    @interpolate_method.setter
    def interpolate_method(self, value: int | _TY_GRID_SAG_INTERPOLATE_METHOD):
        method = _parse_interpolate_method(value)
        self.TheData.Interpolate = get_zosapi_symbol("Editors.LDE.InterpolationMethod")(method)

    def write_grid_data_file(
        self,
        grid_data: RealArrayTy | RealArrayQuantityTy | StructuredGridSagData | Mapping[str, RealArrayTy] | None = None,
        *,
        filename: str | Path | None = None,
        delta_x: ConvertableToRealScalarQuantityTy | None = None,
        delta_y: ConvertableToRealScalarQuantityTy | None = None,
        unitflag: int | None = None,
        xdec: ConvertableToRealScalarQuantityTy | None = None,
        ydec: ConvertableToRealScalarQuantityTy | None = None,
        sag: RealArrayTy | RealArrayQuantityTy | None = None,
        dzdx: RealArrayTy | RealArrayQuantityTy | None = None,
        dzdy: RealArrayTy | RealArrayQuantityTy | None = None,
        d2zdxdy: RealArrayTy | RealArrayQuantityTy | None = None,
        nodata: RealArrayTy | None = None,
        nx: int | None = None,
        ny: int | None = None,
        on_overwrite: Literal["pass", "warn", "raise"] = "raise",
    ) -> Path:
        """Serialize grid sag data to an OpticStudio `.DAT` file.

        Parameters
        ----------
        grid_data : numpy.ndarray or mapping
            Either a plain sag array, or a structured array / mapping with columns named
            ``z``, ``dzdx``, ``dzdy``, ``d2zdxdy``, and ``nodata``. A 2D grid must be shaped
            as ``(ny, nx)`` so each row maps to one y-coordinate and each column maps to one x-coordinate.

            Default: None

        filename : str | pathlib.Path
            Output file path. If omitted, a temporary `.DAT` file is created.

            Default: None

        delta_x, delta_y : :class:`pint.Quantity` | float | int | str
            Grid spacing in the x and y directions.

            Default: None

        unitflag : int
            Unit code for the exported file: 0=mm, 1=cm, 2=in, 3=m.

            Default: None

        xdec, ydec : :class:`pint.Quantity` | float | int | str
            Grid decenter values written into the file header.

            Default: None

        sag, dzdx, dzdy, d2zdxdy, nodata : array-like
            Explicit column arrays. If ``grid_data`` is structured, any explicitly provided column overrides the
            same-named structured column.

        nx, ny : int
            Required when any provided grid arrays are flat instead of 2D.

        on_overwrite : {"pass", "warn", "raise"}
            Overwrite behavior when ``filename`` already exists.

            Default: "raise"

        Returns
        -------
        pathlib.Path
            Path to the serialized `.DAT` file.
        """
        if isinstance(grid_data, StructuredGridSagData):
            if delta_x is None:
                delta_x = grid_data.delta_x
            if delta_y is None:
                delta_y = grid_data.delta_y
            if unitflag is None:
                unitflag = grid_data.unitflag
            if xdec is None:
                xdec = grid_data.xdec
            if ydec is None:
                ydec = grid_data.ydec

        if delta_x is None or delta_y is None:
            raise ValueError(
                "Grid Sag export requires delta_x and delta_y, either explicitly or via StructuredGridSagData."
            )

        unitflag = 0 if unitflag is None else int(unitflag)
        xdec = 0.0 if xdec is None else xdec
        ydec = 0.0 if ydec is None else ydec

        if unitflag not in _GRID_FILE_UNIT_MAP:
            raise ValueError("unitflag must be one of 0 (mm), 1 (cm), 2 (in), or 3 (m).")

        if grid_data is not None:
            sag = _extract_grid_field(grid_data, "sag") if sag is None else sag
            dzdx = _extract_grid_field(grid_data, "dzdx") if dzdx is None else dzdx
            dzdy = _extract_grid_field(grid_data, "dzdy") if dzdy is None else dzdy
            d2zdxdy = _extract_grid_field(grid_data, "d2zdxdy") if d2zdxdy is None else d2zdxdy
            nodata = _extract_grid_field(grid_data, "nodata") if nodata is None else nodata
            if (
                sag is None
                and not isinstance(grid_data, Mapping)
                and not (isinstance(grid_data, np.ndarray) and grid_data.dtype.names is not None)
            ):
                sag = grid_data

        if sag is None:
            raise ValueError("Grid Sag export requires sag values, either via 'grid_data' or the 'sag' argument.")

        file_unit = _GRID_FILE_UNIT_MAP[unitflag]
        inverse_file_unit = file_unit**-1

        sag_arr = lens_quantity(sag, opsys=self.opsys).to(file_unit).m
        sag_arr, nx, ny = _coerce_grid_shape(sag_arr, nx=nx, ny=ny, field_name="sag")
        sag_arr = np.asarray(sag_arr, dtype=np.float64)

        if dzdx is None:
            dzdx_arr = np.zeros((ny, nx), dtype=np.float64)
        else:
            dzdx_arr, _, _ = _coerce_grid_shape(_coerce_plain_array(dzdx, np.float64), nx=nx, ny=ny, field_name="dzdx")
            dzdx_arr = np.asarray(dzdx_arr, dtype=np.float64)

        if dzdy is None:
            dzdy_arr = np.zeros((ny, nx), dtype=np.float64)
        else:
            dzdy_arr, _, _ = _coerce_grid_shape(_coerce_plain_array(dzdy, np.float64), nx=nx, ny=ny, field_name="dzdy")
            dzdy_arr = np.asarray(dzdy_arr, dtype=np.float64)

        if d2zdxdy is None:
            d2zdxdy_arr = np.zeros((ny, nx), dtype=np.float64)
        else:
            cross = to_quantity(d2zdxdy, get_lens_units() ** -1).to(inverse_file_unit).m
            d2zdxdy_arr, _, _ = _coerce_grid_shape(cross, nx=nx, ny=ny, field_name="d2zdxdy")
            d2zdxdy_arr = np.asarray(d2zdxdy_arr, dtype=np.float64)

        if nodata is None:
            nodata_arr = np.zeros((ny, nx), dtype=np.int64)
        else:
            nodata_arr, _, _ = _coerce_grid_shape(
                _coerce_plain_array(nodata, np.int64), nx=nx, ny=ny, field_name="nodata"
            )
            nodata_arr = np.asarray(nodata_arr, dtype=np.int64)

        delta_x_value = float(lens_quantity(delta_x, opsys=self.opsys).to(file_unit).m)
        delta_y_value = float(lens_quantity(delta_y, opsys=self.opsys).to(file_unit).m)
        xdec_value = float(lens_quantity(xdec, opsys=self.opsys).to(file_unit).m)
        ydec_value = float(lens_quantity(ydec, opsys=self.opsys).to(file_unit).m)

        if filename is None:
            with tempfile.NamedTemporaryFile(suffix=".DAT", delete=False) as tmp_file:
                out_path = Path(tmp_file.name)
        else:
            out_path = Path(filename)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            if out_path.exists():
                if on_overwrite == "raise":
                    raise FileExistsError(f"Grid data file already exists: {out_path}")
                if on_overwrite == "warn":
                    warnings.warn(f"Grid data file already exists and will be overwritten: {out_path}")

        def _fmt(value: float) -> str:
            return format(float(value), ".16g")

        lines = [
            f"{nx} {ny} {_fmt(delta_x_value)} {_fmt(delta_y_value)} {unitflag} {_fmt(xdec_value)} {_fmt(ydec_value)}"
        ]
        for values in zip(
            sag_arr.ravel(),
            dzdx_arr.ravel(),
            dzdy_arr.ravel(),
            d2zdxdy_arr.ravel(),
            nodata_arr.ravel(),
            strict=True,
        ):
            z_value, dzdx_value, dzdy_value, d2zdxdy_value, nodata_value = values
            lines.append(
                f"{_fmt(z_value)} {_fmt(dzdx_value)} {_fmt(dzdy_value)} {_fmt(d2zdxdy_value)} {int(nodata_value)}"
            )

        out_path.write_text("\n".join(lines) + "\n", encoding="ascii")
        return out_path

    def import_grid_data(
        self,
        grid_data: StructuredGridSagData | np.ndarray | Mapping[str, np.ndarray] | None = None,
        *,
        filename: str | Path | None = None,
        cleanup: bool | None = None,
        **kwargs,
    ) -> Path:
        """Write grid sag data to disk and import it via :meth:`.Surface.import_data_file`.

        If ``filename`` is omitted, a temporary `.DAT` file is created and cleaned up after import by default.

        Parameters
        ----------
        grid_data : :class:`.StructuredGridSagData` | numpy.ndarray | Mapping[str, numpy.ndarray] | None
            Grid sag data to be written and imported. If ``None``, the ``filename`` must be provided.

            Default: None

        filename : str | pathlib.Path | None
            Path to the `.DAT` file to write. If ``None``, a temporary file is created.

            Default: None

        cleanup : bool | None
            Whether to delete the temporary file after import. If ``None``, defaults to ``True`` if a
            temporary file is generated.

            Default: None

        **kwargs
            Additional keyword arguments passed to :meth:`.write_grid_data_file`.

        Returns
        -------
        pathlib.Path
            Path to the imported `.DAT` file.
        """
        generated_temp = filename is None
        if cleanup is None:
            cleanup = generated_temp

        out_path = self.write_grid_data_file(grid_data, filename=filename, **kwargs)
        try:
            self.import_data_file(out_path)
        finally:
            if cleanup and generated_temp and out_path.is_file():
                out_path.unlink()

        return out_path
