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
from typing import TYPE_CHECKING, Literal, Sequence, overload

from ...nsc_objects import NscObject, NscObjectFace
from ...nsc_objects.detectors.polar import DetectorPolarObject
from ...nsc_objects.detectors.rectangle import DetectorColorObject, DetectorRectangleObject
from ...opsys import NscSystem
from ...opsys.nsc import NscSequenceGroup
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..detector import (
    _TY_COLOR_DATA,
    _TY_COLOR_DISPLAY,
    _TY_MAP_DISPLAY,
    _TY_POLAR_DATA,
    _TY_POLAR_DISPLAY,
    _TY_RECTANGLE_DATA,
    DetectorColorViewerAnalysis,
    DetectorPolarViewerAnalysis,
    DetectorRectangleViewerAnalysis,
    _open_detector_viewer,
    _run_detector_viewer,
)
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
    from ...results.outputs.analyses.detector import (
        DetectorColorViewerOutput,
        DetectorPolarViewerOutput,
        DetectorRectangleViewerOutput,
    )
    from ...results.outputs.analyses.mtf import NscGeometricMtfOutput
    from ...results.outputs.analyses.nscspot import NscSpotOutput
    from ...results.outputs.analyses.surface import NscSurfaceSagCrossOutput, NscSurfaceSagOutput


class NscAnalyses(Analyses):
    """An interface through which to open and run non-sequential mode analyses."""

    @overload  # noqa: E301
    @staticmethod
    def open_detector_viewer(
        opsys: NscSystem | str | None = None, *, detector: DetectorRectangleObject
    ) -> DetectorRectangleViewerAnalysis: ...
    @overload  # noqa: E301
    @staticmethod
    def open_detector_viewer(
        opsys: NscSystem | str | None = None, *, detector: DetectorColorObject
    ) -> DetectorColorViewerAnalysis: ...
    @overload  # noqa: E301
    @staticmethod
    def open_detector_viewer(
        opsys: NscSystem | str | None = None, *, detector: DetectorPolarObject
    ) -> DetectorPolarViewerAnalysis: ...
    @overload  # noqa: E301
    @staticmethod
    def open_detector_viewer(
        opsys: NscSystem | str | None = None, *, detector: str | int | None = None
    ) -> DetectorRectangleViewerAnalysis | DetectorColorViewerAnalysis | DetectorPolarViewerAnalysis: ...

    @staticmethod
    def open_detector_viewer(
        opsys: NscSystem | str | None = None,
        *,
        detector: DetectorRectangleObject | DetectorColorObject | DetectorPolarObject | str | int | None = None,
    ) -> DetectorRectangleViewerAnalysis | DetectorColorViewerAnalysis | DetectorPolarViewerAnalysis:
        """Open the viewer matching a Rectangle, Color, or Polar detector.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Typed Rectangle, Color, and Polar detector arguments select their corresponding
            analysis and output types. Name/index/automatic lookup returns a union of these types.

            Default: None, such that the first supported detector in editor order is selected.

        Returns
        -------
        :class:`.DetectorRectangleViewerAnalysis` | :class:`.DetectorColorViewerAnalysis` | :class:`.DetectorPolarViewerAnalysis`
            Open family-specific viewer. Typed detector arguments infer the exact
            return type; name/index/automatic lookup returns this union.

        Raises
        ------
        ValueError
            If the detector is unsupported, unavailable, or belongs to another system.
        TypeError
            If the system is not non-sequential.
        """
        return _open_detector_viewer(opsys, detector=detector)

    @overload  # noqa: E301
    @classmethod
    def run_detector_viewer(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        detector: DetectorRectangleObject,
        show_progress: bool = False,
        data_type: _TY_RECTANGLE_DATA = "irradiance",
        show_as: _TY_MAP_DISPLAY = "false color",
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int = 0,
        output_file: str | Path | None = None,
        suppress_frame: bool = False,
    ) -> "DetectorRectangleViewerOutput": ...
    @overload  # noqa: E301
    @classmethod
    def run_detector_viewer(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        detector: DetectorColorObject,
        show_progress: bool = False,
        data_type: _TY_COLOR_DATA = "irradiance",
        show_as: _TY_COLOR_DISPLAY = "false color",
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int = 0,
        output_file: str | Path | None = None,
        suppress_frame: bool = False,
    ) -> "DetectorColorViewerOutput": ...
    @overload  # noqa: E301
    @classmethod
    def run_detector_viewer(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        detector: DetectorPolarObject,
        show_progress: bool = False,
        data_type: _TY_POLAR_DATA = "intensity",
        show_as: _TY_POLAR_DISPLAY = "false color",
        normalize: bool = False,
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        angle_list: Sequence[int] = (0, 90),
    ) -> "DetectorPolarViewerOutput": ...
    @overload  # noqa: E301
    @classmethod
    def run_detector_viewer(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        detector: str | int | None = None,
        show_progress: bool = False,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | _TY_POLAR_DISPLAY = "false color",
        normalize: bool | None = None,
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> "DetectorRectangleViewerOutput | DetectorColorViewerOutput | DetectorPolarViewerOutput": ...

    @classmethod
    def run_detector_viewer(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        detector: DetectorRectangleObject | DetectorColorObject | DetectorPolarObject | str | int | None = None,
        show_progress: bool = False,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | _TY_POLAR_DISPLAY = "false color",
        normalize: bool | None = None,
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> "DetectorRectangleViewerOutput | DetectorColorViewerOutput | DetectorPolarViewerOutput":
        """Execute a new Detector Viewer analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method is used
            to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to request progress reporting. ZOS-API analyses do not support active progress reporting;
            enabling this flag logs a warning.

            Default: False

        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Typed Rectangle, Color, and Polar detector arguments select their corresponding
            analysis and output types. Name/index/automatic lookup returns a union of these types.

            Default: None, such that the first supported detector in editor order is selected.

        data_type : str
            Physical quantity to display. Rectangle detectors accept incoherent/coherent irradiance, phase,
            intensity, and position-/angle-space radiance; Color detectors accept irradiance or intensity; Polar
            detectors accept intensity only.

            Default: None, selecting "irradiance" for Rectangle/Color and "intensity" for Polar detectors.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Color and
            Polar detectors also support "true color". Only Color supports "spectrum", and only Polar supports
            "directivity full" / "directivity half".

            Default: "false color"

        normalize : bool
            Whether to normalize Polar directivity values using the native normalized scale. Only directivity
            displays support True; map/image displays reject normalization. Normalized values are dimensionless.

            Default: None, selecting False for Polar detectors and omitting this setting for other detectors.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing. Polar smoothing
            preserves total power.

            Default: 0

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, which uses the current detector data cached from the last ray trace execution.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, such that no ray filter is applied.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, selecting 0 for Rectangle/Color detectors and omitting this setting for Polar detectors.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, such that no image file is exported.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, selecting False for Rectangle/Color detectors and omitting this setting for Polar
            detectors.

        angle_list : Sequence[int]
            One to five integer azimuth angles between 0 and 360 degrees for Polar directivity. Each angle produces
            one intensity column in the result.

            Default: None, selecting (0, 90) for Polar detectors and omitting this setting for other detectors.

        Returns
        -------
        :class:`.DetectorRectangleViewerOutput` | :class:`.DetectorColorViewerOutput` | :class:`.DetectorPolarViewerOutput`
            An object containing the results from the analysis execution. All data is cached and remains usable
            after the native viewer is closed.

        Notes
        -----
        One-shot defaults are applied explicitly rather than inherited from saved native viewer settings. Opening or
        running this analysis does not trace rays automatically.
        Scalar maps always use linear scaling. Apply NumPy operations such as ``np.log10(out.z.m)`` to the
        returned magnitudes for logarithmic values, masking non-positive values first.
        Spectrum display requires RecordSpectralData to have been enabled before the ray trace. The viewer does not
        change recording flags or retrace the system automatically.
        Polar full/half directivity displays can return the same scan samples; all returned data is preserved.
        Normalized directivity values are dimensionless.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        return _run_detector_viewer(
            opsys,
            name=name,
            detector=detector,
            show_progress=show_progress,
            data_type=data_type,
            show_as=show_as,
            normalize=normalize,
            smoothing=smoothing,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            contrast=contrast,
            output_file=output_file,
            suppress_frame=suppress_frame,
            angle_list=angle_list,
        )

    @staticmethod
    def open_nsc_geometric_mtf(opsys: NscSystem | str | None = None) -> NscGeometricMtfAnalysis:
        """Open a new NSC Geometric MTF analysis.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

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
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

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

            Default: "auto", such that the analysis automatically selects the appropriate detector.

        zrd_file : str | pathlib.Path | None
            ZRD ray database file to use.

            Default: None, which uses the current detector data cached from the last ray trace execution.

        ray_filter : str | None
            Ray filter to apply when reading the ``zrd_file``.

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
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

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
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: "auto", such that the analysis automatically selects a suitable face.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:

                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system are used, regardless of their group membership.

            Default: 1, such that the first sequence group (which is typically the group with the highest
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
            is automatically enabled if the selected sequence(s) requires splitting.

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
        opsys : :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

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
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, ``obj`` and ``face`` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyze.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face is looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                ``face="front"`` matches this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. The given value is converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This is typically determined automatically from the selected object face.
            The given value is converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. The given value is converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via ``bfs_option``.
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
        opsys : :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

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
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, ``obj`` and ``face`` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyze.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face is looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                ``face="front"`` matches this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        mode : {"x", "y"}
            Axis along which to sample the surface sag.

            Default: "x"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. The given value is converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This is typically determined automatically from the selected object face.
            The given value is converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. The given value is converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via ``bfs_option``.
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

    @overload  # noqa: E301
    def open_detector_viewer(self, *, detector: DetectorRectangleObject) -> DetectorRectangleViewerAnalysis: ...
    @overload  # noqa: E301
    def open_detector_viewer(self, *, detector: DetectorColorObject) -> DetectorColorViewerAnalysis: ...
    @overload  # noqa: E301
    def open_detector_viewer(self, *, detector: DetectorPolarObject) -> DetectorPolarViewerAnalysis: ...
    @overload  # noqa: E301
    def open_detector_viewer(
        self, *, detector: str | int | None = None
    ) -> DetectorRectangleViewerAnalysis | DetectorColorViewerAnalysis | DetectorPolarViewerAnalysis: ...

    def open_detector_viewer(
        self,
        *,
        detector: DetectorRectangleObject | DetectorColorObject | DetectorPolarObject | str | int | None = None,
    ) -> DetectorRectangleViewerAnalysis | DetectorColorViewerAnalysis | DetectorPolarViewerAnalysis:
        """Open a family-specific viewer on this non-sequential system.

        Parameters
        ----------
        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Typed Rectangle, Color, and Polar detector arguments select their corresponding
            analysis and output types. Name/index/automatic lookup returns a union of these types.

            Default: None, such that the first supported detector in editor order is selected.

        Returns
        -------
        :class:`.DetectorRectangleViewerAnalysis` | :class:`.DetectorColorViewerAnalysis` | :class:`.DetectorPolarViewerAnalysis`
            Open family-specific viewer. Typed detector arguments infer the exact
            return type; name/index/automatic lookup returns this union.
        """
        return _open_detector_viewer(self.opsys, detector=detector)

    @overload  # noqa: E301
    def run_detector_viewer(
        self,
        name: str | None = None,
        *,
        detector: DetectorRectangleObject,
        show_progress: bool = False,
        data_type: _TY_RECTANGLE_DATA = "irradiance",
        show_as: _TY_MAP_DISPLAY = "false color",
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int = 0,
        output_file: str | Path | None = None,
        suppress_frame: bool = False,
    ) -> "DetectorRectangleViewerOutput": ...
    @overload  # noqa: E301
    def run_detector_viewer(
        self,
        name: str | None = None,
        *,
        detector: DetectorColorObject,
        show_progress: bool = False,
        data_type: _TY_COLOR_DATA = "irradiance",
        show_as: _TY_COLOR_DISPLAY = "false color",
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int = 0,
        output_file: str | Path | None = None,
        suppress_frame: bool = False,
    ) -> "DetectorColorViewerOutput": ...
    @overload  # noqa: E301
    def run_detector_viewer(
        self,
        name: str | None = None,
        *,
        detector: DetectorPolarObject,
        show_progress: bool = False,
        data_type: _TY_POLAR_DATA = "intensity",
        show_as: _TY_POLAR_DISPLAY = "false color",
        normalize: bool = False,
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        angle_list: Sequence[int] = (0, 90),
    ) -> "DetectorPolarViewerOutput": ...
    @overload  # noqa: E301
    def run_detector_viewer(
        self,
        name: str | None = None,
        *,
        detector: str | int | None = None,
        show_progress: bool = False,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | _TY_POLAR_DISPLAY = "false color",
        normalize: bool | None = None,
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> "DetectorRectangleViewerOutput | DetectorColorViewerOutput | DetectorPolarViewerOutput": ...

    def run_detector_viewer(
        self,
        name: str | None = None,
        *,
        detector: DetectorRectangleObject | DetectorColorObject | DetectorPolarObject | str | int | None = None,
        show_progress: bool = False,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | _TY_POLAR_DISPLAY = "false color",
        normalize: bool | None = None,
        smoothing: int = 0,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> "DetectorRectangleViewerOutput | DetectorColorViewerOutput | DetectorPolarViewerOutput":
        """Execute a new Detector Viewer analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to request progress reporting. ZOS-API analyses do not support active progress reporting;
            enabling this flag logs a warning.

            Default: False

        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Typed Rectangle, Color, and Polar detector arguments select their corresponding
            analysis and output types. Name/index/automatic lookup returns a union of these types.

            Default: None, such that the first supported detector in editor order is selected.

        data_type : str
            Physical quantity to display. Rectangle detectors accept incoherent/coherent irradiance, phase,
            intensity, and position-/angle-space radiance; Color detectors accept irradiance or intensity; Polar
            detectors accept intensity only.

            Default: None, selecting "irradiance" for Rectangle/Color and "intensity" for Polar detectors.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Color and
            Polar detectors also support "true color". Only Color supports "spectrum", and only Polar supports
            "directivity full" / "directivity half".

            Default: "false color"

        normalize : bool
            Whether to normalize Polar directivity values using the native normalized scale. Only directivity
            displays support True; map/image displays reject normalization. Normalized values are dimensionless.

            Default: None, selecting False for Polar detectors and omitting this setting for other detectors.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing. Polar smoothing
            preserves total power.

            Default: 0

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, which uses the current detector data cached from the last ray trace execution.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, such that no ray filter is applied.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, selecting 0 for Rectangle/Color detectors and omitting this setting for Polar detectors.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, such that no image file is exported.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, selecting False for Rectangle/Color detectors and omitting this setting for Polar
            detectors.

        angle_list : Sequence[int]
            One to five integer azimuth angles between 0 and 360 degrees for Polar directivity. Each angle produces
            one intensity column in the result.

            Default: None, selecting (0, 90) for Polar detectors and omitting this setting for other detectors.

        Returns
        -------
        :class:`.DetectorRectangleViewerOutput` | :class:`.DetectorColorViewerOutput` | :class:`.DetectorPolarViewerOutput`
            An object containing the results from the analysis execution. All data is cached and remains usable
            after the native viewer is closed.

        Notes
        -----
        One-shot defaults are applied explicitly rather than inherited from saved native viewer settings. Opening or
        running this analysis does not trace rays automatically.
        Scalar maps always use linear scaling. Apply NumPy operations such as ``np.log10(out.z.m)`` to the
        returned magnitudes for logarithmic values, masking non-positive values first.
        Spectrum display requires RecordSpectralData to have been enabled before the ray trace. The viewer does not
        change recording flags or retrace the system automatically.
        Polar full/half directivity displays can return the same scan samples; all returned data is preserved.
        Normalized directivity values are dimensionless.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        return _run_detector_viewer(
            self.opsys,
            name=name,
            detector=detector,
            show_progress=show_progress,
            data_type=data_type,
            show_as=show_as,
            normalize=normalize,
            smoothing=smoothing,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            contrast=contrast,
            output_file=output_file,
            suppress_frame=suppress_frame,
            angle_list=angle_list,
        )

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

            Default: "auto", such that the analysis automatically selects the appropriate detector.

        zrd_file : str | pathlib.Path | None
            ZRD ray database file to use.

            Default: None, which uses the current detector data cached from the last ray trace execution.

        ray_filter : str | None
            Ray filter to apply when reading the ``zrd_file``.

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
            Object face to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: "auto", such that the analysis automatically selects a suitable face.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:

                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system are used, regardless of their group membership.

            Default: 1, such that the first sequence group (which is typically the group with the highest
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
            is automatically enabled if the selected sequence(s) requires splitting.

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
            Object face to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, ``obj`` and ``face`` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyze.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face is looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                ``face="front"`` matches this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. The given value is converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This is typically determined automatically from the selected object face.
            The given value is converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. The given value is converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via ``bfs_option``.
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
            Object face to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            If specified, ``obj`` and ``face`` are set automatically from this face and must not also be specified.

            Default: None, such that the first valid object face in the system is used.

        obj : :class:`.NscObject` | str | int
            The object to analyze.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

            Default: None

        face : :class:`.NscObjectFace` | str | int | None
            Face number, or name, of the object to analyze.

            This can be given as:

                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face is looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                ``face="front"`` matches this face.

            Default: None

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193"}
            Size of the ray grid used to sample the surface sag.

            Default: "129x129"

        mode : {"x", "y"}
            Axis along which to sample the surface sag.

            Default: "x"

        offset : :class:`pint.Quantity` | float | int | str
            Offset to apply to all sag data values. The given value is converted to lens units.

            Default: 0.0

        width : :class:`pint.Quantity` | float | int | str
            Width of the sampling grid. This is typically determined automatically from the selected object face.
            The given value is converted to lens units.

            Default: 0.0

        rotation : :class:`pint.Quantity` | float | int | str
            Rotation angle about local z-axis to apply to probe ray grid. The given value is converted to degrees.

            Default: 0.0

        xdec : :class:`pint.Quantity` | float | int | str
            Decenter value in x-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter value in y-direction of probe ray grid. Value represents decenter from the vertex of the
            selected object face. The given value is converted to lens units.

            Default: 0.0

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: False

        remove : {"base", "bfs", "average", "min"}
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via ``bfs_option``.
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
