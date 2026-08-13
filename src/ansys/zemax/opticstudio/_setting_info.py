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

from collections.abc import Callable
from dataclasses import dataclass
import numbers
import os
import re
from typing import TYPE_CHECKING, Any, Literal, cast

from .enums.conn import LicenseType
from .exceptions import UnsupportedAttributeError
from .nsc_objects import NscObject
from .opsys import NscSystem, SeqSystem
from .surfaces import Surface
from .sysdata.field import Field
from .sysdata.wavelength import Wavelength
from .utilities.net import get_zosapi_symbol
from .utilities.refs import get_owning_opsys
from .utilities.strings import suggest_matches
from .utilities.units import lens_quantity
from .versioning import AZOSVersion

if TYPE_CHECKING:
    from .task import SettingsView


@dataclass(frozen=True)
class _SettingInfo:
    """Meta-data and validation / conversion functions for underlying setting."""

    name: str  # Name of the setting in the ZOS-API
    needs_special_setter: Literal["Surface", "NscObject", "Detector", "Field", "Wavelength"] | None = None
    validator: Callable[[Any, SeqSystem | NscSystem, "SettingsView"], Any] | None = None
    converter: Callable[[Any, SeqSystem | NscSystem, "SettingsView"], Any] | None = None
    linked_flag: str | None = None  # Name of a flag-like setting this links to
    callback: Callable[[Any, "SettingsView"], bool] | None = None  # Optional callback to run after validation
    min_version: AZOSVersion | None = None  # Minimum version required for this setting
    max_version: AZOSVersion | None = None  # Maximum version required for this setting
    min_license: LicenseType | None = None  # Minimum license required for this setting
    replaced_by: tuple[str, str] | None = None  # Name of the setting that replaces this one, if applicable

    @property
    def is_supported(self) -> bool:
        """Whether this setting is supported in the current environment."""
        from .launcher import get_zos

        zos = get_zos()
        return (
            (self.min_version is None or zos.version >= self.min_version)
            and (self.max_version is None or zos.version <= self.max_version)
            and (self.min_license is None or zos.license_type.is_sufficient_for(self.min_license))
        )

    def raise_if_unsupported(self, name: str):
        if not self.is_supported:
            msg = f"The setting '{name}' (ZOS-API name: '{self.name}') requires: "
            if self.min_version:
                msg += f"{self.min_version}"
                if self.max_version:
                    msg += f" to {self.max_version}"
                else:
                    msg += " or greater"
                if self.min_license:
                    msg += " and "
            elif self.max_version:
                msg += f"{self.max_version} or less"
                if self.min_license:
                    msg += " and "
            if self.min_license:
                msg += f"a {self.min_license.name} license or greater."

            if self.replaced_by:
                rname, rcom_name = self.replaced_by
                msg += f" This setting has been replaced by '{rname}' (ZOS-API name: '{rcom_name}')"
                if self.max_version:
                    msg += f" in versions after {self.max_version}"
            raise UnsupportedAttributeError(msg)


class _SurfaceSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for surface setting."""

    def __init__(self, name: str, linked_flag: str | None = None):
        super().__init__(
            name=name,
            needs_special_setter="Surface",
            validator=self._validate_surf,
            converter=self._convert_surf,
            linked_flag=linked_flag,
        )

    @staticmethod
    def _validate_surf(surf, opsys_, *_) -> Surface:
        opsys: SeqSystem = opsys_
        if isinstance(surf, (str, numbers.Integral)):
            return opsys[surf]  # pyright: ignore[reportArgumentType]
        if isinstance(surf, Surface):
            if get_owning_opsys(surf) is not opsys:
                raise ValueError(f"Surface {surf} is associated with a different optical " "system than the task!")
            return surf

        raise TypeError(f"Invalid type ({type(surf)}) for surf argument.")

    @staticmethod
    def _convert_surf(surf, opsys_, *_):
        opsys: SeqSystem = cast(SeqSystem, opsys_)
        if isinstance(surf, get_zosapi_symbol("Analysis.Settings.IAS_Surface")):
            surf_num = int(surf.GetSurfaceNumber())
        else:
            surf_num = int(surf)

        return opsys[surf_num] if surf_num > 0 else opsys.image_surface


class _NscObjectSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for NSC object setting."""

    def __init__(self, name: str, linked_flag: str | None = None):
        super().__init__(
            name=name,
            needs_special_setter="NscObject",
            validator=self._validate_nsc_object,
            converter=self._convert_nsc_object,
            linked_flag=linked_flag,
        )

    @staticmethod
    def _validate_nsc_object(obj, opsys_, *_) -> NscObject:
        opsys: NscSystem = opsys_
        if isinstance(obj, (str, numbers.Integral)):
            return opsys[obj]  # pyright: ignore[reportArgumentType]
        if isinstance(obj, NscObject):
            if get_owning_opsys(obj) is not opsys:
                raise ValueError(f"NSC object {obj} is associated with a different optical system than the task!")
            return obj

        raise TypeError(f"Invalid type ({type(obj)}) for obj argument.")

    @staticmethod
    def _convert_nsc_object(obj, opsys_, *_):
        opsys: NscSystem = cast(NscSystem, opsys_)
        obj_num = int(obj)

        return opsys[obj_num]


class _NscObjectFaceSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for NSC object face setting."""

    def __init__(self, name: str, linked_flag: str | None = None):
        super().__init__(
            name=name,
            validator=self._validate_nsc_object_face,
            converter=self._convert_nsc_object_face,
            linked_flag=linked_flag,
        )

    @staticmethod
    def _validate_nsc_object_face(obj, _, sview) -> int:
        nsc_obj = getattr(sview, "obj", None)
        if not isinstance(nsc_obj, NscObject):
            return int(obj)  # If no NSC object is set, just return the integer value

        if isinstance(obj, str):
            for i, face in enumerate(nsc_obj.faces):
                if re.search(re.escape(obj), face, re.IGNORECASE):
                    return i

            msg = f"Face '{obj}' not found for NSC object {nsc_obj.description}."
            if close_matches := suggest_matches(obj, nsc_obj.faces):
                msg += " " + close_matches
            msg += "\n\nAvailable faces are: " + "; ".join(nsc_obj.faces)
            raise ValueError(msg)
        if isinstance(obj, numbers.Integral):
            if 0 <= int(obj) < len(nsc_obj.faces):
                return int(obj)
            raise ValueError(
                f"Face index {obj} is out of range ([0, {len(nsc_obj.faces) - 1}]) "
                f"for NSC object {nsc_obj.description}."
            )

        raise TypeError(f"Invalid type ({type(obj)}) for obj argument.")

    @staticmethod
    def _convert_nsc_object_face(face, _, sview) -> str:
        nsc_obj = getattr(sview, "obj", None)
        if not isinstance(nsc_obj, NscObject):
            return str(face)  # If no NSC object is set, just return the string value

        return nsc_obj.faces[int(face)] if 0 <= int(face) < len(nsc_obj.faces) else str(face)


class _FieldSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for field setting."""

    def __init__(self, name: str, linked_flag: str | None = None, allow_all: bool = True):
        super().__init__(
            name=name,
            needs_special_setter="Field",
            validator=self._validate_field,
            converter=self._convert_field,
            linked_flag=linked_flag,
        )
        self.__allow_all = allow_all

    def _validate_field(self, field, opsys_, *_):
        opsys: SeqSystem = cast(SeqSystem, opsys_)
        if isinstance(field, (str, numbers.Integral)):
            if isinstance(field, str) and field.casefold() == "all":
                if not self.__allow_all:
                    raise ValueError("Only a single field can be specified, 'all' is not allowed here.")
                return field
            return opsys.system_data.fields[field]  # pyright: ignore[reportArgumentType]
        if isinstance(field, Field):
            if get_owning_opsys(field) is not opsys:
                raise ValueError(f"Field {field} is associated with a different optical " "system than the task!")
            return field

        raise TypeError(f"Invalid type ({type(field)}) for field argument.")

    @staticmethod
    def _convert_field(field, opsys_, *_):
        opsys: SeqSystem = cast(SeqSystem, opsys_)
        if isinstance(field, get_zosapi_symbol("Analysis.Settings.IAS_Field")):
            return opsys.get_field(field.GetFieldNumber()) or "all"
        return opsys.get_field(int(field)) if int(field) > 0 else "all"


class _WavelengthSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for wavelength setting."""

    def __init__(self, name: str, linked_flag: str | None = None, allow_all: bool = True):
        super().__init__(
            name=name,
            needs_special_setter="Wavelength",
            validator=self._validate_wave,
            converter=self._convert_wave,
            linked_flag=linked_flag,
        )
        self.__allow_all = allow_all

    def _validate_wave(self, wave, opsys_, *_):
        opsys: SeqSystem = cast(SeqSystem, opsys_)
        if isinstance(wave, (str, numbers.Integral)):
            if isinstance(wave, str) and wave.casefold() == "all":
                if not self.__allow_all:
                    raise ValueError("Only a single wavelength can be specified, 'all' is not allowed here.")
                return "all"
            return opsys.system_data.wavelengths[wave]  # pyright: ignore[reportArgumentType]
        if isinstance(wave, Wavelength):
            if get_owning_opsys(wave) is not opsys:
                raise ValueError(f"Wavelength {wave} is associated with a different optical " "system than the task!")
            return wave

        raise TypeError(f"Invalid type ({type(wave)}) for wave argument.")

    @staticmethod
    def _convert_wave(wave, opsys_, *_):
        opsys: SeqSystem = cast(SeqSystem, opsys_)
        if isinstance(wave, get_zosapi_symbol("Analysis.Settings.IAS_Wavelength")):
            return opsys.get_wavelength(wave.GetWavelengthNumber()) or "all"
        return opsys.get_wavelength(int(wave)) if int(wave) > 0 else "all"


_SURF_SETTING_INFO = _SurfaceSettingInfo("Surface")
_FIELD_SETTING_INFO = _FieldSettingInfo("Field")
_WAVE_SETTING_INFO = _WavelengthSettingInfo("Wavelength")


def _validate_lensquantity(value, opsys, *_):
    return lens_quantity(value, opsys).m


def _convert_lensquantity(value, opsys, *_):
    return lens_quantity(value, opsys)


def _validate_natural_number(value, *_):
    if not isinstance(value, numbers.Integral) or value <= 0:
        raise ValueError(f"Invalid value ({value}) for setting, must be a positive integer.")
    return value


def _validate_num_cores(value, *_):
    if isinstance(value, str) and value.casefold() == "auto":
        return os.cpu_count()

    if not isinstance(value, numbers.Integral) or value <= 0:
        raise ValueError(f"Invalid value ({value}) for num_cores, must be either 'auto' " "or a positive integer.")
    return value
