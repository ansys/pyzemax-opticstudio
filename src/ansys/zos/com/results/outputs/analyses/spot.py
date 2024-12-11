"""Spot diagram output classes."""

from dataclasses import dataclass

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field
from ....sysdata.wavelength import Wavelength
from ....utilities.misc import PrintableBase, is_iterable
from .generic import AnalysisOutput


@dataclass(frozen=True)
class _StandardSpotExecMetadata:
    surf_name: str
    fields: tuple[Field]
    waves: tuple[Wavelength]
    refer_to: str
    used_dir_cosines: bool
    used_pol: bool
    spatial_units: Unit


class SpotResultInfo(PrintableBase):
    """Information about spot analysis results."""

    def __init__(self, output: "StandardSpotOutput", field: Field, wave: Wavelength):
        """Construct the info."""
        self.__field = field
        self.__field_name = self.field.name
        self.__wave = wave
        self.__wave_name = self.wavelength.name

        fnum, wnum = self.field.number, self.wavelength.number

        self.__geo_spot_size = Quantity(
            output.TheSpotData.GetGeoSpotSizeFor(fnum, wnum),
            output._metadata.spatial_units,
        )
        self.__rms_spot_size = Quantity(
            output.TheSpotData.GetRMSSpotSizeFor(fnum, wnum),
            output._metadata.spatial_units,
        )

        self.__x_ref = Quantity(
            output.TheSpotData.GetReferenceCoordinate_X_For(fnum, wnum),
            output._metadata.spatial_units,
        )
        self.__y_ref = Quantity(
            output.TheSpotData.GetReferenceCoordinate_Y_For(fnum, wnum),
            output._metadata.spatial_units,
        )

    def __str__(self) -> str:
        """Make a string representation of the spot data."""
        return f"""Spot Info for Field '{self.__field_name}', Wave '{self.__wave_name}':
    GEO Spot Radius : {self.__geo_spot_size:~P}
    RMS Spot Radius : {self.__rms_spot_size:~P}
    Reference X     : {self.__x_ref:~P}
    Reference Y     : {self.__y_ref:~P}"""

    @property
    def field(self) -> Field:
        """The field corresponding to these data."""
        return self.__field

    @property
    def wavelength(self) -> Wavelength:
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


class StandardSpotOutput(AnalysisOutput, PrintableBase):
    """Analysis results class for Standard Spot analysis executions."""

    def __init__(
        self, TheResults, metadata: _StandardSpotExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.StandardSpot, key=key, label=label)
        self._metadata = metadata

        self.__spot_info: dict[tuple[str, str], SpotResultInfo] = {}
        for field in self._metadata.fields:
            for wave in self._metadata.waves:
                self.__spot_info[(field.name, wave.name)] = SpotResultInfo(self, field, wave)

    def __str__(self) -> str:
        """Make a string representation of the spot result data."""
        return "\n\n".join((str(info) for info in self.__spot_info.values()))

    def __getitem__(self, key: tuple[Field, Wavelength] | tuple[str, str] | Field | Wavelength):
        """Get spot result info by field and / or wavelength."""
        if is_iterable(key):
            if len(key) != 2:
                raise ValueError()

            maybe_field, maybe_wave = key
            if not isinstance(maybe_field, (Field, str)):
                raise TypeError()
            if not isinstance(maybe_wave, (Wavelength, str)):
                raise TypeError()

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

        raise TypeError(
            "Expected key to be a tuple of Field, Wavelength objects; a tuple of two "
            "strings corresponding to the field, wave names; a single Field object; or "
            "a single Wavelength object."
        )

    @property
    def description(self) -> str:
        """A brief description of the standard spot output."""
        nfields, nwaves = len(self._metadata.fields), len(self._metadata.waves)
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
