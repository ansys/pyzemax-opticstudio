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

"""Non-sequential analysis launchers and executors."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal

from ...nsc_objects import NscObject, NscObjectFace
from ...opsys import NscSystem
from ...opsys.nsc import NscSequenceGroup
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..nscmtf import NscGeometricMtfAnalysis
from ..nscspot import (
    _TY_OBJECT_FACE,
    _TY_PATTERN,
    _TY_REFER_TO,
    _TY_SEQUENCE,
    _TY_WAVELENGTH,
    NscSpotAnalysis,
)
from ..nscsurf import _TY_SAMPLING, NscSurfaceSagAnalysis, NscSurfaceSagCrossAnalysis
from .base import Analyses, SystemAnalyses

if TYPE_CHECKING:
    from ...results.outputs.analyses.mtf import NscGeometricMtfOutput
    from ...results.outputs.analyses.nscspot import NscSpotOutput
    from ...results.outputs.analyses.surface import NscSurfaceSagCrossOutput, NscSurfaceSagOutput


class NscAnalyses(Analyses):
    """An interface through which to open and run non-sequential mode analyses."""

    @staticmethod
    def open_nsc_geometric_mtf(opsys: NscSystem | str | None = None) -> NscGeometricMtfAnalysis:
        """Open a new NSC Geometric MTF analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NscGeometricMtfAnalysis`
            The newly instantiated analysis object.
        """
        return NscGeometricMtfAnalysis(opsys)

    @classmethod
    def run_nsc_geometric_mtf(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        detector: NscObject | str | int = "auto",
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "NscGeometricMtfOutput":
        """Execute a new NSC Geometric MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        detector : :class:`.NscObject` | str | int | {"auto"}
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)
                - the string "auto" to let the analysis automatically select the appropriate detector

            Default: "auto", such that the analysis will automatically select the appropriate detector.

        zrd_file : str | pathlib.Path | None
            ZRD ray database file to use.

            Default: None, which uses the current detector data cached from the last ray trace execution.

        ray_filter : str | None
            Ray filter to apply when reading the `zrd_file`.

            Default: None

        max_freq : :class:`pint.Quantity` | float | int | str | None
            Maximum frequency for the analysis.

            Default: None, such that the analysis determines a suitable maximum frequency automatically.

        Returns
        -------
        out : :class:`.NscGeometricMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_nsc_geometric_mtf(opsys) as an:
            return an.run(
                name=name,
                detector=detector if detector != "auto" else None,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                max_freq=max_freq,
            )

    @staticmethod
    def open_nsc_spot(opsys: NscSystem | str | None = None) -> NscSpotAnalysis:
        """Open a new NSC Spot analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NscSpotAnalysis`
            The newly instantiated analysis object.
        """
        return NscSpotAnalysis(opsys)

    @classmethod
    def run_nsc_spot(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        surf: _TY_OBJECT_FACE = "auto",
        group: NscSequenceGroup | str | int = 1,
        sequence: _TY_SEQUENCE = "all",
        wavelength: _TY_WAVELENGTH = "all",
        ray_density: int = 500,
        pattern: _TY_PATTERN = "dithered",
        refer_to: _TY_REFER_TO = "centroid",
        use_direction_cosines: bool = False,
        use_pol: bool = False,
        scatter_rays: bool = False,
        split_rays: bool | Literal["auto"] = "auto",
    ) -> "NscSpotOutput":
        """Execute a new NSC Spot analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: "auto", such that the analysis will automatically select a suitable face.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:
                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system will be used, regardless of their group membership.

            Default: 1, such that the first sequence group (which will typically be the group with the highest
            average flux if automatic grouping was applied) in the system is used.

        sequence : :class:`.NscSequence` | str | int | {"all"}
            The sequence to use for the analysis.

            This can be given as:
                - a :class:`.NscSequence` instance directly (for example, ``opsys.sequences[1]``)
                - a string representing the sequence name (for example, "SEQ1")
                - an integer sequence number (1-based indexing)

            Default: "all", such that all sequences in the group are used (or all sequences in the system
            if group is "all").

        wavelength : :class:`.Wavelength` | str | int | {"all", "source"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "all", such that all wavelengths in the system are used.

        ray_density : int
            The number of rays to trace per source for the analysis.

            Default: 500

        pattern : {"dithered"}
            The ray pattern to use for the analysis.

            Default: "dithered"

        refer_to : {"centroid", "middle", "vertex"}
            The reference point to use for the analysis.

            Default: "centroid"

        use_direction_cosines : bool
            Whether to use direction cosines for the analysis.

            Default: False

        use_pol : bool
            Whether to enable polarization for the analysis.

            Default: False

        scatter_rays : bool
            Whether to scatter rays for the analysis.

            Default: False

        split_rays : bool | {"auto"}
            Whether to split rays for the analysis. If "auto" is specified, then splitting
            will be automatically enabled if the selected sequence(s) requires splitting.

            Default: "auto"

        Returns
        -------
        out : :class:`.NscSpotOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_nsc_spot(opsys) as an:
            return an.run(
                name=name,
                surf=surf if surf != "auto" else None,
                group=group if sequence == "all" else "all",
                sequence=sequence,
                wavelength=wavelength,
                ray_density=ray_density,
                pattern=pattern,
                refer_to=refer_to,
                use_direction_cosines=use_direction_cosines,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                split_rays=split_rays,
            )

    @staticmethod
    def open_nsc_surface_sag(opsys: NscSystem | str | None = None) -> NscSurfaceSagAnalysis:
        """Open a new NSC Surface Sag analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.NscSurfaceSagAnalysis`
            The newly instantiated analysis object.
        """
        return NscSurfaceSagAnalysis(opsys)

    @classmethod
    def run_nsc_surface_sag(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        surf: _TY_OBJECT_FACE | None = None,
        obj: NscObject | str | int | None = None,
        face: NscObjectFace | str | int | None = None,
        sampling: _TY_SAMPLING = "129x129",
        offset: ConvertableToRealScalarQuantityTy = 0.0,
        width: ConvertableToRealScalarQuantityTy = 0.0,
        rotation: ConvertableToRealScalarQuantityTy = 0.0,
        xdec: ConvertableToRealScalarQuantityTy = 0.0,
        ydec: ConvertableToRealScalarQuantityTy = 0.0,
        keep_tilt: bool = False,
        remove: Literal["base", "bfs", "average", "min"] | None = None,
        bfs_option: Literal["vol", "rms", "rms + offset"] | None = None,
        bfs_reverse: bool | None = None,
        probe_offset: ConvertableToRealScalarQuantityTy | None = None,
        keep_zrd: bool = False,
    ) -> "NscSurfaceSagOutput":
        """Execute a new NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, `obj` and `face` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyse.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None

        bfs_option : {"vol", "rms", "rms + offset"}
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
        out : :class:`.NscSurfaceSagOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_nsc_surface_sag(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                obj=obj,
                face=face,
                sampling=sampling,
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

    @staticmethod
    def open_nsc_surface_sag_cross(opsys: NscSystem | str | None = None) -> NscSurfaceSagCrossAnalysis:
        """Open a new NSC Surface Sag Cross analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

        Returns
        -------
        analysis : :class:`.NscSurfaceSagCrossAnalysis`
            The newly instantiated analysis object.
        """
        return NscSurfaceSagCrossAnalysis(opsys)

    @classmethod
    def run_nsc_surface_sag_cross(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        surf: _TY_OBJECT_FACE | None = None,
        obj: NscObject | str | int | None = None,
        face: NscObjectFace | str | int | None = None,
        sampling: _TY_SAMPLING = "129x129",
        mode: Literal["x", "y"] = "x",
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
    ) -> "NscSurfaceSagCrossOutput":
        """Execute a new NSC Surface Sag Cross analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, `obj` and `face` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyse.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        mode : {"x", "y"}
            Axis along which to sample the surface sag.

            Default: "x"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None

        bfs_option : {"vol", "rms", "rms + offset"}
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
        out : :class:`.NscSurfaceSagCrossOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_nsc_surface_sag_cross(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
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
        """Initialize an interface instance for a specific non-sequential optical system.

        Parameters
        ----------
        opsys : :class:`.NscSystem`
            The non-sequential optical system to associate with this analyses interface.
        """
        super().__init__(opsys)

    def open_nsc_geometric_mtf(self) -> NscGeometricMtfAnalysis:
        """Open a new NSC Geometric MTF analysis.

        Returns
        -------
        analysis : :class:`.NscGeometricMtfAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_nsc_geometric_mtf(self.opsys)

    def run_nsc_geometric_mtf(
        self,
        name: str | None = None,
        *,
        detector: NscObject | str | int = "auto",
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "NscGeometricMtfOutput":
        """Execute a new NSC Geometric MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        detector : :class:`.NscObject` | str | int | {"auto"}
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)
                - the string "auto" to let the analysis automatically select the appropriate detector

            Default: "auto", such that the analysis will automatically select the appropriate detector.

        zrd_file : str | pathlib.Path | None
            ZRD ray database file to use.

            Default: None, which uses the current detector data cached from the last ray trace execution.

        ray_filter : str | None
            Ray filter to apply when reading the `zrd_file`.

            Default: None

        max_freq : :class:`pint.Quantity` | float | int | str | None
            Maximum frequency for the analysis.

            Default: None, such that the analysis determines a suitable maximum frequency automatically.

        Returns
        -------
        out : :class:`.NscGeometricMtfOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_nsc_geometric_mtf(
            self.opsys,
            name=name,
            detector=detector,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            max_freq=max_freq,
        )

    def open_nsc_spot(self) -> NscSpotAnalysis:
        """Open a new NSC Spot analysis.

        Returns
        -------
        analysis : :class:`.NscSpotAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_nsc_spot(self.opsys)

    def run_nsc_spot(
        self,
        name: str | None = None,
        *,
        surf: _TY_OBJECT_FACE = "auto",
        group: NscSequenceGroup | str | int = 1,
        sequence: _TY_SEQUENCE = "all",
        wavelength: _TY_WAVELENGTH = "all",
        ray_density: int = 500,
        pattern: _TY_PATTERN = "dithered",
        refer_to: _TY_REFER_TO = "centroid",
        use_direction_cosines: bool = False,
        use_pol: bool = False,
        scatter_rays: bool = False,
        split_rays: bool | Literal["auto"] = "auto",
    ) -> "NscSpotOutput":
        """Execute a new NSC Spot analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: "auto", such that the analysis will automatically select a suitable face.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:
                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system will be used, regardless of their group membership.

            Default: 1, such that the first sequence group (which will typically be the group with the highest
            average flux if automatic grouping was applied) in the system is used.

        sequence : :class:`.NscSequence` | str | int | {"all"}
            The sequence to use for the analysis.

            This can be given as:
                - a :class:`.NscSequence` instance directly (for example, ``opsys.sequences[1]``)
                - a string representing the sequence name (for example, "SEQ1")
                - an integer sequence number (1-based indexing)

            Default: "all", such that all sequences in the group are used (or all sequences in the system
            if group is "all").

        wavelength : :class:`.Wavelength` | str | int | {"all", "source"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "all", such that all wavelengths in the system are used.

        ray_density : int
            The number of rays to trace per source for the analysis.

            Default: 500

        pattern : {"dithered"}
            The ray pattern to use for the analysis.

            Default: "dithered"

        refer_to : {"centroid", "middle", "vertex"}
            The reference point to use for the analysis.

            Default: "centroid"

        use_direction_cosines : bool
            Whether to use direction cosines for the analysis.

            Default: False

        use_pol : bool
            Whether to enable polarization for the analysis.

            Default: False

        scatter_rays : bool
            Whether to scatter rays for the analysis.

            Default: False

        split_rays : bool | {"auto"}
            Whether to split rays for the analysis. If "auto" is specified, then splitting
            will be automatically enabled if the selected sequence(s) requires splitting.

            Default: "auto"

        Returns
        -------
        out : :class:`.NscSpotOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_nsc_spot(
            self.opsys,
            name=name,
            surf=surf,
            group=group,
            sequence=sequence,
            wavelength=wavelength,
            ray_density=ray_density,
            pattern=pattern,
            refer_to=refer_to,
            use_direction_cosines=use_direction_cosines,
            use_pol=use_pol,
            scatter_rays=scatter_rays,
            split_rays=split_rays,
        )

    def open_nsc_surface_sag(self) -> NscSurfaceSagAnalysis:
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
        surf: _TY_OBJECT_FACE | None = None,
        obj: NscObject | str | int | None = None,
        face: NscObjectFace | str | int | None = None,
        sampling: _TY_SAMPLING = "129x129",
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
    ) -> "NscSurfaceSagOutput":
        """Execute a new NSC Surface Sag analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, `obj` and `face` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyse.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None

        bfs_option : {"vol", "rms", "rms + offset"}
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
        out : :class:`.NscSurfaceSagOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_nsc_surface_sag(
            self.opsys,
            name=name,
            surf=surf,
            obj=obj,
            face=face,
            sampling=sampling,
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

    def open_nsc_surface_sag_cross(self) -> NscSurfaceSagCrossAnalysis:
        """Open a new NSC Surface Sag Cross analysis.

        Returns
        -------
        analysis : :class:`.NscSurfaceSagCrossAnalysis`
            The newly instantiated analysis object.
        """
        return NscAnalyses.open_nsc_surface_sag_cross(self.opsys)

    def run_nsc_surface_sag_cross(
        self,
        name: str | None = None,
        *,
        surf: _TY_OBJECT_FACE | None = None,
        obj: NscObject | str | int | None = None,
        face: NscObjectFace | str | int | None = None,
        sampling: _TY_SAMPLING = "129x129",
        mode: Literal["x", "y"] = "x",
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
    ) -> "NscSurfaceSagCrossOutput":
        """Execute a new NSC Surface Sag Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, `obj` and `face` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyse.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyse.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        mode : {"x", "y"}
            Axis along which to sample the surface sag.

            Default: "x"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None

        bfs_option : {"vol", "rms", "rms + offset"}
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
        out : :class:`.NscSurfaceSagCrossOutput`
            An object containing the results from the analysis execution.
        """
        return NscAnalyses.run_nsc_surface_sag_cross(
            self.opsys,
            name=name,
            surf=surf,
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
