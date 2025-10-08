"""Spot diagram output classes."""

import math
from typing import Literal

from .... import Quantity, Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.data import derived_frozen_dataclass
from ....utilities.misc import PrintableBase, is_iterable
from ..base import BaseExecMetadata
from .generic import AnalysisOutput


@derived_frozen_dataclass
class StandardSpotExecMetadata(BaseExecMetadata):
    """Standard spot analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]
    refer_to: Literal["chief", "centroid", "middle", "vertex"]
    used_dir_cosines: bool
    used_pol: bool
    spatial_units: Unit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "waves": "Wavelengths",
        "refer_to": "Reference",
        "used_dir_cosines": "Direction Cosines",
        "used_pol": "Polarization",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "refer_to": lambda v: v.capitalize(),
    }


# TODO (sjr) Change this to dataclass inheriting from BaseFrozenData?
class SpotResultInfo(PrintableBase):
    """Information about spot analysis results."""

    def __init__(
        self,
        output: "StandardSpotOutput",
        field_number: int,
        field_name: str,
        field: FieldData,
        wave_number: int,
        wave_name: str,
        wave: WavelengthData,
    ):
        """Construct the info."""
        self.__field = field
        self.__field_name = field_name
        self.__wave = wave
        self.__wave_name = wave_name

        fnum, wnum = field_number, wave_number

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
        return f"""Spot Info for Field '{self.__field_name}', Wave '{self.__wave_name}':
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
    def geo_spot_size(self) -> RealQuantityTy:
        """Radius of the circle, centered at the reference point, which encloses all the rays."""
        return self.__geo_spot_size

    @property
    def rms_spot_size(self) -> RealQuantityTy:
        """The root-mean-square radial size."""
        return self.__rms_spot_size

    @property
    def x_reference(self) -> RealQuantityTy:
        """Reference point x coordinate."""
        return self.__x_ref

    @property
    def y_reference(self) -> RealQuantityTy:
        """Reference point y coordinate."""
        return self.__y_ref


class StandardSpotOutput(AnalysisOutput):
    """Analysis results class for Standard Spot analysis executions."""

    def __init__(self, TheResults, metadata: StandardSpotExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.StandardSpot, metadata, *args, **kwargs)

        self.__spot_info: dict[tuple[str, str], SpotResultInfo] = {}
        for nf, (field, fdata) in enumerate(self.metadata.fields.items()):
            for nw, (wave, wdata) in enumerate(self.metadata.waves.items()):
                self.__spot_info[(field, wave)] = SpotResultInfo(
                    self, nf + 1, field, fdata, nw + 1, wave, wdata
                )

    @property
    def metadata(self) -> StandardSpotExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    def __str__(self) -> str:
        """Make a string representation of the spot result data."""
        return (
            super().__str__()
            + "\n\n"
            + f"Weighted GEO Spot Radius : {self.weighted_geo_spot_size:~P}\n"
            + f"Weighted RMS Spot Radius : {self.weighted_rms_spot_size:~P}\n\n"
            + "\n\n".join((str(info) for info in self.__spot_info.values()))
        )

    def __getitem__(self, key: tuple[Field, Wavelength] | tuple[str, str] | Field | Wavelength):
        """Get spot result info by field and / or wavelength."""
        _make_type_error = lambda: TypeError(
            "Expected key to be a tuple of the (field, wavelength), or the names "
            "of the field, wavelength; or a single field, or single wavelength."
        )

        if is_iterable(key):
            if len(key) != 2:
                raise _make_type_error()

            maybe_field, maybe_wave = key
            if not isinstance(maybe_field, (Field, str)):
                raise _make_type_error()
            if not isinstance(maybe_wave, (Wavelength, str)):
                raise _make_type_error()

            if isinstance(maybe_field, Field):
                field = maybe_field.name
            else:
                field = maybe_field
            if isinstance(maybe_wave, Wavelength):
                wave = maybe_wave.name
            else:
                wave = maybe_wave

            return self.__spot_info[(field, wave)]

        if isinstance(key, (Field, Wavelength)):
            key = key.name
            return tuple(info for k, info in self.__spot_info.items() if key in k)

        raise _make_type_error()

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
    def weighted_geo_spot_size(self) -> RealQuantityTy:
        """The weighted geometric spot size over all fields and wavelengths."""
        weights = 0.0
        geo_spot = Quantity(0.0, self.metadata.spatial_units)
        for field_name, fdata in self.metadata.fields.items():
            for wave_name, wdata in self.metadata.waves.items():
                weight = fdata.weight * wdata.weight
                weights += weight
                spot_size = self.__spot_info[(field_name, wave_name)].geo_spot_size
                geo_spot += weight * spot_size

        if weights == 0.0:
            return Quantity(math.nan, self.metadata.spatial_units)
        return geo_spot / weights

    @property
    def weighted_rms_spot_size(self) -> RealQuantityTy:
        """The weighted RMS spot size over all fields and wavelengths."""
        weights = 0.0
        rms_spot = Quantity(0.0, self.metadata.spatial_units)
        for field_name, fdata in self.metadata.fields.items():
            for wave_name, wdata in self.metadata.waves.items():
                weight = fdata.weight * wdata.weight
                weights += weight
                spot_size = self.__spot_info[(field_name, wave_name)].rms_spot_size
                rms_spot += weight * spot_size

        if weights == 0.0:
            return Quantity(math.nan, self.metadata.spatial_units)
        return rms_spot / weights

    @property
    def TheSpotData(self):
        """The underlying ZOS-API spot data result matrix object.

        Type: ``ZOSAPI.Analysis.Data.IAR_SpotDataResultMatrix``
        """
        if TheResults := self.TheResults:
            return TheResults.SpotData
        return None
