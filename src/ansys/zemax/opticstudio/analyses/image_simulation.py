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

"""Image Simulation analysis classes."""

from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile
from typing import Generator, Iterable, Literal, cast
from uuid import uuid4

from .._setting_info import (
    _convert_lensquantity,
    _FieldSettingInfo,
    _SettingInfo,
    _validate_lensquantity,
    _validate_natural_number,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.image_simulation import ImageSimulationExecMetadata, ImageSimulationOutput
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict, has_path
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import quoted, suggest_matches
from ..utilities.units import dimensionless_quantity, to_quantity
from .analysis import Analysis

_TY_SAMPLING = Literal[
    "32x32",
    "64x64",
    "128x128",
    "256x256",
    "512x512",
    "1024x1024",
    "2048x2048",
    "4096x4096",
    "8192x8192",
    "16384x16384",
]
_TY_FLIP = Literal["none", "top_bottom", "left_right", "top_bottom_left_right"]
_TY_IS_SAMPLING = Literal["none", "2x", "4x", "8x", "16x", "32x", "64x"]
_TY_ABERRATIONS = Literal["none", "geometric", "diffraction"]
_TY_REFERENCE = Literal["chief_ray", "vertex", "primary_chief", "centroid"]
_TY_ROTATION = Literal[0, 90, 180, 270]


def _clean_enum_string(value: str) -> str:
    return value.strip().replace("-", "_").replace(" ", "_").casefold()


def _default_image_file_dir(opsys) -> Path:
    from ..launcher import get_zos

    if project_directory := opsys.project_directory:
        return project_directory / "IMAFiles"
    return get_zos().data_dir / "IMAFiles"


def _image_files_directories(opsys) -> list[Path]:
    from ..launcher import get_zos

    directories: list[Path] = []
    if project_directory := opsys.project_directory:
        directories.append(project_directory / "IMAFiles")

    directories.append(get_zos().data_dir / "IMAFiles")

    return [d for d in directories if d.is_dir()]


def _available_image_files(opsys) -> Generator[Path, None, None]:
    for directory in _image_files_directories(opsys):
        for file in directory.iterdir():
            if file.is_file() and file.suffix.casefold() in (".bmp", ".jpg", ".png", ".ima", ".bim"):
                yield file


def _validate_input_file(value, opsys, *_):
    if not has_path(value):
        value = _default_image_file_dir(opsys) / value

    value = Path(value).expanduser().resolve()
    available = list(_available_image_files(opsys))
    if value not in available:
        msg = f"Input image file '{value}' is invalid."
        if close_matches := suggest_matches(value.name, [f.name for f in available]):
            msg += " " + close_matches
        msg += "\n\nAvailable image files are: " + ", ".join(quoted(f) for f in available)
        raise ValueError(msg)
    return value.name


def _default_image_simulation_output_file(opsys) -> Path:
    stem = opsys.filepath.stem or "image_simulation"
    return opsys.filepath.parent / f"{stem}_image_simulation_{uuid4().hex}.png"


def _temp_image_simulation_output_file() -> Path:
    with tempfile.NamedTemporaryFile(suffix=".png", prefix="image_simulation_") as tmp_file:
        return Path(tmp_file.name)


def _validate_output_file(value, opsys, sview):
    if isinstance(value, str):
        if value.casefold() == "default":
            filepath = _default_image_simulation_output_file(opsys)
        elif value.casefold() == "temp":
            filepath = _temp_image_simulation_output_file()
        else:
            filepath = Path(value).expanduser().resolve()
    else:
        filepath = Path(value).expanduser().resolve()

    if not filepath.suffix:
        filepath = filepath.with_suffix(".png")

    filepath.parent.mkdir(parents=True, exist_ok=True)
    source_dir = _default_image_file_dir(opsys)
    source_dir.mkdir(parents=True, exist_ok=True)
    sview._image_simulation_output_file = filepath
    sview._image_simulation_source_file = source_dir / filepath.name
    return filepath.name


def _convert_output_file(value, opsys, sview):
    try:
        return sview._image_simulation_output_file
    except AttributeError:
        return _default_image_file_dir(opsys) / value


def _validate_field_height(value, opsys, *_):
    return to_quantity(value, opsys.fields.units).m


def _convert_field_height(value, opsys, *_):
    return to_quantity(value, opsys.fields.units)


def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value, *_):
    return value.removeprefix("S_")


def _validate_flip(value, *_):
    if isinstance(value, str):
        match _clean_enum_string(value):
            case "none":
                return "None"
            case "top_bottom" | "topbottom":
                return "TopBottom"
            case "left_right" | "leftright":
                return "LeftRight"
            case "top_bottom_left_right" | "topbottomleftright" | "both":
                return "TopBottomLeftRight"

    raise ValueError(f"Expected flip value to be one of: {_TY_FLIP.__args__}")


def _convert_flip(value, *_):
    match str(value):
        case "None":
            return "none"
        case "TopBottom":
            return "top_bottom"
        case "LeftRight":
            return "left_right"
        case "TopBottomLeftRight":
            return "top_bottom_left_right"


def _validate_rotation(value, *_):
    if isinstance(value, str):
        value = _clean_enum_string(value).removeprefix("rotate_")
    value = int(value)
    if value not in _TY_ROTATION.__args__:
        raise ValueError(f"Expected rotation_source to be one of: {_TY_ROTATION.__args__}")
    return f"Rotate_{value}"


def _convert_rotation(value, *_):
    return int(str(value).removeprefix("Rotate_"))


def _validate_is_sampling(value, *_):
    if isinstance(value, str):
        normalized = _clean_enum_string(value)
        if normalized in ("none", "0", "1", "1x", "x1"):
            return "None"
        if normalized.startswith("x"):
            normalized = normalized[1:]
        elif normalized.endswith("x"):
            normalized = normalized[:-1]
        if normalized in ("2", "4", "8", "16", "32", "64"):
            return f"X{normalized}"
    elif isinstance(value, int) and value in (2, 4, 8, 16, 32, 64):
        return f"X{value}"

    raise ValueError(f"Expected sampling factor to be one of: {_TY_IS_SAMPLING.__args__}")


def _convert_is_sampling(value, *_):
    value = str(value)
    if value == "None":
        return "none"
    return f"{value.removeprefix('X')}x"


def _validate_aberrations(value, *_):
    if isinstance(value, str):
        match _clean_enum_string(value):
            case "none":
                return "None"
            case "geometric":
                return "Geometric"
            case "diffraction":
                return "Diffraction"

    raise ValueError(f"Expected aberrations to be one of: {_TY_ABERRATIONS.__args__}")


def _convert_aberrations(value, *_):
    return str(value).casefold()


def _validate_reference(value, *_):
    if isinstance(value, str):
        match _clean_enum_string(value):
            case "chief_ray" | "chiefray":
                return "ChiefRay"
            case "vertex":
                return "Vertex"
            case "primary_chief" | "primarychief":
                return "PrimaryChief"
            case "centroid":
                return "Centroid"

    raise ValueError(f"Expected reference to be one of: {_TY_REFERENCE.__args__}")


def _convert_reference(value, *_):
    match str(value):
        case "ChiefRay":
            return "chief_ray"
        case "Vertex":
            return "vertex"
        case "PrimaryChief":
            return "primary_chief"
        case "Centroid":
            return "centroid"


def _validate_pixel_size(value, opsys, *_):
    if opsys.is_afocal:
        return dimensionless_quantity(value).m

    return _validate_lensquantity(value, opsys, *_)


def _convert_pixel_size(value, opsys, *_):
    if opsys.is_afocal:
        return dimensionless_quantity(value)

    return _convert_lensquantity(value, opsys, *_)


def _validate_wavelength(value, opsys, *_):
    if isinstance(value, str):
        match _clean_enum_string(value):
            case "rgb" | "wavelength_rgb":
                return "rgb"
            case "123" | "1_2_3" | "wavelength_123":
                return "123"
            case _:
                return opsys.system_data.wavelengths[value]

    if isinstance(value, int):
        return opsys.system_data.wavelengths[value]

    if isinstance(value, Wavelength):
        if get_owning_opsys(value) is not opsys:
            raise ValueError(f"Wavelength {value} is associated with a different optical system than the analysis!")
        return value

    raise TypeError(f"Invalid type ({type(value)}) for wavelength argument.")


class ImageSimulationAnalysis(Analysis[ImageSimulationOutput]):
    """Image Simulation analysis."""

    _setting_metadata = {
        "input_file": _SettingInfo("InputFile", validator=_validate_input_file),
        "wavelength": _SettingInfo("Wavelength", validator=_validate_wavelength),
        "field": _FieldSettingInfo("Field", allow_all=False),
        "field_height": _SettingInfo("FieldHeight", validator=_validate_field_height, converter=_convert_field_height),
        "flip_source": _SettingInfo("FlipSource", validator=_validate_flip, converter=_convert_flip),
        "rotation_source": _SettingInfo("RotationSource", validator=_validate_rotation, converter=_convert_rotation),
        "oversampling": _SettingInfo("Oversampling", validator=_validate_is_sampling, converter=_convert_is_sampling),
        "guard_band": _SettingInfo("GuardBand", validator=_validate_is_sampling, converter=_convert_is_sampling),
        "pupil_sampling": _SettingInfo("PupilSampling", validator=_validate_sampling, converter=_convert_sampling),
        "image_sampling": _SettingInfo("ImageSampling", validator=_validate_sampling, converter=_convert_sampling),
        "aberrations": _SettingInfo("Aberrations", validator=_validate_aberrations, converter=_convert_aberrations),
        "psf_x_points": _SettingInfo("PSFXPoints", validator=_validate_natural_number),
        "psf_y_points": _SettingInfo("PSFYPoints", validator=_validate_natural_number),
        "use_polarization": _SettingInfo("UsePolarization"),
        "apply_fixed_apertures": _SettingInfo("ApplyFixedApertures"),
        "use_relative_illumination": _SettingInfo("UseRelativeIllumination"),
        "reference": _SettingInfo("Reference", validator=_validate_reference, converter=_convert_reference),
        "flip_image": _SettingInfo("FlipImage", validator=_validate_flip, converter=_convert_flip),
        "pixel_size": _SettingInfo("PixelSize", validator=_validate_pixel_size, converter=_convert_pixel_size),
        "xpixels": _SettingInfo("XPixels"),
        "ypixels": _SettingInfo("YPixels"),
        "suppress_frame": _SettingInfo("SuppressFrame"),
        "output_file": _SettingInfo(
            "OutputFile",
            validator=_validate_output_file,
            converter=_convert_output_file,
        ),
    }

    _unreadable_settings = ("wavelength",)

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Image Simulation analysis."""
        super().__init__(AnalysisType.ImageSimulation, opsys=opsys, **kwargs)
        self.output_file = "default"

    @property
    def available_input_files(self) -> list[Path]:
        """Get the available input image files for the analysis.

        Returns
        -------
        list[pathlib.Path]
            A list of available input image files for the analysis.
        """
        return list(_available_image_files(self.opsys))

    @property
    def input_file(self) -> str:
        """Input image file name or path."""
        return self.settings_view.input_file

    @input_file.setter
    def input_file(self, value: str | Path):
        self.settings_view.input_file = value

    @property
    def wavelength(self) -> Wavelength | Literal["rgb", "123"]:
        """Wavelength mode or wavelength used in the calculation."""
        if self.TheSettings.GetWavelengthRGB():
            return "rgb"
        if self.TheSettings.GetWavelength123():
            return "123"

        wave_num = int(self.TheSettings.GetWavelengthNumber())
        return self.opsys.get_wavelength(wave_num)  # pyright: ignore[reportReturnType]

    @wavelength.setter
    def wavelength(self, value: Wavelength | str | int):
        value = _validate_wavelength(value, self.opsys, self.settings_view)
        if value == "rgb":
            self.TheSettings.SetWavelengthRGB()
        elif value == "123":
            self.TheSettings.SetWavelength123()
        else:
            self.TheSettings.SetWavelengthNumber(value.number)

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int):
        self.settings_view.field = value

    @property
    def field_height(self) -> RealQuantityTy:
        """Field height for the source image."""
        return self.settings_view.field_height

    @field_height.setter
    def field_height(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.field_height = value

    @property
    def flip_source(self) -> _TY_FLIP:
        """How to flip the source image.

        Can be any of:
        - "none"
        - "top_bottom"
        - "left_right"
        - "top_bottom_left_right"
        """
        return self.settings_view.flip_source

    @flip_source.setter
    def flip_source(self, value: _TY_FLIP):
        self.settings_view.flip_source = value

    @property
    def rotation_source(self) -> _TY_ROTATION:
        """Source image rotation in degrees, any of: 0, 90, 180, 270."""
        return self.settings_view.rotation_source

    @rotation_source.setter
    def rotation_source(self, value: _TY_ROTATION):
        self.settings_view.rotation_source = value

    @property
    def oversampling(self) -> _TY_IS_SAMPLING:
        """Source image oversampling factor."""
        return self.settings_view.oversampling

    @oversampling.setter
    def oversampling(self, value: _TY_IS_SAMPLING):
        self.settings_view.oversampling = value

    @property
    def guard_band(self) -> _TY_IS_SAMPLING:
        """Source image guard-band factor."""
        return self.settings_view.guard_band

    @guard_band.setter
    def guard_band(self, value: _TY_IS_SAMPLING):
        self.settings_view.guard_band = value

    @property
    def pupil_sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.pupil_sampling

    @pupil_sampling.setter
    def pupil_sampling(self, value: _TY_SAMPLING):
        self.settings_view.pupil_sampling = value

    @property
    def image_sampling(self) -> _TY_SAMPLING:
        """Resolution used to sample the image."""
        return self.settings_view.image_sampling

    @image_sampling.setter
    def image_sampling(self, value: _TY_SAMPLING):
        self.settings_view.image_sampling = value

    @property
    def aberrations(self) -> _TY_ABERRATIONS:
        """Aberration model used in the calculation.

        Can be any of:
        - "none"
        - "geometric"
        - "diffraction"
        """
        return self.settings_view.aberrations

    @aberrations.setter
    def aberrations(self, value: _TY_ABERRATIONS):
        self.settings_view.aberrations = value

    @property
    def psf_x_points(self) -> int:
        """Number of PSF points in the x direction."""
        return self.settings_view.psf_x_points

    @psf_x_points.setter
    def psf_x_points(self, value: int):
        self.settings_view.psf_x_points = value

    @property
    def psf_y_points(self) -> int:
        """Number of PSF points in the y direction."""
        return self.settings_view.psf_y_points

    @psf_y_points.setter
    def psf_y_points(self, value: int):
        self.settings_view.psf_y_points = value

    @property
    def use_polarization(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_polarization

    @use_polarization.setter
    def use_polarization(self, value: bool):
        self.settings_view.use_polarization = value

    @property
    def apply_fixed_apertures(self) -> bool:
        """Whether fixed apertures are applied in the calculation."""
        return self.settings_view.apply_fixed_apertures

    @apply_fixed_apertures.setter
    def apply_fixed_apertures(self, value: bool):
        self.settings_view.apply_fixed_apertures = value

    @property
    def use_relative_illumination(self) -> bool:
        """Whether relative illumination is applied in the calculation."""
        return self.settings_view.use_relative_illumination

    @use_relative_illumination.setter
    def use_relative_illumination(self, value: bool):
        self.settings_view.use_relative_illumination = value

    @property
    def reference(self) -> _TY_REFERENCE:
        """Reference point for the calculation.

        Can be any of:
        - "chief_ray"
        - "vertex"
        - "primary_chief"
        - "centroid"
        """
        return self.settings_view.reference

    @reference.setter
    def reference(self, value: _TY_REFERENCE):
        self.settings_view.reference = value

    @property
    def flip_image(self) -> _TY_FLIP:
        """How to flip the simulated image.

        Can be any of:
        - "none"
        - "top_bottom"
        - "left_right"
        - "top_bottom_left_right"
        """
        return self.settings_view.flip_image

    @flip_image.setter
    def flip_image(self, value: _TY_FLIP):
        self.settings_view.flip_image = value

    @property
    def pixel_size(self) -> RealQuantityTy:
        """Image pixel size."""
        return self.settings_view.pixel_size

    @pixel_size.setter
    def pixel_size(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.pixel_size = value

    @property
    def xpixels(self) -> int:
        """Number of pixels in the x direction."""
        return self.settings_view.xpixels

    @xpixels.setter
    def xpixels(self, value: int):
        self.settings_view.xpixels = value

    @property
    def ypixels(self) -> int:
        """Number of pixels in the y direction."""
        return self.settings_view.ypixels

    @ypixels.setter
    def ypixels(self, value: int):
        self.settings_view.ypixels = value

    @property
    def suppress_frame(self) -> bool:
        """Whether to suppress the image frame."""
        return self.settings_view.suppress_frame

    @suppress_frame.setter
    def suppress_frame(self, value: bool):
        self.settings_view.suppress_frame = value

    @property
    def output_file(self) -> Path:
        """The final output image file path."""
        return self.settings_view.output_file

    @output_file.setter
    def output_file(self, value: Path | str):
        self.settings_view.output_file = value

    def get_available_image_files(self) -> Generator[Path, None, None]:
        """Get the available image files in the current OpticStudio installation.

        Yields
        ------
        filepath : pathlib.Path
             The path to an available image file.
        """
        yield from _available_image_files(self.opsys)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        cache_image_data: bool = True,
        input_file: str | Path | None = None,
        wavelength: Wavelength | str | int | None = None,
        field: Field | str | int | None = None,
        field_height: ConvertableToRealScalarQuantityTy | None = None,
        flip_source: _TY_FLIP | None = None,
        rotation_source: _TY_ROTATION | None = None,
        oversampling: _TY_IS_SAMPLING | None = None,
        guard_band: _TY_IS_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        aberrations: _TY_ABERRATIONS | None = None,
        psf_x_points: int | None = None,
        psf_y_points: int | None = None,
        use_polarization: bool | None = None,
        apply_fixed_apertures: bool | None = None,
        use_relative_illumination: bool | None = None,
        reference: _TY_REFERENCE | None = None,
        flip_image: _TY_FLIP | None = None,
        pixel_size: ConvertableToRealScalarQuantityTy | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        suppress_frame: bool | None = None,
        output_file: Path | str | None = None,
        **_,
    ) -> ImageSimulationOutput:
        """Execute the Image Simulation analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        input_file : str | pathlib.Path
            Input image file name or path. A file name is resolved by OpticStudio against its image file locations.

            Default: None, such that the current value of this setting is used.

        wavelength : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a string representing a wavelength group (for example, "rgb" or "123")

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        field_height : :class:`pint.Quantity` | float | int | str
            Field height for the source image, interpreted in the system field units when no units are supplied.

            Default: None, such that the current value of this setting is used.

        flip_source : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the source image.

            Default: None, such that the current value of this setting is used.

        rotation_source : {0, 90, 180, 270}
            Source image rotation in degrees.

            Default: None, such that the current value of this setting is used.

        oversampling : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image oversampling factor.

            Default: None, such that the current value of this setting is used.

        guard_band : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image guard-band factor.

            Default: None, such that the current value of this setting is used.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Resolution of ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Resolution used to sample the image.

            Default: None, such that the current value of this setting is used.

        aberrations : {"none", "geometric", "diffraction"}
            Aberration model used in the calculation.

            Default: None, such that the current value of this setting is used.

        psf_x_points : int
            Number of PSF points in the x direction.

            Default: None, such that the current value of this setting is used.

        psf_y_points : int
            Number of PSF points in the y direction.

            Default: None, such that the current value of this setting is used.

        use_polarization : bool
            Whether polarization is considered in the calculation.

            Default: None, such that the current value of this setting is used.

        apply_fixed_apertures : bool
            Whether fixed apertures are applied in the calculation.

            Default: None, such that the current value of this setting is used.

        use_relative_illumination : bool
            Whether relative illumination is applied in the calculation.

            Default: None, such that the current value of this setting is used.

        reference : {"chief_ray", "vertex", "primary_chief", "centroid"}
            Reference point for the calculation.

            Default: None, such that the current value of this setting is used.

        flip_image : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the simulated image.

            Default: None, such that the current value of this setting is used.

        pixel_size : :class:`pint.Quantity` | float | int | str
            Image pixel size.

            Default: None, such that the current value of this setting is used.

        xpixels : int
            Number of pixels in the x direction.

            Default: None, such that the current value of this setting is used.

        ypixels : int
            Number of pixels in the y direction.

            Default: None, such that the current value of this setting is used.

        suppress_frame : bool
            Whether to suppress the image frame.

            Default: None, such that the current value of this setting is used.

        output_file : pathlib.Path | str
            Final output image file path.

            Use:

            - ``"default"`` to use the default output file path based on the current project file name.
            - ``"temp"`` to use a temporary file path in the system temporary directory.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ImageSimulationOutput`
            Output object containing the generated image file path and image data.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                input_file=input_file,
                wavelength=wavelength,
                field=field,
                field_height=field_height,
                flip_source=flip_source,
                rotation_source=rotation_source,
                oversampling=oversampling,
                guard_band=guard_band,
                pupil_sampling=pupil_sampling,
                image_sampling=image_sampling,
                aberrations=aberrations,
                psf_x_points=psf_x_points,
                psf_y_points=psf_y_points,
                use_polarization=use_polarization,
                apply_fixed_apertures=apply_fixed_apertures,
                use_relative_illumination=use_relative_illumination,
                reference=reference,
                flip_image=flip_image,
                pixel_size=pixel_size,
                xpixels=xpixels,
                ypixels=ypixels,
                suppress_frame=suppress_frame,
                output_file=output_file,
            ),
        )

        settings_cache = self.get_last_settings()
        output_path = self._move_output_file(settings_cache["output_file"])

        from PIL import Image

        with Image.open(output_path) as img:
            image_shape = tuple(reversed(img.size)) + (() if len(img.getbands()) == 1 else (len(img.getbands()),))

        is_tmp_file = output_path.parent == Path(tempfile.gettempdir())
        meta = ImageSimulationExecMetadata(
            **base_meta.asdict(),
            image_file=output_path if not is_tmp_file else None,
            image_shape=image_shape,
        )
        return ImageSimulationOutput(
            TheResults, metadata=meta, cache_image_data=output_path if is_tmp_file else cache_image_data, name=name
        )

    def _move_output_file(self, output_file: Path) -> Path:
        output_file = Path(output_file).expanduser().resolve()
        source_file = (_default_image_file_dir(self.opsys) / output_file.name).resolve()

        if source_file != output_file and source_file.is_file():
            output_file.parent.mkdir(parents=True, exist_ok=True)
            if output_file.is_file():
                output_file.unlink()
            shutil.move(str(source_file), str(output_file))
        elif not output_file.is_file():
            raise FileNotFoundError(f"Image Simulation output file was not produced at '{source_file}'")

        return output_file

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        input_file: str | Path | None = None,
        wavelength: Wavelength | str | int | None = None,
        field: Field | str | int | None = None,
        field_height: ConvertableToRealScalarQuantityTy | None = None,
        flip_source: _TY_FLIP | None = None,
        rotation_source: _TY_ROTATION | None = None,
        oversampling: _TY_IS_SAMPLING | None = None,
        guard_band: _TY_IS_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        aberrations: _TY_ABERRATIONS | None = None,
        psf_x_points: int | None = None,
        psf_y_points: int | None = None,
        use_polarization: bool | None = None,
        apply_fixed_apertures: bool | None = None,
        use_relative_illumination: bool | None = None,
        reference: _TY_REFERENCE | None = None,
        flip_image: _TY_FLIP | None = None,
        pixel_size: ConvertableToRealScalarQuantityTy | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        suppress_frame: bool | None = None,
        output_file: Path | str | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify or retrieve values for the Image Simulation analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

            Default: False.

        input_file : str | pathlib.Path
            Input image file name or path.

            Default: None, meaning this setting will not be updated.

        wavelength : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a string representing a wavelength group (for example, "rgb" or "123")

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        field_height : :class:`pint.Quantity` | float | int | str
            Field height for the source image, interpreted in the system field units when no units are supplied.

            Default: None, meaning this setting will not be updated.

        flip_source : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the source image.

            Default: None, meaning this setting will not be updated.

        rotation_source : {0, 90, 180, 270}
            Source image rotation in degrees.

            Default: None, meaning this setting will not be updated.

        oversampling : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image oversampling factor.

            Default: None, meaning this setting will not be updated.

        guard_band : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image guard-band factor.

            Default: None, meaning this setting will not be updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Resolution of ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Resolution used to sample the image.

            Default: None, meaning this setting will not be updated.

        aberrations : {"none", "geometric", "diffraction"}
            Aberration model used in the calculation.

            Default: None, meaning this setting will not be updated.

        psf_x_points : int
            Number of PSF points in the x direction.

            Default: None, meaning this setting will not be updated.

        psf_y_points : int
            Number of PSF points in the y direction.

            Default: None, meaning this setting will not be updated.

        use_polarization : bool
            Whether polarization is considered in the calculation.

            Default: None, meaning this setting will not be updated.

        apply_fixed_apertures : bool
            Whether fixed apertures are applied in the calculation.

            Default: None, meaning this setting will not be updated.

        use_relative_illumination : bool
            Whether relative illumination is applied in the calculation.

            Default: None, meaning this setting will not be updated.

        reference : {"chief_ray", "vertex", "primary_chief", "centroid"}
            Reference point for the calculation.

            Default: None, meaning this setting will not be updated.

        flip_image : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the simulated image.

            Default: None, meaning this setting will not be updated.

        pixel_size : :class:`pint.Quantity` | float | int | str
            Image pixel size.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            Number of pixels in the x direction.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            Number of pixels in the y direction.

            Default: None, meaning this setting will not be updated.

        suppress_frame : bool
            Whether to suppress the image frame.

            Default: None, meaning this setting will not be updated.

        output_file : pathlib.Path | str
            Final output image file path. Use ``"default"`` to write to a temporary PNG in the OpticStudio image
            files folder.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return cast(
            ConfigSettingsView,
            super().settings(
                lock,
                **filter_none_to_dict(
                    input_file=input_file,
                    wavelength=wavelength,
                    field=field,
                    field_height=field_height,
                    flip_source=flip_source,
                    rotation_source=rotation_source,
                    oversampling=oversampling,
                    guard_band=guard_band,
                    pupil_sampling=pupil_sampling,
                    image_sampling=image_sampling,
                    aberrations=aberrations,
                    psf_x_points=psf_x_points,
                    psf_y_points=psf_y_points,
                    use_polarization=use_polarization,
                    apply_fixed_apertures=apply_fixed_apertures,
                    use_relative_illumination=use_relative_illumination,
                    reference=reference,
                    flip_image=flip_image,
                    pixel_size=pixel_size,
                    xpixels=xpixels,
                    ypixels=ypixels,
                    suppress_frame=suppress_frame,
                    output_file=output_file,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        input_file: str | Path | None = None,
        wavelength: Wavelength | str | int | None = None,
        field: Field | str | int | None = None,
        field_height: ConvertableToRealScalarQuantityTy | None = None,
        flip_source: _TY_FLIP | None = None,
        rotation_source: _TY_ROTATION | None = None,
        oversampling: _TY_IS_SAMPLING | None = None,
        guard_band: _TY_IS_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        aberrations: _TY_ABERRATIONS | None = None,
        psf_x_points: int | None = None,
        psf_y_points: int | None = None,
        use_polarization: bool | None = None,
        apply_fixed_apertures: bool | None = None,
        use_relative_illumination: bool | None = None,
        reference: _TY_REFERENCE | None = None,
        flip_image: _TY_FLIP | None = None,
        pixel_size: ConvertableToRealScalarQuantityTy | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        suppress_frame: bool | None = None,
        output_file: Path | str | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily specify values for the Image Simulation analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

            Default: False.

        input_file : str | pathlib.Path
            Input image file name or path.

            Default: None, meaning this setting will not be updated.

        wavelength : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a string representing a wavelength group (for example, "rgb" or "123")

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        field_height : :class:`pint.Quantity` | float | int | str
            Field height for the source image, interpreted in the system field units when no units are supplied.

            Default: None, meaning this setting will not be updated.

        flip_source : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the source image.

            Default: None, meaning this setting will not be updated.

        rotation_source : {0, 90, 180, 270}
            Source image rotation in degrees.

            Default: None, meaning this setting will not be updated.

        oversampling : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image oversampling factor.

            Default: None, meaning this setting will not be updated.

        guard_band : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image guard-band factor.

            Default: None, meaning this setting will not be updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Resolution of ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Resolution used to sample the image.

            Default: None, meaning this setting will not be updated.

        aberrations : {"none", "geometric", "diffraction"}
            Aberration model used in the calculation.

            Default: None, meaning this setting will not be updated.

        psf_x_points : int
            Number of PSF points in the x direction.

            Default: None, meaning this setting will not be updated.

        psf_y_points : int
            Number of PSF points in the y direction.

            Default: None, meaning this setting will not be updated.

        use_polarization : bool
            Whether polarization is considered in the calculation.

            Default: None, meaning this setting will not be updated.

        apply_fixed_apertures : bool
            Whether fixed apertures are applied in the calculation.

            Default: None, meaning this setting will not be updated.

        use_relative_illumination : bool
            Whether relative illumination is applied in the calculation.

            Default: None, meaning this setting will not be updated.

        reference : {"chief_ray", "vertex", "primary_chief", "centroid"}
            Reference point for the calculation.

            Default: None, meaning this setting will not be updated.

        flip_image : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the simulated image.

            Default: None, meaning this setting will not be updated.

        pixel_size : :class:`pint.Quantity` | float | int | str
            Image pixel size.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            Number of pixels in the x direction.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            Number of pixels in the y direction.

            Default: None, meaning this setting will not be updated.

        suppress_frame : bool
            Whether to suppress the image frame.

            Default: None, meaning this setting will not be updated.

        output_file : pathlib.Path | str
            Final output image file path. Use ``"default"`` to write to a temporary PNG in the OpticStudio image
            files folder.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                input_file=input_file,
                wavelength=wavelength,
                field=field,
                field_height=field_height,
                flip_source=flip_source,
                rotation_source=rotation_source,
                oversampling=oversampling,
                guard_band=guard_band,
                pupil_sampling=pupil_sampling,
                image_sampling=image_sampling,
                aberrations=aberrations,
                psf_x_points=psf_x_points,
                psf_y_points=psf_y_points,
                use_polarization=use_polarization,
                apply_fixed_apertures=apply_fixed_apertures,
                use_relative_illumination=use_relative_illumination,
                reference=reference,
                flip_image=flip_image,
                pixel_size=pixel_size,
                xpixels=xpixels,
                ypixels=ypixels,
                suppress_frame=suppress_frame,
                output_file=output_file,
            ),
        ) as settings:
            yield cast(ConfigSettingsView, settings)
