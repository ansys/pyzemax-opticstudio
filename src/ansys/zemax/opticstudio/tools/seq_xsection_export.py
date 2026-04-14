# pyright: reportReturnType=false

"""Sequential layout cross section export tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
import shutil
from typing import Iterable, Literal

from .._setting_info import _FIELD_SETTING_INFO, _WAVE_SETTING_INFO, _SettingInfo, _SurfaceSettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.seq_xsection_export import (
    SeqCrossSectionExportExecMetadata,
    SeqCrossSectionExportOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_LINE_THICK_TYPE = Literal["thinnest", "thin", "standard", "thick", "thickest"]
_TY_RAYS_COLOR_BY = Literal["fields", "wavelength"]


def _validate_line_thickness(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "thinnest" | "thin" | "standard" | "thick" | "thickest":
                return value.title()

    raise ValueError(f"Expected line thickness to be one of: {_TY_LINE_THICK_TYPE.__args__}")


def _convert_line_thickness(value, *_):
    return value.lower()


def _validate_rays_color_by(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "fields" | "wavelength":
                return value.title()

    raise ValueError(f"Expected rays color by to be one of: {_TY_RAYS_COLOR_BY.__args__}")


def _convert_rays_color_by(value, *_):
    return value.lower()


def _validate_output_file(value, opsys, sview):
    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath.with_suffix(".png")

    filepath = Path(value).with_suffix(".png").resolve()
    sview._outfile_parent_dir = filepath.parent

    return filepath.name


def _convert_output_file(value, opsys, sview):
    if not value:
        value = opsys.filepath.with_suffix(".png").name
    try:
        return sview._outfile_parent_dir / value
    except AttributeError:
        return opsys.filepath.parent / value


class SeqCrossSectionExportTool(Tool):
    """A sequential cross-section export tool."""

    _setting_metadata = {
        "output_file": _SettingInfo("OutputFileName", validator=_validate_output_file, converter=_convert_output_file),
        "xpixels": _SettingInfo("OutputPixelWidth"),
        "ypixels": _SettingInfo("OutputPixelHeight"),
        "start_surf": _SurfaceSettingInfo("StartSurface"),
        "end_surf": _SurfaceSettingInfo("EndSurface"),
        "num_rays": _SettingInfo("NumberOfRays"),
        "wave": _WAVE_SETTING_INFO,
        "field": _FIELD_SETTING_INFO,
        "fletch_rays": _SettingInfo("FletchRays"),
        "delete_vignetted": _SettingInfo("DeleteVignetted"),
        "only_marginal_chief": _SettingInfo("MarginalAndChiefRayOnly"),
        "surf_line_thickness": _SettingInfo(
            "SurfaceLineThickness", validator=_validate_line_thickness, converter=_convert_line_thickness
        ),
        "ray_line_thickness": _SettingInfo(
            "RaysLineThickness", validator=_validate_line_thickness, converter=_convert_line_thickness
        ),
        "color_rays_by": _SettingInfo(
            "ColorRaysBy", validator=_validate_rays_color_by, converter=_convert_rays_color_by
        ),
    }

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.CrossSectionExport, opsys=opsys)

        self.settings_view._outfile_parent_dir = self.opsys.filepath.parent
        self.TheTool.SaveImageAsFile = True  # always save as file
        self.TheTool.OutputFileName = self.opsys.filepath.with_suffix(".png").name  # set default output file name

    @property
    def output_file(self) -> Path:
        """The output file path."""
        return self.settings_view.output_file

    @output_file.setter
    def output_file(self, value: Path | str):
        self.settings_view.output_file = value

    @property
    def xpixels(self) -> int:
        """The number of pixels in the x-direction."""
        return self.settings_view.xpixels

    @xpixels.setter
    def xpixels(self, value: int):
        self.settings_view.xpixels = value

    @property
    def ypixels(self) -> int:
        """The number of pixels in the y-direction."""
        return self.settings_view.ypixels

    @ypixels.setter
    def ypixels(self, value: int):
        self.settings_view.ypixels = value

    @property
    def start_surf(self) -> Surface:
        """The starting surface for the cross section export."""
        return self.settings_view.start_surf

    @start_surf.setter
    def start_surf(self, value: Surface | int | str):
        self.settings_view.start_surf = value

    @property
    def end_surf(self) -> Surface:
        """The ending surface for the cross section export."""
        return self.settings_view.end_surf

    @end_surf.setter
    def end_surf(self, value: Surface | int | str):
        self.settings_view.end_surf = value

    @property
    def num_rays(self) -> int:
        """The number of rays to use for the cross section export."""
        return self.settings_view.num_rays

    @num_rays.setter
    def num_rays(self, value: int):
        self.settings_view.num_rays = value

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """The wavelength for the cross section export."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def field(self) -> Field | Literal["all"]:
        """The field for the cross section export."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | int | str):
        self.settings_view.field = value

    @property
    def fletch_rays(self) -> bool:
        """Whether to fletch rays in the cross section export."""
        return self.settings_view.fletch_rays

    @fletch_rays.setter
    def fletch_rays(self, value: bool):
        self.settings_view.fletch_rays = value

    @property
    def delete_vignetted(self) -> bool:
        """Whether to delete vignetted rays in the cross section export."""
        return self.settings_view.delete_vignetted

    @delete_vignetted.setter
    def delete_vignetted(self, value: bool):
        self.settings_view.delete_vignetted = value

    @property
    def only_marginal_chief(self) -> bool:
        """Whether to include only marginal and chief rays in the cross section export."""
        return self.settings_view.only_marginal_chief

    @only_marginal_chief.setter
    def only_marginal_chief(self, value: bool):
        self.settings_view.only_marginal_chief = value

    @property
    def surf_line_thickness(self) -> _TY_LINE_THICK_TYPE:
        """The surface line thickness for the cross section export."""
        return self.settings_view.surf_line_thickness

    @surf_line_thickness.setter
    def surf_line_thickness(self, value: _TY_LINE_THICK_TYPE):
        self.settings_view.surf_line_thickness = value

    @property
    def ray_line_thickness(self) -> _TY_LINE_THICK_TYPE:
        """The ray line thickness for the cross section export."""
        return self.settings_view.ray_line_thickness

    @ray_line_thickness.setter
    def ray_line_thickness(self, value: _TY_LINE_THICK_TYPE):
        self.settings_view.ray_line_thickness = value

    @property
    def color_rays_by(self) -> _TY_RAYS_COLOR_BY:
        """The setting for coloring rays by fields or wavelength in the cross section export."""
        return self.settings_view.color_rays_by

    @color_rays_by.setter
    def color_rays_by(self, value: _TY_RAYS_COLOR_BY):
        self.settings_view.color_rays_by = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        num_rays: int | None = None,
        wave: Wavelength | int | str | Literal["all"] | None = None,
        field: Field | int | str | Literal["all"] | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        only_marginal_chief: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        **_,
    ):
        """Execute the sequential cross-section export tool with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : Path | str
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.output_file`
            is used.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.xpixels` is used.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.ypixels` is used.

        start_surf : :class:`.Surface` | int | str
            The starting surface for the cross section export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.start_surf`
            is used.

        end_surf : :class:`.Surface` | int | str
            The ending surface for the cross section export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.end_surf`
            is used.

        num_rays : int
            The number of rays, per field and wavelength, to use for the cross section export.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.num_rays`
            is used.

        wave : :class:`.Wavelength` | int | str | Literal["all"]
            The wavelength to use for the cross section export. Can be given as a wavelength object, wavelength number,
            or wavelength name. If "all" (case-insensitive) is given, rays for all wavelengths will be included.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.wave`
            is used.

        field : :class:`.Field` | int | str | Literal["all"]
            The field to use for the cross section export. Can be given as a field object, field number, or field name.
            If "all" (case-insensitive) is given, rays for all fields will be included.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.field`
            is used.

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.fletch_rays`
            is used.

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: None, such that the current value as given by :attr:`.SeqCrossSectionExportTool.delete_vignetted`
            is used.

        only_marginal_chief : bool
            Whether to include only marginal and chief rays in the cross section export.

            Default: None, such that the current value as given by
            :attr:`.SeqCrossSectionExportTool.only_marginal_chief` is used.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: None, such that the current value as given by
            :attr:`.SeqCrossSectionExportTool.surf_line_thickness` is used.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: None, such that the current value as given by
            :attr:`.SeqCrossSectionExportTool.ray_line_thickness` is used.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

            Default: None, such that the current value as given by
            :attr:`.SeqCrossSectionExportTool.color_rays_by` is used.

        Returns
        -------
        out : :class:`.SeqCrossSectionExportOutput`
            The output of the cross section export execution, including metadata and utility methods for handling the
            exported image file.
        """
        from ..launcher import get_zos

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                only_marginal_chief=only_marginal_chief,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
            ),
        )

        settings_cache = self.get_last_settings()

        requested_out_file: Path = settings_cache["output_file"]
        actual_out_file = get_zos().metadata.program_dir / requested_out_file.name
        if not actual_out_file.exists():
            raise FileNotFoundError(
                f"Expected output file '{actual_out_file}' does not exist. The cross section export may have failed."
            )

        # Move the file to the requested location if it's not already there
        if actual_out_file != requested_out_file:
            shutil.move(actual_out_file, requested_out_file)

        logger.info("Cross section export file saved to '%s'", requested_out_file)

        meta = SeqCrossSectionExportExecMetadata(
            **base_meta.asdict(),
            image_file=requested_out_file,
            resolution=(settings_cache["xpixels"], settings_cache["ypixels"]),
        )
        return SeqCrossSectionExportOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        num_rays: int | None = None,
        wave: Wavelength | int | str | Literal["all"] | None = None,
        field: Field | int | str | Literal["all"] | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        only_marginal_chief: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve settings for the sequential cross-section export tool.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        output_file : Path | str
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        start_surf : :class:`.Surface` | int | str
            The starting surface for the cross section export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        end_surf : :class:`.Surface` | int | str
            The ending surface for the cross section export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays, per field and wavelength, to use for the cross section export.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str | Literal["all"]
            The wavelength to use for the cross section export. Can be given as a wavelength object, wavelength number,
            or wavelength name. If "all" (case-insensitive) is given, rays for all wavelengths will be included.

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | int | str | Literal["all"]
            The field to use for the cross section export. Can be given as a field object, field number, or field name.
            If "all" (case-insensitive) is given, rays for all fields will be included.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        only_marginal_chief : bool
            Whether to include only marginal and chief rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                only_marginal_chief=only_marginal_chief,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        num_rays: int | None = None,
        wave: Wavelength | int | str | Literal["all"] | None = None,
        field: Field | int | str | Literal["all"] | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        only_marginal_chief: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        output_file : Path | str
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        start_surf : :class:`.Surface` | int | str
            The starting surface for the cross section export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        end_surf : :class:`.Surface` | int | str
            The ending surface for the cross section export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays, per field and wavelength, to use for the cross section export.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str | Literal["all"]
            The wavelength to use for the cross section export. Can be given as a wavelength object, wavelength number,
            or wavelength name. If "all" (case-insensitive) is given, rays for all wavelengths will be included.

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | int | str | Literal["all"]
            The field to use for the cross section export. Can be given as a field object, field number, or field name.
            If "all" (case-insensitive) is given, rays for all fields will be included.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        only_marginal_chief : bool
            Whether to include only marginal and chief rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                only_marginal_chief=only_marginal_chief,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
            ),
        ) as settings_view:
            yield settings_view
