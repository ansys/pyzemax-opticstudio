"""NSC ray trace tool related classes."""

from contextlib import contextmanager
import logging
import numbers
import os
from pathlib import Path
from typing import Literal
import warnings
import weakref

from ..enums.files import ZRDFormatType
from ..enums.tools import ToolType
from ..utilities.misc import has_path
from ..utilities.settings import _generate_settings
from .arghelpers import SourceFileOption, ZRDFileOption
from .tool import Tool

logger = logging.getLogger(__name__)


# TODO (sjr) Probably will move this stuff to results sub-package
class NscRayTraceOutput:
    """Results from the execution of :meth:`.NscRayTraceTool.run`."""

    def __init__(self, opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh):
        """Construct the output."""
        # TODO (sjr) Change these to Quantity in units of the system Source Units
        self.__total_ray_energy = float(total_ray_energy)
        self.__dead_ray_errors = float(dead_ray_errors)
        self.__dead_ray_thresh = float(dead_ray_thresh)

        self._opsys = weakref.ref(opsys)

    @property
    def lost_energy(self):
        """Lost energy from terminated rays."""
        return self.__dead_ray_errors

    @property
    def lost_thresh(self):
        """Threshold for terminated ray energy."""
        return self.__dead_ray_thresh

    @property
    def total_energy(self):
        """Total energy of all traced rays."""
        return self.__total_ray_energy


class NscRayTraceZRDOutput(NscRayTraceOutput):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace produced a ZRD file."""

    # TODO (sjr) There is opportunity here to add convenience methods to read from the
    #            ZRD file. Will have to revisit this when implementing ZRD reader wrappers.

    def __init__(self, opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh, zrd_file: Path):
        """Construct the output."""
        super().__init__(opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh)
        self.__zrd_file = zrd_file

    @property
    def zrd_file(self) -> Path:
        """The path of the generated ZRD file."""
        return self.__zrd_file

    @contextmanager
    def open_zrd(self, show_progress: bool = False):
        """Read the :attr:`.NscRayTraceZRDOutput.zrd_file` in a context-managed block.

        This is a convenience method which will automatically open, and manage, a new
        :class:`.RayDatabaseReaderTool`, set its :attr:`.RayDatabaseReaderTool.zrd_file`
        setting to the ZRD file associated with this object, then yield the return of
        :meth:`RayDatabaseReaderTool.run`.

        As such, one can then read the rays from a generated ZRD file with this simple
        pattern:

        .. code:: python

            # Run a NSC Ray Trace, producing a ZRD file with default name, then
            # read rays from this file using the open_zrd method of this class
            with opsys.tools.run_nsc_ray_trace_zrd().open_zrd() as zrd_file:
                for ray in zrd_file: # iterate over generator of all rays
                    for seg in ray:  # iterate over generator of each segment
                        print(seg)

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False
        """
        from .. import _SESSION

        with _SESSION.zos.tools.nsc.open_zrd_reader(self._opsys()) as zrd_reader:
            zrd_reader.zrd_file = self.zrd_file

            yield zrd_reader.run(show_progress=show_progress)

    def read_all_rays(self, show_progress: bool = False):
        """Read all the rays from the :attr:`.NscRayTraceZRDOutput.zrd_file`.

        .. warning::

            This will attempt to read *all* the rays into memory at once. If the ZRD file is very
            large then this may fail or result in a degradation in system performance.

            Consider using :meth:`.ZRDResultsReader.read` instead for very large files, where you
            can specify the number of rays or amount of memory to read per call to this method.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False

        Returns
        -------
        data : :class:`.StructuredZRDRayData`
            An object containing all of the ray data.
        """
        with self.open_zrd(show_progress) as zrd_file:
            return zrd_file.read_all()


class NscRayTraceSourceOutput(NscRayTraceOutput):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace produced a "source" file."""

    def __init__(
        self, opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh, source_file: Path
    ):
        """Construct the output."""
        super().__init__(opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh)
        self.__source_file = source_file

    @property
    def source_file(self) -> Path:
        """The path of the generated source file."""
        return self.__source_file


class NscRayTraceTool(Tool):
    """A non-sequential ray trace tool."""

    _setting_aliases = {
        **Tool._setting_aliases,
        **{
            "num_cores": "NumberOfCores",
            "use_pol": "UsePolarization",
            "ignore_err": "IgnoreErrors",
            "split_rays": "SplitNSCRays",
            "scatter_rays": "ScatterNSCRays",
            "save_rays": "SaveRays",
            "rayfile": "SaveRaysFile",
            "save_paths": "SavePaths",
            "pathfile": "SavePathsFile",
            "zrd_format": "ZRDFormat",
            "ray_filter": "Filter",
        },
    }

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.NSCRayTrace, opsys)

    @property
    def num_cores(self) -> int:
        """Number of CPU cores to use."""
        return int(self.get("num_cores"))

    @num_cores.setter
    def num_cores(self, value: int | Literal["auto"]):
        self.settings(num_cores=value)

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered for the ray tracing."""
        return self.get("use_pol")

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings(use_pol=value)

    @property
    def ignore_err(self) -> bool:
        """Whether errors generated by ray tracing are ignored."""
        return self.get("ignore_err")

    @ignore_err.setter
    def ignore_err(self, value: bool):
        self.settings(ignore_err=value)

    @property
    def split_rays(self) -> bool:
        """Whether rays will split according to the interface properties."""
        return self.get("split_rays")

    @split_rays.setter
    def split_rays(self, value: bool):
        self.settings(split_rays=value)

    @property
    def scatter_rays(self) -> bool:
        """Whether rays will scatter according to the scatter properties of the interface."""
        return self.get("scatter_rays")

    @scatter_rays.setter
    def scatter_rays(self, value: bool):
        self.settings(scatter_rays=value)

    @property
    def rayfile(self) -> ZRDFileOption | SourceFileOption:
        """Optional file to which ray data will be saved."""
        filename = self.get("rayfile")
        if Path(filename).suffix.casefold() == ".zrd":
            return ZRDFileOption(filename, self.zrd_format)
        return SourceFileOption(filename, SourceFileOption.extract_object_num(filename))

    @rayfile.setter
    def rayfile(self, value: str | bool | ZRDFileOption | SourceFileOption):
        self.settings(rayfile=value)

    @property
    def is_save_rays_on(self) -> bool:
        """Whether ray saving, to the optional :attr:`.NscRayTraceTool.rayfile`, is enabled."""
        return self.get("save_rays")

    @property
    def pathfile(self) -> str:
        """Optional file to which ray path data will be saved."""
        return self.get("pathfile")

    @pathfile.setter
    def pathfile(self, value: str | bool):
        self.settings(pathfile=value)

    @property
    def is_save_paths_on(self) -> bool:
        """Whether ray path saving, to the optional :attr:`.NscRayTraceTool.pathfile`, is enabled."""
        return self.get("save_paths")

    @property
    def zrd_format(self) -> ZRDFormatType:
        """The format of the generated :attr:`.NscRayTraceTool.rayfile` if it's a ZRD file."""
        return ZRDFormatType(int(self.get("zrd_format")))

    @zrd_format.setter
    def zrd_format(self, value: ZRDFormatType):
        rayfile = self.rayfile
        if not isinstance(rayfile, ZRDFileOption):
            raise ValueError()

        self.rayfile = ZRDFileOption(rayfile.filename, value)

    @property
    def ray_filter(self) -> str:
        """Optional filter to apply to ray trees when saving rays."""
        return self.get("ray_filter")

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings(ray_filter=value)

    def __make_kwargs(
        self,
        num_cores: int | Literal["auto"] = None,
        use_pol: bool = None,
        ignore_err: bool = None,
        split_rays: bool = None,
        scatter_rays: bool = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = None,
        pathfile: str | bool = None,
        ray_filter: str = None,
    ):
        """Validate and pre-process kwargs to pass to base methods."""

        def _validate_num_cores(value):
            if isinstance(value, str) and value.casefold() == "auto":
                return os.cpu_count()

            if not isinstance(value, numbers.Integral) or value <= 0:
                raise ValueError(
                    f"Invalid value ({value}) for num_cores, must be either 'auto' "
                    "or a positive integer."
                )
            return value

        def _validate_rayfile(value):
            if not value:
                return None

            default_zrd_file = self.opsys.filepath.with_suffix(".ZRD").name
            if isinstance(value, bool):
                return default_zrd_file
            if isinstance(value, ZRDFileOption):
                return value.filename or default_zrd_file
            if isinstance(value, SourceFileOption):
                return value.filename
            if isinstance(value, str):
                if value.casefold() == "default":
                    return default_zrd_file

                if has_path(value):
                    raise ValueError()

                obj_num = SourceFileOption.extract_object_num(value)
                if obj_num is not None:
                    # TODO (sjr) More validation of obj_num, this requires NscSystem to be
                    #            more developed as need to check against NscObject type.
                    if obj_num < 0 or obj_num > self.opsys.num_objects:
                        raise ValueError()

                    if ext := Path(value).suffix:
                        expect = (".dat", ".sdf", ".tm25ray")
                        if ext.casefold() not in expect:
                            if ext.casefold() == ".zrd":
                                msg = "Invalid type for file, use ZRDFileOption for ZRD file arguments"
                            else:
                                msg = f"Invalid file extension '{ext}', expected one of {expect}"
                            raise ValueError(msg)
                    return value

                return Path(value).with_suffix(".ZRD").name

            raise TypeError()

        def _validate_pathfile(value):
            if not value:
                return None

            if isinstance(value, str):
                if value.casefold() == "default":
                    return self.opsys.filepath.with_suffix(".PAF").name

                if has_path(value):
                    raise ValueError()

                return Path(value).with_suffix(".PAF").name

            raise TypeError()

        kwargs = _generate_settings(
            num_cores=(num_cores, _validate_num_cores),
            use_pol=use_pol,
            ignore_err=ignore_err,
            split_rays=split_rays,
            scatter_rays=scatter_rays,
            rayfile=(rayfile, _validate_rayfile),
            pathfile=(pathfile, _validate_pathfile),
            ray_filter=ray_filter,
        )

        if kwargs.get("split_rays"):
            if not kwargs.get("use_pol", self.use_pol):
                logger.info("Switching polarization on as ray splitting has been enabled.")
                kwargs["use_pol"] = True

        if kwargs.get("rayfile"):  # ray-file was given, need to switch on save rays setting
            kwargs["save_rays"] = True
        else:
            # a ray-file argument was given, but it evaluates to False so switch off save rays
            if rayfile is not None and not rayfile:
                kwargs["save_rays"] = False

        # Check if we are saving rays to a ZRD file...
        if kwargs.get("save_rays") and Path(kwargs.get("rayfile")).suffix.casefold() == ".zrd":
            # ... and grab the ZRD format type if specified
            if isinstance(rayfile, ZRDFileOption):
                kwargs["zrd_format"] = rayfile.format_type

        if kwargs.get("pathfile"):
            kwargs["save_paths"] = True
        else:
            if pathfile is not None and not pathfile:
                kwargs["save_paths"] = False

        if kwargs.get("ray_filter") and not kwargs.get("save_rays", self.is_save_rays_on):
            warnings.warn(
                f"Ignoring specified ray_filter '{ray_filter}' as saving rays is switched off."
            )

        return kwargs

    def append_rayfile_name(self, extra: str):
        """Append some extra text to the :attr:`.NscRayTraceTool.rayfile` name.

        Parameters
        ----------
        extra : str
            Additional text to append to rayfile name.
        """
        name, ext = os.path.splitext(self.rayfile.filename)
        self.rayfile = f"{name}{extra}.{ext}"

    # TODO (sjr) Add *args to this to allow specific detectors to be cleared
    def clear_detectors(self):
        """Reset all pixels in all detectors (in the system) to zero energy."""
        self.TheTool.ClearDetectors(0)

    def clear_random_seed(self):
        """Clear any previously set random seed, so that each new ray trace uses new seed value."""
        self.TheTool.ResetRandomSeed()

    def run(
        self,
        # TODO (sjr) Add "auto" option for show_progress here, which will set show_progress
        #            to true if there are enough rays in the system
        show_progress: bool = False,
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = None,
        use_pol: bool = None,
        ignore_err: bool = None,
        split_rays: bool = None,
        scatter_rays: bool = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = None,
        pathfile: str | bool = None,
        ray_filter: str = None,
    ):
        """Execute the NSC Ray Trace with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.NscRayTraceTool.settings`
        method, or the corresponding properties of this class.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the NSC Ray Trace progress.

            Default: False

        clear_detectors : bool
            Whether to clear detectors before executing the ray trace.

            Default: True

        num_cores : int | Literal["auto"]
            Number of CPU cores to use for the ray trace.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.num_cores` is used.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.use_pol` is used.

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.ignore_err` is used.

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.split_rays` is used.

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.scatter_rays` is used.

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.rayfile` is used.

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.pathfile` is used.

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None, such that the current value as given by :attr:`.NscRayTraceTool.ray_filter` is used.

        Returns
        -------
        out : :class:`NscRayTraceOutput` | :class:`NscRayTraceZRDOutput` | :class:`NscRayTraceSourceOutput`
            Output object containing information about the ray trace.
        """
        if clear_detectors:
            self.clear_detectors()

        with super().temp_settings(
            **self.__make_kwargs(
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            )
        ):
            saving_rays = self.is_save_rays_on
            rayfile = self.rayfile
            self._base_run_block(show_progress)

        if not saving_rays:
            return NscRayTraceOutput(
                self.opsys,
                self.TheTool.GetTotalRayEnergy(),
                self.TheTool.DeadRayErrors,
                self.TheTool.DeadRayThreshold,
            )

        if isinstance(rayfile, ZRDFileOption):
            return NscRayTraceZRDOutput(
                self.opsys,
                self.TheTool.GetTotalRayEnergy(),
                self.TheTool.DeadRayErrors,
                self.TheTool.DeadRayThreshold,
                self.opsys.filepath.parent / rayfile.filename,
            )

        # TODO (sjr) File will get put into "<objects>/Sources/Source Files" in this case, so
        #            need to grab that path somehow and pre-pend it to rayfile.name like above
        return NscRayTraceSourceOutput(
            self.opsys,
            self.TheTool.GetTotalRayEnergy(),
            self.TheTool.DeadRayErrors,
            self.TheTool.DeadRayThreshold,
            rayfile.filename,
        )

    def settings(
        self,
        num_cores: int | Literal["auto"] = None,
        use_pol: bool = None,
        ignore_err: bool = None,
        split_rays: bool = None,
        scatter_rays: bool = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = None,
        pathfile: str | bool = None,
        ray_filter: str = None,
    ) -> dict[str]:
        """Specify / retrieve values for the NSC Ray Trace settings.

        Parameters
        ----------
        num_cores : int | Literal["auto"]
            Number of CPU cores to use for the ray trace.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: None, meaning this setting will not updated.

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: None, meaning this setting will not updated.

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: None, meaning this setting will not updated.

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: None, meaning this setting will not updated.

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: None, meaning this setting will not updated.

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: None, meaning this setting will not updated.

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        return super().settings(
            **self.__make_kwargs(
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            )
        )

    def set_random_seed(self, seed: int):
        """Set a specific random `seed`, in order to trace a reproducible set of rays.

        Parameters
        ----------
        seed : int
            A non-zero seed value.
        """
        self.TheTool.SetRandomSeed(seed)

    @contextmanager
    def temp_settings(
        self,
        num_cores: int | Literal["auto"] = None,
        use_pol: bool = None,
        ignore_err: bool = None,
        split_rays: bool = None,
        scatter_rays: bool = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = None,
        pathfile: str | bool = None,
        ray_filter: str = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        num_cores : int | Literal["auto"]
            Number of CPU cores to use for the ray trace.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: None, meaning this setting will not updated.

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: None, meaning this setting will not updated.

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: None, meaning this setting will not updated.

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: None, meaning this setting will not updated.

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: None, meaning this setting will not updated.

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: None, meaning this setting will not updated.

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            **self.__make_kwargs(
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            )
        ):
            yield
