"""System wavelength data classes."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
import numbers
from typing import Literal
import warnings
import weakref

import numpy as np

from .. import Quantity, Unit
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.data import BaseFrozenData
from ..utilities.misc import PrintableBase, get_key
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import indent
from ..utilities.units import to_quantity

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WavelengthData(BaseFrozenData):
    """Frozen data associated with a system :class:`.Wavelength` object."""

    name: str
    number: int
    wavelength: Quantity
    weight: float

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "name": "Name",
        "number": "Number",
        "wavelength": "Wavelength",
        "weight": "Weight",
    }

    @property
    def description(self) -> str:
        """A brief description of the wavelength data."""
        return f"'{self.name}': " + self.format_value("wavelength", spec=".3f")


class Wavelength(PrintableBase):
    """A wrapped system explorer wavelength instance."""

    def __init__(self, TheWavelength, owner):
        """Construct from underlying `IWavelength` object."""
        self.__TheWavelength = TheWavelength
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the wavelength data."""
        special = ""
        if self.is_primary:
            special = ", PRIMARY"
        elif not self.is_active:
            special = ", INACTIVE"

        return f"Wavelength {self.number}{special}:\n" + indent(self.getdata())

    @property
    def description(self) -> str:
        """A brief description of the wavelength object."""
        return f"Wavelength {self.number}, " + self.getdata().description

    @property
    def is_active(self) -> bool:
        """Whether the wavelength is currently enabled."""
        return bool(self.TheWavelength.IsActive)

    @property
    def is_primary(self) -> bool:
        """Whether this is the primary wavelength."""
        return bool(self.TheWavelength.IsPrimary)

    @property
    def name(self) -> str:
        """Name of the wavelength object."""
        return (
            get_key(self.owner._aliases, lambda wav: wav is self or wav.number == self.number)
            or f"W{self.number}"
        )

    @property
    def number(self) -> int:
        """Number of the wavelength in the system explorer."""
        return int(self.TheWavelength.WavelengthNumber)

    @property
    @raise_if_owner_destroyed("system wavelength data", "wavelength")
    def owner(self):
        """The :class:`.SystemWavelengths` instance which owns this wavelength."""
        return self.__owner()

    @property
    def value(self) -> Quantity:
        """Value of the wavelength."""
        return to_quantity(float(self.TheWavelength.Wavelength), self.owner.units)

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheWavelength.Wavelength = float(to_quantity(value, self.owner.units).m)

    @property
    def weight(self) -> float:
        """Weight value associated with the wavelength."""
        return float(self.TheWavelength.Weight)

    @weight.setter
    def weight(self, value: float):
        self.TheWavelength.Weight = float(value)

    @property
    @raise_if_disconnected
    def TheWavelength(self):
        """The underlying wavelength object.

        Type: ``ZOSAPI.SystemData.IWavelength``
        """
        return self.__TheWavelength

    def make_primary(self) -> bool:
        """Set this wavelength as the primary one."""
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

    def getdata(self) -> WavelengthData:
        """Retrieve a frozen data object of the current wavelength state.

        Returns
        -------
        data : :class:`.WavelengthData`
            A dataclass object containing the current wavelength data.
        """
        return WavelengthData(self.name, self.number, self.value, self.weight)


class SystemWavelengths(PrintableBase):
    """A wrapper around the system explorer wavelengths data."""

    __reserved_wave_names = ("all", "primary")

    def __init__(self, TheWavelengths, owner):
        """Construct the system wavelengths wrapper."""
        self.__TheWavelengths = TheWavelengths
        self._aliases: dict[str, Wavelength] = {}

        self.__owner = weakref.ref(owner)

    def __getitem__(self, key: str | int) -> Wavelength:
        """Access a wavelength by its number, or aliased name."""
        if isinstance(key, str):
            if key.casefold() == "primary":
                return self.primary

            return self._aliases[key]

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        if key < 1 or key > self.num:
            raise ValueError(f"Index {key} is not in wavlength range [1, {self.num}]")

        return Wavelength(self.TheWavelengths.GetWavelength(key), self)

    def __iter__(self):
        """Enable iterable support via a generator over all wavelengths."""
        for i in range(1, self.num + 1):
            yield self[i]

    def __len__(self) -> int:
        """Get the number of wavelengths."""
        return self.num

    def __str__(self) -> str:
        """Make a string representation of all the wavelength data."""
        s = f"Wavelength data, {self.num} wavelengths"
        for wave in self:
            s += "\n\n"
            # Check if this wavelength has an alias name...
            if alias := get_key(self._aliases, lambda w: w.number == wave.number):
                # ... and prepend it in ["<alias>"] format if so
                s += f'["{alias}"] '
            s += str(wave)
        return s

    def _ipython_key_completions_(self):
        return tuple(self._aliases.keys()) + ("primary",)

    @property
    def aliases(self):
        """Get a dict mapping wavelength aliases to their :class:`.Wavelength` objects."""
        return self._aliases.copy()

    @property
    def maximum(self) -> Wavelength:
        """Get the wavelength object with the maximum wavelength value."""
        return max(self, key=lambda x: x.value)

    @property
    def minimum(self) -> Wavelength:
        """Get the wavelength object with the minimum wavelength value."""
        return min(self, key=lambda x: x.value)

    @property
    def num(self) -> int:
        """Get the number of wavelengths currently defined in the system."""
        return int(self.TheWavelengths.NumberOfWavelengths)

    @property
    @raise_if_owner_destroyed("system data", "wavelength data")
    def owner(self):
        """The :class:`.SystemData` instance which owns these wavelength data."""
        return self.__owner()

    @property
    def primary(self) -> Wavelength:
        """Get the primary wavelength."""
        return next((wave for wave in self if wave.is_primary))

    @property
    def units(self) -> Unit:
        """The units of the wavelengths."""
        return Unit("um")

    @property
    @raise_if_disconnected
    def TheWavelengths(self):
        """A reference to the underlying `IWavelengths` object.

        Type: ``ZOSAPI.SystemData.IWavelengths``
        """
        return self.__TheWavelengths

    def add(
        self, wavelength: float | Quantity | str, weight: float = 1.0, key: str = None
    ) -> Wavelength:
        """Append a new wavelength to the system data.

        Parameters
        ----------
        wavelength : float | :class:`pint.Quantity` | str
            The wavelength value.

        weight : float
            Optional weight.

            Default: 1.0

        key : str
            Optional alias / key to assign to the wavelength.

            Default: None

        Returns
        -------
        wave : :class:`.Wavelength`
            The wavelength which was added.
        """
        wavelength = to_quantity(wavelength, self.units).m

        if TheWave := self.TheWavelengths.AddWavelength(wavelength, weight):
            wave = Wavelength(TheWave, self)
            if key:
                self.alias(key, wave)

            logger.info(
                "Added a new wavelength to system '%s'. Wavelength info: %s",
                get_owning_opsys(self).name,
                wave,
            )
            return wave

        raise RuntimeError(
            f"Could not add another wavelength to system '{get_owning_opsys(self).name}', "
            f"maximum supported number ({self.num}) reached."
        )

    def alias(self, key: str, wavelength: Wavelength | int):
        """Set an alias / key for the specified wavelength.

        This method enables convenient access to any wavelength via a dict-like
        interface to this class.

        Parameters
        ----------
        key : str
            Alias name to use as a key for looking up the wavelength.

        wavelength : :class:`.Wavelength` | int
            The wavelength, or number of the wavelength, to associate with the key.
        """
        if key.casefold() in self.__reserved_wave_names:
            raise ValueError(
                "Cannot use any of the following reserved names for wavelength "
                f"aliases: {', '.join(self.__reserved_wave_names)}"
            )

        if isinstance(wavelength, numbers.Integral):
            if wavelength < 1 or wavelength > self.num:
                raise ValueError(f"Wavelength number {wavelength} is not in range [1, {self.num}]")

            wavelength = self[wavelength]

        if wave := self._aliases.get(key):
            warnings.warn(
                f"Key '{key}' currently aliases wavelength number {wave.number}, "
                f"replacing this with wavelength number {wavelength.number}."
            )

        logger.info(
            "Wavelength number %d can now be aliased with: '%s' in data of system '%s'",
            wavelength.number,
            key,
            get_owning_opsys(self).name,
        )
        self._aliases[key] = wavelength

    def asarray(self, units: str | Unit = None, exclude_inactive: bool = False):
        """Make a structured array of all wavelength values with their weights.

        Parameters
        ----------
        units : str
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
        data = np.zeros(n_active, dtype=np.dtype([("value", float), ("weight", float)]))
        for name in data.dtype.names:
            arr = data[name]
            for i, wave in enumerate(self):
                v = getattr(wave, name)
                if name == "value":
                    v = v.to(units).m
                arr[i] = v

        return data

    def clear_aliases(self):
        """Remove all wavelength aliases."""
        self._aliases.clear()

    def find(self, predicate: Callable[[Wavelength], bool]) -> Wavelength | None:
        """Find the first wavelength for which the unary `predicate` returns true.

        This is functionally equivalent to:

        .. code:: python

            waves = opsys.system_data.wavelengths
            wavelength = next((wave for wave in waves if predicate(wave)), None)

        Parameters
        ----------
        predicate : Callable[[Wavelength], bool]
            A unary predicate, taking a single :class:`.Wavelength` instance and returning
            a bool value.

        Returns
        -------
        wave : :class:`.Wavelength`
            The wavelength object, or ``None`` if `predicate` was false for all wavelengths.
        """
        if not callable(predicate):
            raise TypeError(
                "The predicate must be a unary function taking Wavelength and returning bool"
            )

        return next(filter(predicate, self), None)

    def gauss_quad(
        self,
        min_wave: float | Quantity | str,
        max_wave: float | Quantity | str,
        num_steps: Literal[2, 4, 6, 8, 10, 12] = 6,
    ) -> bool:
        """Generate a new set of wavelengths based on a Gaussian Quadrature method.

        Parameters
        ----------
        min_wave : float | :class:`pint.Quantity` | str
            Starting wavelength.

        max_wave : float | :class:`pint.Quantity` | str
            Ending wavelength.

        num_steps : int
            Total number of wavelengths, must be one of: (2, 4, 6, 8, 10, 12).

            Default: 6

        Returns
        -------
        flag : bool
            True if successful, false otherwise.
        """
        from .. import _SESSION

        min_wave = to_quantity(min_wave, self.units).m
        max_wave = to_quantity(max_wave, self.units).m

        if max_wave <= min_wave:
            raise ValueError(f"max_wave argument must be greater than min_wave argument")

        valid_steps = (2, 4, 6, 8, 10, 12)
        if num_steps not in valid_steps:
            raise ValueError(f"num_steps argument must be one of: {valid_steps}")

        self._aliases.clear()
        steps = getattr(_SESSION.ZOSAPI.SystemData.QuadratureSteps, f"S{num_steps}")
        return bool(self.TheWavelengths.GaussianQuadrature(min_wave, max_wave, steps))

    def get(self, key: str | int | Callable[[Wavelength], bool]) -> Wavelength | None:
        """Get a wavelength by its alias, number, or by a unary predicate.

        This is an alternative to using the ``[]`` operator, where (like a dict) this method
        will return ``None`` if `key` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[Wavelength], bool]
            The alias name, wavelength number, or a unary predicate. If the latter is used, the
            function call will be equivalent to :meth:`.SystemFields.find`.

        Returns
        -------
        wave : :class:`.Wavelength`
            The wavelength object, or ``None`` if `key` was invalid.
        """
        if callable(key):
            return self.find(key)
        try:
            return self[key]
        except:
            return None

    def remove(self, wavelength: Wavelength | int) -> tuple[Quantity, float]:
        """Remove a wavelength from the system data.

        Parameters
        ----------
        wavelength : :class:`.Wavelength` | int
            The wavelength, or number of the wavelength, to remove.

        Returns
        -------
        data : tuple[:class:`pint.Quantity`, float]
            The wavelength and weight values of the removed wavelength.
        """
        # TODO (sjr) Might need to check if the wavelength to be removed is primary?
        if self.num < 2:
            raise RuntimeError("Only one wavelength is present, it cannot be removed!")

        if isinstance(wavelength, Wavelength):
            wavelength = wavelength.number

        if wavelength < 1 or wavelength > self.num:
            raise ValueError(f"Wavelength number {wavelength} is not in range [1, {self.num}]")

        for k, _ in filter(lambda x: x[1].number == wavelength, self._aliases.items()):
            self._aliases.pop(k)

        wave = self[wavelength]
        value, weight = wave.value, wave.weight
        self.TheWavelengths.RemoveWavelength(wavelength)
        return value, weight

    # TODO (sjr) Might be worth making a Pythonic enum for the WavelengthPreset and allowing that here too
    def select_preset(self, preset: str) -> bool:
        """Replace all system wavelengths with a preset definition."""
        from .. import _SESSION

        preset = getattr(_SESSION.ZOSAPI.SystemData.WavelengthPreset, preset)
        self._aliases.clear()
        # TODO (sjr) Opportunities for improvement here, e.g., set aliases automatically
        #            based on which preset was selected.
        return bool(self.TheWavelengths.SelectWavelengthPreset(preset))
