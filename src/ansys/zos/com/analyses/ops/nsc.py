"""Non-sequential analysis launchers and executors."""

from ... import Quantity
from ...opsys import NsqSystem
from ..nscsurf import NscSurfaceSagAnalysis
from .base import Analyses


class NscAnalyses(Analyses):
    """An interface through which to open and run non-sequential mode analyses."""

    @staticmethod
    def open_nsc_surface_sag(opsys: NsqSystem = None):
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

            opsys = zos.primary_system
            with zos.analyses.open_nsc_surface_sag() as nsc_sag_an:
                # set some "global" settings for the analysis, to be commonly used
                # for each execution below (unless overridden)
                nsc_sag_an.settings(obj=2, face=1, sampling="513x513")

                # make a Solution object to store analysis results in
                soln = nsc_sag_an.use_solution(name="Sag Removal Types")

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

    @staticmethod
    def run_nsc_surface_sag(
        opsys: NsqSystem = None,
        obj: int = None,
        surf: int = None,
        sampling: str = None,
        mode: str = None,
        offset: Quantity | float = None,
        width: Quantity | float = None,
        rotation: Quantity | float = None,
        xdec: Quantity | float = None,
        ydec: Quantity | float = None,
        keep_tilt: bool = None,
        remove: str = None,
        bfs_option: str = None,
        bfs_reverse: bool = None,
        keep_zrd: bool = None,
    ):
        """Execute the NSC Surface Sag analysis with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.NscSurfaceSagAnalysis.settings`
        method, or the corresponding properties of this class.

        Parameters
        ----------
        opsys : :class:`.NsqSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

        obj : int
            Object number.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.obj` is used.

        face : int
            Face number of the object to analyse.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.face` is used.

        sampling : str
            Size of the ray grid used to sample the surface sag. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193".

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.sampling` is used.

        mode : str
            Mode of computation, can be: "surface" for full 2D sag profile, "x" for X cross-section,
            "y" for Y cross-section.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.mode` is used.

        offset : :class:`pint.Quantity` | float
            Offset to apply to all sag data values. Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.offset` is used.

        width : :class:`pint.Quantity` | float
            Width of the sampling grid. This will typically be determined automatically from the selected object face.
            Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.width` is used.

        rotation : :class:`pint.Quantity` | float
            Rotation angle about local z-axis to apply to probe ray grid. Given value will be converted to degrees.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.rotation` is used.

        xdec : :class:`pint.Quantity` | float
            Decenter value in x-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.xdec` is used.

        ydec : :class:`pint.Quantity` | float
            Decenter value in y-directon of probe ray grid. Value represents decenter from the vertex of the
            selected object face. Given value will be converted to lens units.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.ydec` is used.

        keep_tilt : bool
            Whether to preserve the object's original x and y tilts. When unchecked (default behavior), the probe
            ray is in the same orientation as the object.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.keep_tilt` is used.

        remove : str
            Option for removing some type of value from the sag data. This can be any of:

            - "base": removes the sag values of a sphere with a radius equal to the radius of the selected object face.
            - "bfs": removes the sag values of a sphere fitted to the selected object face, using the criterion
            identified via `bfs_option`.
            - "average" / "mean": removes the mean sag value of the selected object face from all sag data.
            - "minimum" / "min": removes the minimum sag value of the selected object face from all sag data.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.remove` is used.

        bfs_option : str
            Criterion for BFS fitting, only used when `remove == "bfs"`. This can be any of:

            - "vol": minimum volume best-fit-sphere removal.
            - "rms": minimum rms best-fit-sphere removal.
            - "rms + offset": minimum rms with variable offset best-fit-sphere removal.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.bfs_option` is used.

        bfs_reverse : bool
            Whether to flip the sign on the radius of the best fit sphere when doing minimum volume removal.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.bfs_reverse` is used.

        keep_zrd : bool
            Whether to keep the ZRD file generated when tracing the probe rays. The default behavior is for this to
            be switched off, such that this file gets auto-deleted on completion of the analysis execution.

            Default: None, such that the current value as given by :attr:`.NscSurfaceSagAnalysis.keep_zrd` is used.

        Returns
        -------
        out : :class:`.BaseOutput`
            An object containing the results from the analysis execution.
        """
        return NscSurfaceSagAnalysis(opsys).run(
            obj=obj,
            surf=surf,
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
            keep_zrd=keep_zrd,
        )
