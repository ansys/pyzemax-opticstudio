"""Spot diagram output classes."""

from dataclasses import dataclass
from typing import Literal

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities.misc import PrintableBase, is_iterable
from ..base import BaseExecMetadata
from .generic import AnalysisOutput


@dataclass(frozen=True)
class StandardSpotExecMetadata(BaseExecMetadata):
    """Standard spot analysis execution metadata."""

    surf_name: str
    fields: tuple[FieldData]
    waves: tuple[WavelengthData]
    refer_to: Literal["chief", "centroid", "middle", "vertex"]
    used_dir_cosines: bool
    used_pol: bool
    spatial_units: Unit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_name": "Surface",
        "fields": "Fields",
        "waves": "Wavelengths",
        "refer_to": "Reference",
        "used_dir_cosines": "Direction Cosines",
        "used_pol": "Polarization",
        "spatial_units": "Spatial Units",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "refer_to": lambda v: v.capitalize(),
    }


# TODO (sjr) Change this to dataclass inheriting from BaseFrozenData?
class SpotResultInfo(PrintableBase):
    """Information about spot analysis results."""

    def __init__(self, output: "StandardSpotOutput", field: FieldData, wave: WavelengthData):
        """Construct the info."""
        self.__field = field
        self.__wave = wave

        fnum, wnum = self.field.number, self.wavelength.number

        self.__geo_spot_size = Quantity(
            output.TheSpotData.GetGeoSpotSizeFor(fnum, wnum),
            output.metadata.spatial_units,
        )
        self.__rms_spot_size = Quantity(
            output.TheSpotData.GetRMSSpotSizeFor(fnum, wnum),
            output.metadata.spatial_units,
        )

        self.__x_ref = Quantity(
            output.TheSpotData.GetReferenceCoordinate_X_For(fnum, wnum),
            output.metadata.spatial_units,
        )
        self.__y_ref = Quantity(
            output.TheSpotData.GetReferenceCoordinate_Y_For(fnum, wnum),
            output.metadata.spatial_units,
        )

    def __str__(self) -> str:
        """Make a string representation of the spot data."""
        return f"""Spot Info for Field '{self.field.name}', Wave '{self.wavelength.name}':
    GEO Spot Radius : {self.__geo_spot_size:~P}
    RMS Spot Radius : {self.__rms_spot_size:~P}
    Reference X     : {self.__x_ref:~P}
    Reference Y     : {self.__y_ref:~P}"""

    @property
    def field(self) -> FieldData:
        """The field corresponding to these data."""
        return self.__field

    @property
    def wavelength(self) -> WavelengthData:
        """The wavelength corresponding to these data."""
        return self.__wave

    @property
    def geo_spot_size(self) -> Quantity:
        """Radius of the circle, centered at the reference point, which encloses all the rays."""
        return self.__geo_spot_size

    @property
    def rms_spot_size(self) -> Quantity:
        """The root-mean-square radial size."""
        return self.__rms_spot_size

    @property
    def x_reference(self) -> Quantity:
        """Reference point x coordinate."""
        return self.__x_ref

    @property
    def y_reference(self) -> Quantity:
        """Reference point y coordinate."""
        return self.__y_ref


class StandardSpotOutput(AnalysisOutput):
    """Analysis results class for Standard Spot analysis executions."""

    def __init__(self, TheResults, metadata: StandardSpotExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.StandardSpot, metadata, *args, **kwargs)

        self.__spot_info: dict[tuple[str, str], SpotResultInfo] = {}
        for field in self.metadata.fields:
            for wave in self.metadata.waves:
                self.__spot_info[(field.name, wave.name)] = SpotResultInfo(self, field, wave)

    @property
    def metadata(self) -> StandardSpotExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    def __str__(self) -> str:
        """Make a string representation of the spot result data."""
        return super().__str__() + "\n\n".join((str(info) for info in self.__spot_info.values()))

    def __getitem__(
        self,
        key: tuple[Field | FieldData, Wavelength | WavelengthData]
        | tuple[str, str]
        | Field
        | FieldData
        | Wavelength
        | WavelengthData,
    ):
        """Get spot result info by field and / or wavelength."""
        if is_iterable(key):
            if len(key) != 2:
                raise ValueError()

            maybe_field, maybe_wave = key
            if not isinstance(maybe_field, (Field, FieldData, str)):
                raise TypeError()
            if not isinstance(maybe_wave, (Wavelength, WavelengthData, str)):
                raise TypeError()

            if isinstance(maybe_field, (Field, FieldData)):
                field = maybe_field.name
            else:
                field = maybe_field
            if isinstance(maybe_wave, (Wavelength, WavelengthData)):
                wave = maybe_wave.name
            else:
                wave = maybe_wave

            return self.__spot_info[(field, wave)]

        if isinstance(key, (Field, FieldData, Wavelength, WavelengthData)):
            key = key.name
            return tuple(info for k, info in self.__spot_info.items() if key in k)

        raise TypeError(
            "Expected key to be a tuple of Field, Wavelength objects; a tuple of two "
            "strings corresponding to the field, wave names; a single Field object; or "
            "a single Wavelength object."
        )

    @property
    def description(self) -> str:
        """A brief description of the standard spot output."""
        nfields, nwaves = len(self.metadata.fields), len(self.metadata.waves)
        return f"Standard Spot Info for {nfields} fields, {nwaves} wavelengths"

    @property
    def spot_info(self) -> dict[tuple[str, str], SpotResultInfo]:
        """The spot result information for each computed field and wavelength name pair."""
        return self.__spot_info.copy()

    @property
    def TheSpotData(self):
        """The underlying ZOS-API spot data result matrix object.

        Type: ``ZOSAPI.Analysis.Data.IAR_SpotDataResultMatrix``
        """
        return self.TheResults.SpotData
