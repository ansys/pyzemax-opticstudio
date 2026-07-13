# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Non-sequential analysis launchers and executors."""

from typing import Literal

from ...opsys import NscSystem
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..nscsurf import _TY_SAMPLING, NscSurfaceSagAnalysis
from .base import Analyses, SystemAnalyses


class NscAnalyses(Analyses):
    """An interface through which to open and run non-sequential mode analyses."""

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
