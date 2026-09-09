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
from typing import TYPE_CHECKING, Any, Literal, Sequence, cast

from .enums.conn import LicenseType
from .exceptions import UnsupportedAttributeError
from .nsc_objects import NscObject, NscObjectFace
from .opsys import NscSystem, SeqSystem
from .opsys.nsc import NscSequence, NscSequenceGroup
from .surfaces import Surface
from .sysdata.field import Field
from .sysdata.wavelength import Wavelength
from .utilities.net import get_zosapi_symbol
from .utilities.refs import get_owning_opsys
from .utilities.units import lens_quantity
from .versioning import AZOSVersion

if TYPE_CHECKING:
    from .task import SettingsView

_TY_SPECIAL_SETTER = Literal[
    "Surface", "NscObject", "NscObjectFace", "NscSequenceGroup", "NscSequence", "Detector", "Field", "Wavelength"
]


@dataclass(frozen=True)
class _SettingInfo:
    """Meta-data and validation / conversion functions for underlying setting."""

    name: str  # Name of the setting in the ZOS-API
    needs_special_setter: _TY_SPECIAL_SETTER | None = None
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


class _BaseNscObjectSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for NSC object setting."""

    def __init__(
        self, name: str, needs_special_setter: Literal["NscObject", "Detector"], linked_flag: str | None = None
    ):
        super().__init__(
            name=name,
            needs_special_setter=needs_special_setter,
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
                raise ValueError(
                    f"NSC object, {obj.description}, is associated with a different optical system than the task!"
                )
            return obj

        raise TypeError(f"Invalid type ({type(obj)}) for obj argument.")

    @staticmethod
    def _convert_nsc_object(obj, opsys_, *_):
        opsys: NscSystem = cast(NscSystem, opsys_)
        obj_num = int(obj)

        return opsys[obj_num]


class _NscObjectSettingInfo(_BaseNscObjectSettingInfo):
    """Meta-data and validation / conversion functions for NSC object setting."""

    def __init__(self, name: str, linked_flag: str | None = None):
        super().__init__(
            name=name,
            needs_special_setter="NscObject",
            linked_flag=linked_flag,
        )


class _NscDetectorSettingInfo(_BaseNscObjectSettingInfo):
    """Meta-data and validation / conversion functions for NSC detector setting."""

    def __init__(self, name: str, linked_flag: str | None = None):
        super().__init__(
            name=name,
            needs_special_setter="Detector",
            linked_flag=linked_flag,
        )

    @staticmethod
    def _validate_nsc_object(obj, opsys_, *_) -> NscObject:
        nsc_obj = _BaseNscObjectSettingInfo._validate_nsc_object(obj, opsys_)
        if not nsc_obj.is_detector:
            raise ValueError(f"NSC object, {nsc_obj.description}, is not a detector!")
        return nsc_obj

    @staticmethod
    def _convert_nsc_object(obj, opsys_, *_):
        opsys: NscSystem = cast(NscSystem, opsys_)
        if isinstance(obj, get_zosapi_symbol("Analysis.Settings.IAS_Detector")):
            obj_num = int(obj.GetDetectorNumber())
        else:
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
            if isinstance(obj, NscObjectFace):
                return obj.face_number
            return int(obj)  # If no NSC object is set, just return the integer value

        try:
            return nsc_obj.faces.index(obj)
        except KeyError as ex:
            raise ValueError(ex.args[0]) from None

    @staticmethod
    def _convert_nsc_object_face(face, _, sview) -> NscObjectFace | str:
        nsc_obj = getattr(sview, "obj", None)
        if not isinstance(nsc_obj, NscObject):
            return str(face)  # If no NSC object is set, just return the string value

        return nsc_obj.faces[int(face)] if 0 <= int(face) < len(nsc_obj.faces) else str(face)


class _NscSurfaceSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for NSC object + face setting."""

    def __init__(self, name: str, linked_flag: str | None = None):
        super().__init__(
            name=name,
            needs_special_setter="NscObjectFace",
            validator=self._validate_nsc_object_face,
            converter=self._convert_nsc_object_face,
            linked_flag=linked_flag,
        )

    @staticmethod
    def _validate_nsc_object_face(obj, opsys_, *_) -> NscObjectFace:
        opsys: NscSystem = opsys_

        if isinstance(obj, NscObjectFace):
            if get_owning_opsys(obj.owner) is not opsys:
                raise ValueError(f"NSC object face {obj} is associated with a different optical system than the task!")
            return obj

        if isinstance(obj, str):
            try:
                obj_num, face_num = map(int, obj.split("."))
            except ValueError:
                raise ValueError(f"Invalid NSC object + face string: '{obj}'")

            return opsys[obj_num].faces[face_num]
        elif isinstance(obj, Sequence):
            try:
                p_obj, p_face = obj
            except ValueError:
                raise ValueError(f"Expected a sequence of length 2 for NSC object + face, got {len(obj)} elements.")

            if isinstance(p_obj, NscObject):
                obj = p_obj
            else:
                obj = opsys[int(p_obj)]

            if isinstance(p_face, NscObjectFace):
                if p_face.owner is not obj:
                    raise ValueError(f"NSC object face {p_face} does not belong to NSC object {obj}.")
                return p_face
            else:
                face_num = int(p_face)

            return obj.faces[face_num]

        raise TypeError(f"Invalid type ({type(obj)}) for NSC object + face argument.")

    @staticmethod
    def _convert_nsc_object_face(face, opsys_, sview) -> NscObjectFace:
        opsys: NscSystem = cast(NscSystem, opsys_)
        if isinstance(face, get_zosapi_symbol("Analysis.Settings.IAS_ObjectFace")):
            index = int(face.GetObjectFaceNumber())
            Settings = sview.owner._TheSettingsInterface
            if hasattr(Settings, "GetObjectAt") and callable(getattr(Settings, "GetObjectAt")):
                nsc_obj_num = Settings.GetObjectAt(index)
            else:
                raise RuntimeError("The ZOS-API does not support the 'GetObjectAt' method for this analysis.")
            if hasattr(Settings, "GetFaceAt") and callable(getattr(Settings, "GetFaceAt")):
                face_num = Settings.GetFaceAt(index)
            else:
                raise RuntimeError("The ZOS-API does not support the 'GetFaceAt' method for this analysis.")

            return opsys[nsc_obj_num].faces[face_num]

        if isinstance(face, Sequence):
            try:
                obj_num, face_num = map(int, face)
            except ValueError:
                raise ValueError(f"Invalid NSC object + face sequence: '{face}'")

            return opsys[obj_num].faces[face_num]

        if isinstance(face, numbers.Integral):
            nsc_obj = getattr(sview, "obj", None)
            if not isinstance(nsc_obj, NscObject):
                Settings = sview.owner._TheSettingsInterface
                if hasattr(Settings, "GetObjectNumber") and callable(getattr(Settings, "GetObjectNumber")):
                    nsc_obj = opsys[int(Settings.GetObjectNumber())]

            assert nsc_obj is not None
            return nsc_obj.faces[int(face)]

        raise RuntimeError("Could not convert NSC object + face value to an NscObjectFace instance.")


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


class _NscSequenceGroupSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for NSC sequence group setting."""

    def __init__(self, name: str, linked_flag: str | None = None, allow_all: bool = True):
        super().__init__(
            name=name,
            needs_special_setter="NscSequenceGroup",
            validator=self._validate_sequence_group,
            converter=self._convert_sequence_group,
            linked_flag=linked_flag,
        )
        self.__allow_all = allow_all

    def _validate_sequence_group(self, group, opsys_, *_):
        opsys: NscSystem = cast(NscSystem, opsys_)
        if isinstance(group, str):
            if group.casefold() == "all":
                if not self.__allow_all:
                    raise ValueError("Only a single sequence group can be specified, 'all' is not allowed here.")
                return group
            return opsys.sequences.get_group(group)
        if isinstance(group, numbers.Integral):
            if int(group) <= 0:
                if not self.__allow_all:
                    raise ValueError("Only a single sequence group can be specified, 'all' is not allowed here.")
                return "all"
            try:
                return opsys.sequences.get_group(opsys.sequences.get_group_name_at(int(group) - 1))
            except IndexError:
                if self.__allow_all and len(opsys.sequences.group_names) == 0:
                    return "all"
                raise
        if isinstance(group, NscSequenceGroup):
            if get_owning_opsys(group) is not opsys:
                raise ValueError(f"Sequence group {group} is associated with a different optical system than the task!")
            return group

        raise TypeError(f"Invalid type ({type(group)}) for sequence group argument.")

    @staticmethod
    def _convert_sequence_group(group, opsys_, sview):
        opsys: NscSystem = cast(NscSystem, opsys_)
        sequences = opsys.sequences
        if isinstance(group, get_zosapi_symbol("Analysis.Settings.IAS_Group")):
            group_num = int(group.GetGroupNumber())
            if group_num > 0:
                Settings = sview.owner._TheSettingsInterface
                if hasattr(Settings, "GetGroupNameAt") and callable(getattr(Settings, "GetGroupNameAt")):
                    group_name = str(Settings.GetGroupNameAt(group_num))
                    return sequences.get_group(group_name) or "all"
                return sequences.get_group(sequences.get_group_name_at(group_num - 1))
            return "all"
        return sequences.get_group(group) or "all"


class _NscSequenceSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for NSC sequence setting."""

    def __init__(self, name: str, linked_flag: str | None = None, allow_all: bool = True):
        super().__init__(
            name=name,
            needs_special_setter="NscSequence",
            validator=self._validate_sequence,
            converter=self._convert_sequence,
            linked_flag=linked_flag,
        )
        self.__allow_all = allow_all

    def _validate_sequence(self, seq, opsys_, *_):
        opsys: NscSystem = cast(NscSystem, opsys_)
        if isinstance(seq, (str, numbers.Integral)):
            if isinstance(seq, str) and seq.casefold() == "all":
                if not self.__allow_all:
                    raise ValueError("Only a single sequence can be specified, 'all' is not allowed here.")
                return seq
            return opsys.sequences[seq]  # type: ignore
        if isinstance(seq, NscSequence):
            if get_owning_opsys(seq) is not opsys:
                raise ValueError(f"Sequence {seq} is associated with a different optical system than the task!")
            return seq

        raise TypeError(f"Invalid type ({type(seq)}) for sequence argument.")

    @staticmethod
    def _convert_sequence(seq, opsys_, sview):
        opsys: NscSystem = cast(NscSystem, opsys_)
        sequences = opsys.sequences
        if isinstance(seq, get_zosapi_symbol("Analysis.Settings.IAS_Sequence")):
            seq_num = int(seq.GetSequenceNumber())
            if seq_num > 0:
                Settings = sview.owner._TheSettingsInterface
                if hasattr(Settings, "GetSequenceNameAt") and callable(getattr(Settings, "GetSequenceNameAt")):
                    seq_name = str(Settings.GetSequenceNameAt(seq_num))
                    return sequences.get(seq_name) or "all"
                return sequences.get(seq_num - 1) or "all"
            return "all"
        return opsys.sequences.get(seq) or "all"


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
