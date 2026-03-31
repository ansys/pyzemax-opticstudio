"""Non-sequential tool launchers and executors."""

from typing import Literal, overload

from ...opsys import NscSystem
from ..arghelpers import SourceFileOption, ZRDFileOption
from ..nsc_ray_trace import NscRayTraceOutput, NscRayTraceSourceOutput, NscRayTraceTool, NscRayTraceZRDOutput
from ..zrd_reader import RayDatabaseReaderTool
from .base import SystemTools, Tools


class NscTools(Tools):
    """An interface through which to open and run non-sequential mode tools on any open system."""

    @staticmethod
    def open_nsc_ray_trace(opsys: NscSystem | str | None = None):
        """Open a new NSC Ray Trace tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.NscRayTraceTool`
            The newly instantiated tool object.
        """
        return NscRayTraceTool(opsys)

    # fmt: off
    @overload
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: Literal[False] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceOutput: ...

    @overload
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: ZRDFileOption | Literal[True],
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceZRDOutput: ...

    @overload
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: SourceFileOption,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceSourceOutput: ...

    @overload
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceZRDOutput | NscRayTraceSourceOutput: ...

    @overload
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput: ...
    # fmt: on

    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput:
        """Execute a new NSC Ray Trace with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        show_progress : bool | "auto"
            Whether to display a progress bar of the NSC Ray Trace progress.

            Default: "auto", such that progress only displayed if total number of rays
            to trace is equal to or above threshold of 1E6 rays.

        clear_detectors : bool
            Whether to clear detectors before executing the ray trace.

            Default: True

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace.

            Default: "auto", such that it is set using ``os.cpu_count()``.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: False

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: True

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: False

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: False

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: False

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: False

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None

        Returns
        -------
        out : :class:`NscRayTraceOutput` | :class:`NscRayTraceZRDOutput` | :class:`NscRayTraceSourceOutput`
            Output object containing information about the ray trace.
        """
        with cls.open_nsc_ray_trace(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                clear_detectors=clear_detectors,
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            )

    @staticmethod
    def open_zrd_reader(opsys: NscSystem | str | None = None):
        """Open a new ray database reader tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.NscRayTraceTool`
            The newly instantiated tool object.
        """
        return RayDatabaseReaderTool(opsys)


class NscSystemTools(SystemTools[NscSystem]):
    """An interface through which to open and run non-sequential mode tools on a specific system."""

    def __init__(self, opsys: NscSystem):
        """Construct an interface instance for a specific optical system."""
        super().__init__(opsys)

    def open_nsc_ray_trace(self):
        """Open a new NSC Ray Trace tool.

        Returns
        -------
        tool : :class:`.NscRayTraceTool`
            The newly instantiated tool object.
        """
        return NscTools.open_nsc_ray_trace(self.opsys)

    # fmt: off
    @overload
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: Literal[False] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceOutput: ...

    @overload
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: ZRDFileOption | Literal[True],
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceZRDOutput: ...

    @overload
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: SourceFileOption,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceSourceOutput: ...

    @overload
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceZRDOutput | NscRayTraceSourceOutput: ...

    @overload
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput: ...
    # fmt: on

    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput:
        """Execute a new NSC Ray Trace with the specified settings.

        Parameters
        ----------
        show_progress : bool | "auto"
            Whether to display a progress bar of the NSC Ray Trace progress.

            Default: "auto", such that progress only displayed if total number of rays
            to trace is equal to or above threshold of 1E6 rays.

        clear_detectors : bool
            Whether to clear detectors before executing the ray trace.

            Default: True

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace.

            Default: "auto", such that it is set using ``os.cpu_count()``.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: False

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: True

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: False

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: False

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: False

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: False

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None

        Returns
        -------
        out : :class:`NscRayTraceOutput` | :class:`NscRayTraceZRDOutput` | :class:`NscRayTraceSourceOutput`
            Output object containing information about the ray trace.
        """
        return NscTools.run_nsc_ray_trace(
            self.opsys,
            name=name,
            show_progress=show_progress,
            clear_detectors=clear_detectors,
            num_cores=num_cores,
            use_pol=use_pol,
            ignore_err=ignore_err,
            split_rays=split_rays,
            scatter_rays=scatter_rays,
            rayfile=rayfile,
            pathfile=pathfile,
            ray_filter=ray_filter,
        )

    def open_zrd_reader(self):
        """Open a new ray database reader tool.

        Returns
        -------
        tool : :class:`.NscRayTraceTool`
            The newly instantiated tool object.
        """
        return NscTools.open_zrd_reader(self.opsys)
