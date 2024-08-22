from collections.abc import Callable
from dataclasses import dataclass
import numbers
import os
from typing import Any

from .opsys import OpticalSystem, SeqSystem
from .surfaces import Surface
from .sysdata.field import Field
from .sysdata.wavelength import Wavelength
from .utilities.refs import get_owning_opsys
from .utilities.units import lens_quantity


@dataclass(frozen=True)
class _SettingInfo:
    """Meta-data and validation / conversion functions for underlying setting."""

    name: str  # Name of the setting in the ZOS-API
    validator: Callable[[Any, OpticalSystem, Any], Any] = None
    converter: Callable[[Any, OpticalSystem, Any], Any] = None
    linked_flag: str = None  # Name of a flag-like setting this links to


class _SurfaceSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for surface setting."""

    def __init__(self, name: str, linked_flag: str = None):
        super().__init__(name=name, validator=self._validate_surf, linked_flag=linked_flag)

    @staticmethod
    def _validate_surf(surf, opsys_, *_):
        opsys: SeqSystem = opsys_
        if isinstance(surf, (str, numbers.Integral)):
            return opsys[surf]
        if isinstance(surf, Surface):
            if get_owning_opsys(surf) is not opsys:
                raise ValueError(
                    f"Surface {surf} is associated with a different optical "
                    "system than the task!"
                )
            return surf

        raise TypeError(f"Invalid type ({type(surf)}) for surf argument.")


class _FieldSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for field setting."""

    def __init__(self, name: str, linked_flag: str = None):
        super().__init__(name=name, validator=self._validate_field, linked_flag=linked_flag)

    @staticmethod
    def _validate_field(field, opsys_, *_):
        opsys: SeqSystem = opsys_
        if isinstance(field, (str, numbers.Integral)):
            if isinstance(field, str) and field.casefold() == "all":
                return field
            return opsys.system_data.fields[field]
        if isinstance(field, Field):
            if get_owning_opsys(field) is not opsys:
                raise ValueError(
                    f"Field {field} is associated with a different optical " "system than the task!"
                )
            return field

        raise TypeError(f"Invalid type ({type(field)}) for field argument.")


class _WavelengthSettingInfo(_SettingInfo):
    """Meta-data and validation / conversion functions for wavelength setting."""

    def __init__(self, name: str, linked_flag: str = None):
        super().__init__(name=name, validator=self._validate_wave, linked_flag=linked_flag)

    @staticmethod
    def _validate_wave(wave, opsys_, *_):
        opsys: SeqSystem = opsys_
        if isinstance(wave, (str, numbers.Integral)):
            if isinstance(wave, str) and wave.casefold() == "all":
                return wave
            return opsys.system_data.wavelengths[wave]
        if isinstance(wave, Wavelength):
            if get_owning_opsys(wave) is not opsys:
                raise ValueError(
                    f"Wavelength {wave} is associated with a different optical "
                    "system than the task!"
                )
            return wave

        raise TypeError(f"Invalid type ({type(wave)}) for wave argument.")


_SURF_SETTING_INFO = _SurfaceSettingInfo("Surface")
_FIELD_SETTING_INFO = _FieldSettingInfo("Field")
_WAVE_SETTING_INFO = _WavelengthSettingInfo("Wavelength")


def _validate_lensquantity(value, opsys, *_):
    return lens_quantity(value, opsys).m


def _convert_lensquantity(value, opsys, *_):
    return lens_quantity(value, opsys)


def _validate_num_cores(value, *_):
    if isinstance(value, str) and value.casefold() == "auto":
        return os.cpu_count()

    if not isinstance(value, numbers.Integral) or value <= 0:
        raise ValueError(
            f"Invalid value ({value}) for num_cores, must be either 'auto' "
            "or a positive integer."
        )
    return value
