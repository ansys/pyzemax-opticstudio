"""Sequential tool launchers and executors."""

from ...opsys import SeqSystem
from ..seq_quick_focus import _TY_CRITERION_TYPE, SeqQuickFocusOutput, SeqQuickFocusTool
from .base import SystemTools, Tools


class SeqTools(Tools):
    """An interface through which to open and run sequential mode tools on any open system."""

    @staticmethod
    def open_quick_focus(opsys: SeqSystem = None) -> SeqQuickFocusTool:
        """Open a new sequential quick focus tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.SeqQuickFocus`
            The newly instantiated sequential quick focus tool object.
        """
        return SeqQuickFocusTool(opsys)

    @classmethod
    def run_quick_focus(
        cls,
        opsys: SeqSystem | str = None,
        name: str = None,
        *,
        show_progress: bool = False,
        criterion: _TY_CRITERION_TYPE = "spot",
        use_centroid: bool = False,
    ) -> SeqQuickFocusOutput:
        """Execute a new sequential quick focus tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        criterion : {'spot', 'xspot', 'yspot', 'wavefront'}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: "spot"

        use_centroid : bool
            Whether to use centroid in spot size calculation.

            Default: False

        Returns
        -------
        out : :class:`.SeqQuickFocusOutput`
            The results from the execution of the quick focus tool.
        """
        with cls.open_quick_focus(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                criterion=criterion,
                use_centroid=use_centroid,
            )


class SeqSystemTools(SystemTools):
    """An interface through which to open and run sequential mode tools on a specific system."""

    def __init__(self, opsys: SeqSystem):
        """Construct an interface instance for a specific optical system."""
        super().__init__(opsys)

    def open_quick_focus(self) -> SeqQuickFocusTool:
        """Open a new sequential quick focus tool.

        Returns
        -------
        tool : :class:`.SeqQuickFocus`
            The newly instantiated sequential quick focus tool object.
        """
        return SeqQuickFocusTool(self.opsys)

    def run_quick_focus(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        criterion: _TY_CRITERION_TYPE = "spot",
        use_centroid: bool = False,
    ) -> SeqQuickFocusOutput:
        """Execute a new sequential quick focus tool with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        criterion : {'spot', 'xspot', 'yspot', 'wavefront'}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: "spot"

        use_centroid : bool
            Whether to use centroid in spot size calculation.

            Default: False

        Returns
        -------
        out : :class:`.SeqQuickFocusOutput`
            The results from the execution of the quick focus tool.
        """
        return SeqTools.run_quick_focus(
            self.opsys,
            name=name,
            show_progress=show_progress,
            criterion=criterion,
            use_centroid=use_centroid,
        )
