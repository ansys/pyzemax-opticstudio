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

"""System wavelength data classes."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Iterator, Literal
import weakref

import numpy as np
from pint.facets.plain import PlainUnit

from .. import Unit
from ..editor_row_base import EditorRowBase, EditorRowData
from ..env import _TRACE_LOG_LEVEL, logtrace, temp_action_system_status_log_verbosity
from ..parameter.base import _ParameterInfo
from ..parameter.waves import SystemWavelengthParameter, SystemWavelengthWeightParameter
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy, StructArrayTy
from ..utilities.misc import PrintableBase, classproperty
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import indent
from ..utilities.units import to_quantity

if TYPE_CHECKING:
    from .base import SystemData

logger = logging.getLogger(__name__)

_TY_WAVE_PRESETS = Literal[
    "FdC_Visible",
    "Photopic_Bright",
    "Scotopic_Dark",
    "HeNe_0p6328",
    "HeNe_0p5438",
    "Argon_0p4880",
    "Argon_0p5145",
    "NDYAG_1p0641",
    "NDGlass_1p054",
    "CO2_10p60",
    "CrLiSAF_0p840",
    "TiAl203_0p760",
    "Ruby_0p6943",
    "HeCadmium_0p4416",
    "HeCadmium_0p3536",
    "HeCadmium_0p3250",
    "t_1p014",
    "r_0p707",
    "C_0p656",
    "d_0p587",
    "F_0p486",
    "g_0p436",
    "i_0p365",
    "Fp_0p365",
    "e_0p54607",
    "Cp_0p6438469",
    "FpeCp_Visible",
    "THz_193p10",
]


@dataclass(frozen=True)
class WavelengthData(EditorRowData):
    """Frozen data associated with a system :class:`.Wavelength` object."""

    wavelength: RealQuantityTy
    """The wavelength value."""
    weight: float
    """The weight of the wavelength."""

    @property
    def description(self) -> str:
        """A brief description of the wavelength data."""
        return self.format_value("wavelength", spec=".3f")


class Wavelength(EditorRowBase[WavelengthData, "SystemWavelengths"]):
    """A wrapped system explorer wavelength instance."""

    data_class_type = WavelengthData

    _type_name = "Wavelength"

    _api_row_getter = "TheWavelengths.GetWavelength"

    _param_metadata = {
        **EditorRowBase._param_metadata,
        "wavelength": _ParameterInfo(SystemWavelengthParameter),
        "weight": _ParameterInfo(SystemWavelengthWeightParameter),
    }

    @property
    def _special_str(self) -> str:
        if self.is_primary:
            return " (PRIMARY)"
        if not self.is_active:
            return " (INACTIVE)"
        return super()._special_str

    @property
    def is_active(self) -> bool:
        """Whether the wavelength is currently enabled."""
        return bool(self.TheWavelength.IsActive)

    @property
    def is_primary(self) -> bool:
        """Whether this is the primary wavelength."""
        return bool(self.TheWavelength.IsPrimary)

    @property
    def wavelength(self) -> SystemWavelengthParameter:
        """Value of the wavelength."""
        return self._wavelength

    @wavelength.setter
    def wavelength(self, value: ConvertableToRealScalarQuantityTy):
        self._wavelength.value = value

    @property
    def weight(self) -> SystemWavelengthWeightParameter:
        """Weight value associated with the wavelength."""
        return self._weight

    @weight.setter
    def weight(self, value: float):
        self._weight.value = value

    @property
    @raise_if_disconnected
    def TheWavelength(self):
        """The underlying wavelength object.

        Type: ``ZOSAPI.SystemData.IWavelength``
        """
        return self.TheRow

    def make_primary(self) -> bool:
        """Set this wavelength as the primary one.

        Returns
        -------
        bool
            True if the wavelength was successfully set as primary, False otherwise.
        """
        opsys_name = get_owning_opsys(self).name
        if self.is_primary:
            logger.warning(
                "Wavelength number %d is already the primary wavelength in system '%s'",
                self.number,
                opsys_name,
            )
        else:
            self.TheWavelength.MakePrimary()
            if self.is_primary:
                logger.info(
                    "Wavelength number %d is now the primary wavelength in system '%s'",
                    self.number,
                    opsys_name,
                )
            else:
                logger.error(
                    "Failed to make wavelength number %d the primary one in system '%s'",
                    self.number,
                    opsys_name,
                )

        return self.is_primary


class SystemWavelengths(PrintableBase):
    """A wrapper around the system explorer wavelengths data."""

    __reserved_wave_names = ("all", "primary", "poly")

    def __init__(self, TheWavelengths, owner: "SystemData"):
        """Initialize the system wavelengths wrapper."""
        self.__TheWavelengths = TheWavelengths
        self.__owner = weakref.ref(owner)

        self._waves: list[Wavelength] = []
        self._refresh_container()

    def __getitem__(self, key: str | int) -> Wavelength:
        """Access a wavelength by its number, or aliased name.

        Parameters
        ----------
        key : str | int
            The wavelength number (1-based), or the name of the wavelength.

        Returns
        -------
        wave : :class:`.Wavelength`
            The wavelength object corresponding to ``key``.

        Raises
        ------
        KeyError
            If ``key`` is a string which does not match any wavelength name, or the reserved alias "primary".
        ValueError
            If ``key`` is an integer which is out of range of valid wavelength numbers.
        TypeError
            If ``key`` is not a string or integer.
        """
        if isinstance(key, str):
            if key.casefold() == "primary":
                return self.primary

            try:
                return next(w for w in self if w.name == key)
            except StopIteration:
                raise KeyError(f"No wavelength found with name: {key}")

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        return self._waves[self._check_index(key)]

    def __delitem__(self, key: Wavelength | str | int):
        """Remove a wavelength from the system data."""
        self.remove(key)

    def __iter__(self) -> Iterator[Wavelength]:
        """Get an iterator for the wavelength list."""
        return iter(self._waves)

    def __reversed__(self):
        """Get a reverse iterator for the wavelength list."""
        return reversed(self._waves)

    def __len__(self) -> int:
        """Get the number of wavelengths."""
        return len(self._waves)

    def __str__(self) -> str:
        """Make a string representation of all the wavelength data."""
        return f"Wavelength data, {self.num} wavelengths\n\n" + "\n\n".join(indent(str(wav)) for wav in self)

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(w.name for w in self) + ("primary",)

    @classproperty
    def reserved_aliases(cls) -> tuple[str, ...]:
        """Reserved names for wavelengths, these cannot be used as custom aliases."""
        return cls.__reserved_wave_names

    @property
    def maximum(self) -> Wavelength:
        """Get the wavelength object with the maximum wavelength value."""
        return max(self, key=lambda x: x.wavelength.value)

    @property
    def minimum(self) -> Wavelength:
        """Get the wavelength object with the minimum wavelength value."""
        return min(self, key=lambda x: x.wavelength.value)

    @property
    def num(self) -> int:
        """Get the number of wavelengths currently defined in the system."""
        return len(self)

    @property
    @raise_if_owner_destroyed("system data", "wavelength data")
    def owner(self) -> "SystemData":
        """The :class:`.SystemData` instance which owns these wavelength data."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def primary(self) -> Wavelength:
        """Get the primary wavelength."""
        return next((wave for wave in self if wave.is_primary))

    @property
    def units(self) -> PlainUnit:
        """The units of the wavelengths."""
        return Unit("um")

    @property
    @raise_if_disconnected
    def TheWavelengths(self):
        """A reference to the underlying ``IWavelengths`` object.

        Type: ``ZOSAPI.SystemData.IWavelengths``
        """
        return self.__TheWavelengths

    def _check_index(self, index: int) -> int:
        if index < 1 or index > self.num:
            raise ValueError(f"Wavelength number {index} is not in range [1, {self.num}]")

        return index - 1

    def _clear_container(self):
        for wave in self._waves:
            wave._invalidate()
        self._waves.clear()
        logtrace(logger, "Cleared internal wavelengths list.")

    def _refresh_container(self):
        self._clear_container()

        Waves = self.TheWavelengths
        with temp_action_system_status_log_verbosity("Off"):
            for i in range(Waves.NumberOfWavelengths):
                Wave = Waves.GetWavelength(i + 1)
                if Wave is None:
                    raise RuntimeError(f"Could not retrieve Wavelength number: {i + 1}")

                self._append_wave(Wavelength(Wave, self))

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass

    def _append_wave(self, wave: Wavelength, key: str | None = None):
        from .. import _SESSION

        self._waves.append(wave)
        if not _SESSION.attempting_connection and logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(logger, "Appended wave (%s) to internal list (size: %d)", wave.description, len(self))
        if key:
            wave.name = key

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass
        return wave

    def _remove_wave(self, number: int, data: WavelengthData):
        index = self._check_index(number)
        for wave in self._waves[(index + 1) :]:  # decrement subsequent wavelength row handles
            wave._reset_row_handle(off=-1)
        self._waves[index]._invalidate()
        del self._waves[index]
        if logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(
                logger,
                "Deleted wavelength (%s) at index %d, from internal list (size: %d)",
                data.description,
                index,
                len(self),
            )

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass
        return data

    def append(
        self, wavelength: ConvertableToRealScalarQuantityTy, weight: float = 1.0, key: str | None = None
    ) -> Wavelength:
        """Append a new wavelength to the system data.

        Parameters
        ----------
        wavelength : :class:`pint.Quantity` | float | int | str
            The wavelength value.

            If a value is specified without units, it is assumed to be in :attr:`.SystemWavelengths.units`.

        weight : float
            Optional weight.

            Default: 1.0

        key : str | None
            Optional alias / key to assign to the wavelength.

            Default: None

        Returns
        -------
        wave : :class:`.Wavelength`
            The wavelength which was added.
        """
        wavelength = float(to_quantity(wavelength, self.units).m)

        opsys = get_owning_opsys(self)
        Wave = self.TheWavelengths.AddWavelength(wavelength, weight)
        if Wave is None:
            raise RuntimeError(
                f"Could not add another wavelength to system '{opsys.name}', "
                f"maximum supported number ({self.num}) reached."
            )

        logtrace(logger, "Added Wavelength object to system '%s'", opsys.name)
        wave = self._append_wave(Wavelength(Wave, self), key=key)
        logger.info("Added a new wavelength to system '%s'; wave info: %s", opsys.name, wave.description)

        return wave

    def asarray(self, units: str | PlainUnit | None = None, exclude_inactive: bool = False) -> StructArrayTy:
        """Make a structured array of all wavelength values with their weights.

        Parameters
        ----------
        units : str | pint.Unit | None
            Units to convert wavelength values to.

            Default: None, such that no conversion is performed.

        exclude_inactive: bool
            Whether to exclude any entries for inactive wavelengths.

            Default: False

        Returns
        -------
        arr : :class:`numpy.ndarray`
            A structured array with columns labelled with their respective wavelength properties.
        """
        if not units:
            units = self.units

        n_active = sum(wave.is_active for wave in self) if exclude_inactive else self.num
        data = np.zeros(n_active, dtype=np.dtype([("wavelength", float), ("weight", float)]))
        for name in data.dtype.names:  # pyright: ignore[reportOptionalIterable]
            arr = data[name]
            for i, wave in enumerate(self):
                v = getattr(wave, name)
                if name == "wavelength":
                    v = v.value.to(units).m
                arr[i] = v

        return data

    def find(self, predicate: Callable[[Wavelength], bool]) -> Wavelength | None:
        """Find the first wavelength for which the unary ``predicate`` returns true.

        This is functionally equivalent to:

        .. code:: python

            waves = opsys.system_data.wavelengths
            wavelength = next((wave for wave in waves if predicate(wave)), None)

        Parameters
        ----------
        predicate : Callable[[:class:`.Wavelength`], bool]
            A unary predicate, taking a single :class:`.Wavelength` instance and returning
            a bool value.

        Returns
        -------
        wave : :class:`.Wavelength` | None
            The wavelength object, or ``None`` if ``predicate`` was false for all wavelengths.
        """
        if not callable(predicate):
            raise TypeError("The predicate must be a unary function taking Wavelength and returning bool")

        return next(filter(predicate, self), None)

    def gauss_quad(
        self,
        min_wave: ConvertableToRealScalarQuantityTy,
        max_wave: ConvertableToRealScalarQuantityTy,
        num_steps: Literal[2, 4, 6, 8, 10, 12] = 6,
    ) -> bool:
        """Generate a new set of wavelengths based on a Gaussian Quadrature method.

        Parameters
        ----------
        min_wave : :class:`pint.Quantity` | float | int | str
            Starting wavelength.

            If a value is specified without units, it is assumed to be in :attr:`.SystemWavelengths.units`.

        max_wave : :class:`pint.Quantity` | float | int | str
            Ending wavelength.

            If a value is specified without units, it is assumed to be in :attr:`.SystemWavelengths.units`.

        num_steps : int
            Total number of wavelengths, must be one of: (2, 4, 6, 8, 10, 12).

            Default: 6

        Returns
        -------
        flag : bool
            True if successful, false otherwise.
        """
        min_wave = float(to_quantity(min_wave, self.units).m)
        max_wave = float(to_quantity(max_wave, self.units).m)

        if max_wave <= min_wave:
            raise ValueError(f"max_wave argument must be greater than min_wave argument")

        valid_steps = (2, 4, 6, 8, 10, 12)
        if num_steps not in valid_steps:
            raise ValueError(f"num_steps argument must be one of: {valid_steps}")

        self._waves.clear()
        steps = get_zosapi_symbol(f"SystemData.QuadratureSteps.S{num_steps}")
        success = bool(self.TheWavelengths.GaussianQuadrature(min_wave, max_wave, steps))
        if success:
            opsys = get_owning_opsys(self)
            self._refresh_container()
            logger.info(
                "Any previous Wavelength references have been invalidated for system '%s'",
                opsys.name,
            )
            logger.info(
                "New wavelengths in system '%s':\n\n%s",
                opsys.name,
                "\n\n".join(str(wav) for wav in self),
            )

        return success

    def get(self, key: str | int | Callable[[Wavelength], bool]) -> Wavelength | None:
        """Get a wavelength by its alias, number, or by a unary predicate.

        This is an alternative to using the ``[]`` operator, where (like a dict) this method
        returns ``None`` if ``key`` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[:class:`.Wavelength`], bool]
            The alias name, wavelength number, or a unary predicate. If the latter is used, the
            function call is equivalent to :meth:`.SystemFields.find`.

        Returns
        -------
        wave : :class:`.Wavelength` | None
            The wavelength object, or ``None`` if ``key`` was invalid.
        """
        if callable(key):
            return self.find(key)
        try:
            return self[key]
        except:
            return None

    def remove(self, wavelength: Wavelength | str | int) -> WavelengthData:
        """Remove a wavelength from the system data.

        Parameters
        ----------
        wavelength : :class:`.Wavelength` | str | int
            The wavelength, wavelength name, or number of the wavelength, to remove.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.minimum``)
                - a string representing the wavelength name (for example, "custom wave name")
                - an integer wavelength number (1-based indexing)

        Returns
        -------
        data : :class:`.WavelengthData`
            A copy of the data associated with the removed wavelength.
        """
        # TODO (sjr) Might need to check if the wavelength to be removed is primary?
        if self.num == 1:
            raise RuntimeError("Only one wavelength is present, it cannot be removed!")

        if isinstance(wavelength, Wavelength):
            wavelength = wavelength.number
        else:
            wavelength = self[wavelength].number

        index = self._check_index(wavelength)
        data = self._waves[index].getdata()

        opsys = get_owning_opsys(self)
        if not self.TheWavelengths.RemoveWavelength(wavelength):
            raise RuntimeError(f"Failed to remove wavelength number {wavelength} from system '{opsys.name}'")

        logger.info(
            "Removed wavelength number %d (%s) from system '%s'",
            wavelength,
            data.description,
            opsys.name,
        )
        return self._remove_wave(wavelength, data)

    def select_preset(self, preset: _TY_WAVE_PRESETS) -> bool:
        """Replace all system wavelengths with a preset definition.

        Parameters
        ----------
        preset : str
            The preset to apply to the system wavelengths.

            Can be one of the following preset names:
                - FdC_Visible
                - Photopic_Bright
                - Scotopic_Dark
                - HeNe_0p6328
                - HeNe_0p5438
                - Argon_0p4880
                - Argon_0p5145
                - NDYAG_1p0641
                - NDGlass_1p054
                - CO2_10p60
                - CrLiSAF_0p840
                - TiAl203_0p760
                - Ruby_0p6943
                - HeCadmium_0p4416
                - HeCadmium_0p3536
                - HeCadmium_0p3250
                - t_1p014
                - r_0p707
                - C_0p656
                - d_0p587
                - F_0p486
                - g_0p436
                - i_0p365
                - Fp_0p365
                - e_0p54607
                - Cp_0p6438469
                - FpeCp_Visible
                - THz_193p10

        Returns
        -------
        success : bool
            True if the preset was successfully applied, False otherwise.
        """
        if preset not in _TY_WAVE_PRESETS.__args__:
            raise ValueError(f"Expected preset to be one of: {_TY_WAVE_PRESETS.__args__}")

        preset = get_zosapi_symbol(f"SystemData.WavelengthPreset.{preset}")
        success = bool(self.TheWavelengths.SelectWavelengthPreset(preset))
        if success:
            opsys = get_owning_opsys(self)
            self._refresh_container()
            logger.info(
                "Any previous Wavelength references have been invalidated for system '%s'",
                opsys.name,
            )
            logger.info(
                "New wavelengths in system '%s':\n\n%s",
                opsys.name,
                "\n\n".join(str(wav) for wav in self),
            )

        return success
