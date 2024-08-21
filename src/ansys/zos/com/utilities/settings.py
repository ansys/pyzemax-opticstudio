"""Utility functions for generating settings data for analyses and tools."""

import numbers
import os

from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from .misc import is_iterable
from .refs import get_owning_opsys
from .units import lens_quantity


def _generate_settings(**kwargs) -> dict[str]:
    """Construct a dict of settings, populated only if values are not None."""
    d = {}
    for k, v in kwargs.items():
        if v is None:
            continue

        if is_iterable(v):
            if len(v) != 2:
                raise ValueError()

            value, validator = v
            if not callable(validator):
                raise TypeError()

            if value is None:
                continue

            value = validator(value)
            if value is not None:
                d[k] = value
        else:
            d[k] = v

    return d


def _validate_surf(surf, opsys_, *_):
    from ..opsys.seq import SeqSystem

    opsys: SeqSystem = opsys_
    if isinstance(surf, (str, numbers.Integral)):
        return opsys[surf]
    if isinstance(surf, Surface):
        if get_owning_opsys(surf) is not opsys:
            raise ValueError(
                f"Surface {surf} is associated with a different optical " "system than the task!"
            )
        return surf

    raise TypeError(f"Invalid type ({type(surf)}) for surf argument.")


def _validate_field(field, opsys_, *_):
    from ..opsys.seq import SeqSystem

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


def _validate_wave(wave, opsys_, *_):
    from ..opsys.seq import SeqSystem

    opsys: SeqSystem = opsys_
    if isinstance(wave, (str, numbers.Integral)):
        if isinstance(wave, str) and wave.casefold() == "all":
            return wave
        return opsys.system_data.wavelengths[wave]
    if isinstance(wave, Wavelength):
        if get_owning_opsys(wave) is not opsys:
            raise ValueError(
                f"Wavelength {wave} is associated with a different optical " "system than the task!"
            )
        return wave

    raise TypeError(f"Invalid type ({type(wave)}) for wave argument.")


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
