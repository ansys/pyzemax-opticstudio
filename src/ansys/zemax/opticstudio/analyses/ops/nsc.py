"""Non-sequential analysis launchers and executors."""

from typing import Literal

from ansys.zemax.opticstudio.results.outputs.analyses.coatings import (
    NSCAbsorptionVsAngleOutput,
    NSCAbsorptionVsWavelengthOutput,
    NSCReflectionVsAngleOutput,
    NSCReflectionVsWavelengthOutput,
    NSCTransmissionVsAngleOutput,
    NSCTransmissionVsWavelengthOutput,
)

from ...opsys import NscSystem
from ...sysdata.wavelength import Wavelength
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..coatings import (
    NSCAbsorptionVsAngleAnalysis,
    NSCAbsorptionVsAngleOutput,
    NSCAbsorptionVsWavelengthAnalysis,
    NSCAbsorptionVsWavelengthOutput,
    NSCReflectionVsAngleAnalysis,
    NSCReflectionVsAngleOutput,
    NSCReflectionVsWavelengthAnalysis,
    NSCReflectionVsWavelengthOutput,
    NSCTransmissionVsAngleAnalysis,
    NSCTransmissionVsAngleOutput,
    NSCTransmissionVsWavelengthAnalysis,
    NSCTransmissionVsWavelengthOutput,
)
from ..nscsurf import _TY_SAMPLING, NscSurfaceSagAnalysis
from .base import Analyses, SystemAnalyses


class NscAnalyses(Analyses):
    """An interface through which to open and run non-sequential mode analyses."""

    #### Coating RTA #####
    @staticmethod
    def open_coating_reflection_vs_angle(opsys: NscSystem | str | None = None) -> NSCReflectionVsAngleAnalysis:
        """Open a new Coating RTA - Reflection vs Angle analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NSCReflectionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return NSCReflectionVsAngleAnalysis(opsys)

    @classmethod
    def run_coating_reflection_vs_angle(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        wave: Wavelength | int | str = "primary",
        min_angle: float = 0,
        max_angle: float = 90,
        **_,
    ) -> NSCReflectionVsAngleOutput:
        """Execute a new Coating RTA - Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str, optional
            The name to give to the analysis results. If not given, then a default name will be assigned.

        show_progress : bool
            Whether to show a progress bar during analysis execution.

            Default: False

        object_id : int
            Object ID for which to compute the reflection vs angle data.

            Default: 1

        face_id : int
            Face ID for which to compute the reflection vs angle data.

            Default: 1

        wave : :class:`.Wavelength` | int | str
            Wavelength for which to compute the reflection vs angle data. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding to a wavelength
            alias / name.

            Default: "primary", such that the primary wavelength in the system is used.

        min_angle : float
            Minimum angle of incidence in degrees. Must be in [0, 90].

            Default: 0

        max_angle : float
            Maximum angle of incidence in degrees. Must be in [0, 90].

            Default: 90

        Returns
        -------
        out : :class:`.NSCReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_reflection_vs_angle(opsys) as an:
            return an.run(
                name=name,
                show_progress=show_progress,
                object_id=object_id,
                face_id=face_id,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            )

    @staticmethod
    def open_coating_transmission_vs_angle(opsys: NscSystem | str | None = None) -> NSCTransmissionVsAngleAnalysis:
        """Open a new Coating RTA - Transmission vs Angle analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NSCTransmissionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return NSCTransmissionVsAngleAnalysis(opsys)

    @classmethod
    def run_coating_transmission_vs_angle(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        wave: Wavelength | int | str = "primary",
        min_angle: float = 0,
        max_angle: float = 90,
        **_,
    ) -> NSCTransmissionVsAngleOutput:
        """Execute a new Coating RTA - Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str, optional
            The name to give to the analysis results. If not given, then a default name will be assigned.

        show_progress : bool
            Whether to show a progress bar during analysis execution.

            Default: False

        object_id : int
            Object ID for which to compute the transmission vs angle data.

            Default: 1

        face_id : int
            Face ID for which to compute the transmission vs angle data.

            Default: 1

        wave : :class:`.Wavelength` | int | str
            Wavelength for which to compute the transmission vs angle data. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding to a wavelength
            alias / name.

            Default: "primary", such that the primary wavelength in the system is used.

        min_angle : float
            Minimum angle of incidence in degrees. Must be in [0, 90].

            Default: 0

        max_angle : float
            Maximum angle of incidence in degrees. Must be in [0, 90].

            Default: 90

        Returns
        -------
        out : :class:`.NSCTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_transmission_vs_angle(opsys) as an:
            return an.run(
                name=name,
                show_progress=show_progress,
                object_id=object_id,
                face_id=face_id,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            )

    @staticmethod
    def open_coating_absorption_vs_angle(opsys: NscSystem | str | None = None) -> NSCAbsorptionVsAngleAnalysis:
        """Open a new Coating RTA - Absorption vs Angle analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NSCAbsorptionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return NSCAbsorptionVsAngleAnalysis(opsys)

    @classmethod
    def run_coating_absorption_vs_angle(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        wave: Wavelength | int | str = "primary",
        min_angle: float = 0,
        max_angle: float = 90,
        **_,
    ) -> NSCAbsorptionVsAngleOutput:
        """Execute a new Coating RTA - Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str, optional
            The name to give to the analysis results. If not given, then a default name will be assigned.

        show_progress : bool
            Whether to show a progress bar during analysis execution.

            Default: False

        object_id : int
            Object ID for which to compute the absorption vs angle data.

            Default: 1

        face_id : int
            Face ID for which to compute the absorption vs angle data.

            Default: 1

        wave : :class:`.Wavelength` | int | str
            Wavelength for which to compute the absorption vs angle data. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding to a wavelength
            alias / name.

            Default: "primary", such that the primary wavelength in the system is used.

        min_angle : float
            Minimum angle of incidence in degrees. Must be in [0, 90].

            Default: 0

        max_angle : float
            Maximum angle of incidence in degrees. Must be in [0, 90].

            Default: 90

        Returns
        -------
        out : :class:`.NSCAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_absorption_vs_angle(opsys) as an:
            return an.run(
                name=name,
                show_progress=show_progress,
                object_id=object_id,
                face_id=face_id,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            )

    @staticmethod
    def open_coating_reflection_vs_wavelength(
        opsys: NscSystem | str | None = None,
    ) -> NSCReflectionVsWavelengthAnalysis:
        """Open a new Coating RTA - Reflection vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NSCReflectionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return NSCReflectionVsWavelengthAnalysis(opsys)

    @classmethod
    def run_coating_reflection_vs_wavelength(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        min_wave: float = 0.4,
        max_wave: float = 0.7,
        angle: float = 0,
        **_,
    ) -> NSCReflectionVsWavelengthOutput:
        """Execute a new Coating RTA - Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str, optional
            The name to give to the analysis results. If not given, then a default name will be assigned.

        show_progress : bool
            Whether to show a progress bar during analysis execution.

            Default: False

        object_id : int
            Object ID for which to compute the reflection vs wavelength data.

            Default: 1

        face_id : int
            Face ID for which to compute the reflection vs wavelength data.

            Default: 1

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.4

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.7

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: 0

        Returns
        -------
        out : :class:`.NSCReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_reflection_vs_wavelength(opsys) as an:
            return an.run(
                name=name,
                show_progress=show_progress,
                object_id=object_id,
                face_id=face_id,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            )

    @staticmethod
    def open_coating_transmission_vs_wavelength(
        opsys: NscSystem | str | None = None,
    ) -> NSCTransmissionVsWavelengthAnalysis:
        """Open a new Coating RTA - Transmission vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NSCTransmissionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return NSCTransmissionVsWavelengthAnalysis(opsys)

    @classmethod
    def run_coating_transmission_vs_wavelength(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        min_wave: float = 0.4,
        max_wave: float = 0.7,
        angle: float = 0,
        **_,
    ) -> NSCTransmissionVsWavelengthOutput:
        """Execute a new Coating RTA - Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str, optional
            The name to give to the analysis results. If not given, then a default name will be assigned.

        show_progress : bool
            Whether to show a progress bar during analysis execution.

            Default: False

        object_id : int
            Object ID for which to compute the transmission vs wavelength data.

            Default: 1

        face_id : int
            Face ID for which to compute the transmission vs wavelength data.

            Default: 1

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.4

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.7

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: 0

        Returns
        -------
        out : :class:`.NSCTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_transmission_vs_wavelength(opsys) as an:
            return an.run(
                name=name,
                show_progress=show_progress,
                object_id=object_id,
                face_id=face_id,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            )

    @staticmethod
    def open_coating_absorption_vs_wavelength(
        opsys: NscSystem | str | None = None,
    ) -> NSCAbsorptionVsWavelengthAnalysis:
        """Open a new Coating RTA - Absorption vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NSCAbsorptionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return NSCAbsorptionVsWavelengthAnalysis(opsys)

    @classmethod
    def run_coating_absorption_vs_wavelength(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        min_wave: float = 0.4,
        max_wave: float = 0.7,
        angle: float = 0,
        **_,
    ) -> NSCAbsorptionVsWavelengthOutput:
        """Execute a new Coating RTA - Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str, optional
            The name to give to the analysis results. If not given, then a default name will be assigned.

        show_progress : bool
            Whether to show a progress bar during analysis execution.

            Default: False

        object_id : int
            Object ID for which to compute the absorption vs wavelength data.

            Default: 1

        face_id : int
            Face ID for which to compute the absorption vs wavelength data.

            Default: 1

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.4

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.7

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: 0

        Returns
        -------
        out : :class:`.NSCAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_absorption_vs_wavelength(opsys) as an:
            return an.run(
                name=name,
                show_progress=show_progress,
                object_id=object_id,
                face_id=face_id,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            )

    @staticmethod
    def open_nsc_surface_sag(opsys: NscSystem | str | None = None):
        """Open a new NSC Surface Sag analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

        Returns
        -------
        analysis : :class:`.NscSurfaceSagAnalysis`
            The newly instantiated analysis object.

        Examples
        --------
        Open a NSC Surface Sag analysis, execute it with different removal options, and close automatically:

        .. code:: python

            with zos.analyses.open_nsc_surface_sag(nsq_sys) as nsc_sag_an:
                # set some "global" settings for the analysis, to be commonly used
                # for each execution below (unless overridden)
                nsc_sag_an.settings(obj=2, face=1, sampling="513x513")

                # make a Solution object to store analysis results in
                soln = nsc_sag_an.attach_solution(name="Sag Removal Types")

                # run the analysis, removing base RoC from sag data; label output as "Base Radius"
                nsc_sag_an.run("Base Radius", remove="base")

                # temporary settings block, everything inside here will use BFS removal
                with nsc_sag_an.temp_settings(remove="bfs"):
                    nsc_sag_an.run("BFS Min Vol", bfs_option="vol")
                    nsc_sag_an.run("BFS Min Vol (reverse)", bfs_option="vol", bfs_reverse=True)
                    nsc_sag_an.run("BFS RMS", bfs_option="rms")

            # Can now use soln object to get results from each execution
        """
        return NscSurfaceSagAnalysis(opsys)

    @classmethod
    def run_nsc_surface_sag(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        obj: int | None = None,
        face: int | None = None,
        sampling: _TY_SAMPLING = "129x129",
        mode: Literal["surface", "x", "y"] = "surface",
        offset: ConvertableToRealScalarQuantityTy = 0.0,
        width: ConvertableToRealScalarQuantityTy = 0.0,
        rotation: ConvertableToRealScalarQuantityTy = 0.0,
        xdec: ConvertableToRealScalarQuantityTy = 0.0,
        ydec: ConvertableToRealScalarQuantityTy = 0.0,
        keep_tilt: bool = False,
        remove: Literal["base", "bfs", "average", "min"] | None | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool = False,
    ):
        """Execute a new NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        obj : int
            Object number.

            Default: None, such that the first valid NSC object in the system is used.

        face : int
            Face number of the object to analyse.

            Default: None, such that the first valid face of `obj` is used.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: "129x129"

        mode : Literal["surface", "x", "y"]
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: "surface"

        offset : :class:`pint.Quantity` | float | str
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | str
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | str
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | str
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | str
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : Literal["base", "bfs", "average", "min"]
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None

        bfs_option : Literal["vol", "rms", "rms + offset"]
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: False

        Returns
        -------
        out : :class:`.BaseOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_nsc_surface_sag(opsys) as an:
            return an.run(
                name=name,
                obj=obj,
                face=face,
                sampling=sampling,
                mode=mode,
                offset=offset,
                width=width,
                rotation=rotation,
                xdec=xdec,
                ydec=ydec,
                keep_tilt=keep_tilt,
                remove=remove,
                bfs_option=bfs_option,
                bfs_reverse=bfs_reverse,
                probe_offset=probe_offset,
                keep_zrd=keep_zrd,
            )


class NscSystemAnalyses(SystemAnalyses):
    """An interface through which to open and run non-sequential mode analyses on a specific system."""

    def __init__(self, opsys: NscSystem):
        """Construct an interface instance for a specific optical system."""
        super().__init__(opsys)

    ##### Coating RTA #####
    def open_coating_reflection_vs_angle(self) -> NSCReflectionVsAngleAnalysis:
        """Open a new Coating RTA - Reflection vs Angle analysis.

        Returns
        -------
        analysis : :class:`.NSCReflectionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_coating_reflection_vs_angle(self.opsys)

    def run_coating_reflection_vs_angle(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        wave: Wavelength | int | str = "primary",
        min_angle: float = 0,
        max_angle: float = 90,
        **_,
    ) -> NSCReflectionVsAngleOutput:
        """Execute a new Coating RTA - Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            The name of the analysis.

            Default: None, such that a default name is used.

        show_progress : bool
            Whether to display a progress bar during the analysis execution.

            Default: False

        object_id : int
            The object ID to be used in the calculation.

            Default: 1

        face_id : int
            The face ID to be used in the calculation.

            Default: 1

        wave : :class:`.Wavelength` | int | str
            The wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: "primary", such that the primary wavelength in the system is used.

        min_angle : float
            The minimum angle of incidence in degrees. Must be in [0, 90].

            Default: 0

        max_angle : float
            The maximum angle of incidence in degrees. Must be in [0, 90].

            Default: 90

        Returns
        -------
        out : :class:`.NSCReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_coating_reflection_vs_angle(
            self.opsys,
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
        )

    def open_coating_transmission_vs_angle(self) -> NSCTransmissionVsAngleAnalysis:
        """Open a new Coating RTA - Transmission vs Angle analysis.

        Returns
        -------
        analysis : :class:`.NSCTransmissionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_coating_transmission_vs_angle(self.opsys)

    def run_coating_transmission_vs_angle(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        wave: Wavelength | int | str = "primary",
        min_angle: float = 0,
        max_angle: float = 90,
        **_,
    ) -> NSCTransmissionVsAngleOutput:
        """Execute a new Coating RTA - Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            The name of the analysis.

            Default: None, such that a default name is used.

        show_progress : bool
            Whether to display a progress bar during the analysis execution.

            Default: False

        object_id : int
            The object ID to be used in the calculation.

            Default: 1

        face_id : int
            The face ID to be used in the calculation.

            Default: 1

        wave : :class:`.Wavelength` | int | str
            The wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: "primary", such that the primary wavelength in the system is used.

        min_angle : float
            The minimum angle of incidence in degrees. Must be in [0, 90].

            Default: 0

        max_angle : float
            The maximum angle of incidence in degrees. Must be in [0, 90].

            Default: 90

        Returns
        -------
        out : :class:`.NSCTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_coating_transmission_vs_angle(
            self.opsys,
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
        )

    def open_coating_absorption_vs_angle(self) -> NSCAbsorptionVsAngleAnalysis:
        """Open a new Coating RTA - Absorption vs Angle analysis.

        Returns
        -------
        analysis : :class:`.NSCAbsorptionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_coating_absorption_vs_angle(self.opsys)

    def run_coating_absorption_vs_angle(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        wave: Wavelength | int | str = "primary",
        min_angle: float = 0,
        max_angle: float = 90,
        **_,
    ) -> NSCAbsorptionVsAngleOutput:
        """Execute a new Coating RTA - Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            The name of the analysis.

            Default: None, such that a default name is used.

        show_progress : bool
            Whether to display a progress bar during the analysis execution.

            Default: False

        object_id : int
            The object ID to be used in the calculation.

            Default: 1

        face_id : int
            The face ID to be used in the calculation.

            Default: 1

        wave : :class:`.Wavelength` | int | str
            The wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: "primary", such that the primary wavelength in the system is used.

        min_angle : float
            The minimum angle of incidence in degrees. Must be in [0, 90].

            Default: 0

        max_angle : float
            The maximum angle of incidence in degrees. Must be in [0, 90].

            Default: 90

        Returns
        -------
        out : :class:`.NSCAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_coating_absorption_vs_angle(
            self.opsys,
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
        )

    def open_coating_reflection_vs_wavelength(self) -> NSCReflectionVsWavelengthAnalysis:
        """Open a new Coating RTA - Reflection vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.NSCReflectionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_coating_reflection_vs_wavelength(self.opsys)

    def run_coating_reflection_vs_wavelength(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        min_wave: float = 0.4,
        max_wave: float = 0.7,
        angle: float = 0,
        **_,
    ) -> NSCReflectionVsWavelengthOutput:
        """Execute a new Coating RTA - Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            The name of the analysis.

            Default: None, such that a default name is used.

        show_progress : bool
            Whether to display a progress bar during the analysis execution.

            Default: False

        object_id : int
            The object ID to be used in the calculation.

            Default: 1

        face_id : int
            The face ID to be used in the calculation.

            Default: 1

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.4

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.7

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: 0

        Returns
        -------
        out : :class:`.NSCReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_coating_reflection_vs_wavelength(
            self.opsys,
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
        )

    def open_coating_transmission_vs_wavelength(self) -> NSCTransmissionVsWavelengthAnalysis:
        """Open a new Coating RTA - Transmission vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.NSCTransmissionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_coating_transmission_vs_wavelength(self.opsys)

    def run_coating_transmission_vs_wavelength(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        min_wave: float = 0.4,
        max_wave: float = 0.7,
        angle: float = 0,
        **_,
    ) -> NSCTransmissionVsWavelengthOutput:
        """Execute a new Coating RTA - Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            The name of the analysis.

            Default: None, such that a default name is used.

        show_progress : bool
            Whether to display a progress bar during the analysis execution.

            Default: False

        object_id : int
            The object ID to be used in the calculation.

            Default: 1

        face_id : int
            The face ID to be used in the calculation.

            Default: 1

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.4

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.7

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: 0

        Returns
        -------
        out : :class:`.NSCTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_coating_transmission_vs_wavelength(
            self.opsys,
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
        )

    def open_coating_absorption_vs_wavelength(self) -> NSCAbsorptionVsWavelengthAnalysis:
        """Open a new Coating RTA - Absorption vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.NSCAbsorptionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_coating_absorption_vs_wavelength(self.opsys)

    def run_coating_absorption_vs_wavelength(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int = 1,
        face_id: int = 1,
        min_wave: float = 0.4,
        max_wave: float = 0.7,
        angle: float = 0,
        **_,
    ) -> NSCAbsorptionVsWavelengthOutput:
        """Execute a new Coating RTA - Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            The name of the analysis.

            Default: None, such that a default name is used.

        show_progress : bool
            Whether to display a progress bar during the analysis execution.

            Default: False

        object_id : int
            The object ID to be used in the calculation.

            Default: 1

        face_id : int
            The face ID to be used in the calculation.

            Default: 1

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.4

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: 0.7

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: 0

        Returns
        -------
        out : :class:`.NSCAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_coating_absorption_vs_wavelength(
            self.opsys,
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
        )

    def open_nsc_surface_sag(self):
        """Open a new NSC Surface Sag analysis.

        Returns
        -------
        analysis : :class:`.NscSurfaceSagAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_nsc_surface_sag(self.opsys)

    def run_nsc_surface_sag(
        self,
        name: str | None = None,
        *,
        obj: int | None = None,
        face: int | None = None,
        sampling: _TY_SAMPLING = "129x129",
        mode: Literal["surface", "x", "y"] = "surface",
        offset: ConvertableToRealScalarQuantityTy = 0.0,
        width: ConvertableToRealScalarQuantityTy = 0.0,
        rotation: ConvertableToRealScalarQuantityTy = 0.0,
        xdec: ConvertableToRealScalarQuantityTy = 0.0,
        ydec: ConvertableToRealScalarQuantityTy = 0.0,
        keep_tilt: bool = False,
        remove: Literal["base", "bfs", "average", "min"] | None | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool = False,
    ):
        """Execute a new NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
        obj : int
            Object number.

            Default: None, such that the first valid NSC object in the system is used.

        face : int
            Face number of the object to analyse.

            Default: None, such that the first valid face of `obj` is used.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: "129x129"

        mode : Literal["surface", "x", "y"]
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: "surface"

        offset : :class:`pint.Quantity` | float | str
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | str
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | str
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | str
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | str
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : Literal["base", "bfs", "average", "min"]
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None

        bfs_option : Literal["vol", "rms", "rms + offset"]
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: False

        Returns
        -------
        out : :class:`.BaseOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_nsc_surface_sag(
            self.opsys,
            name=name,
            obj=obj,
            face=face,
            sampling=sampling,
            mode=mode,
            offset=offset,
            width=width,
            rotation=rotation,
            xdec=xdec,
            ydec=ydec,
            keep_tilt=keep_tilt,
            remove=remove,
            bfs_option=bfs_option,
            bfs_reverse=bfs_reverse,
            probe_offset=probe_offset,
            keep_zrd=keep_zrd,
        )
