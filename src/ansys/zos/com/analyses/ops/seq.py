"""Sequential analysis launchers and executors."""

from ...opsys import SeqSystem
from ...surfaces import Surface
from ...sysdata.field import Field
from ...sysdata.wavelength import Wavelength
from ..mtf import FftMtfAnalysis
from .base import Analyses


class SeqAnalyses(Analyses):
    """An interface through which to open and run sequential mode analyses."""

    @staticmethod
    def open_fft_mtf(opsys: SeqSystem = None):
        """Open a new FFT-MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.optical_system`.

        Returns
        -------
        analysis : :class:`.FftMtfAnalysis`
            The newly instantiated analysis object.

        Examples
        --------
        Open a FFT-MTF analysis, run it individually on each system field, and close automatically:

        .. code:: python

            opsys = zos.optical_system
            with zos.analyses.open_fft_mtf() as mtf_an:
                # set some "global" settings for the analysis, to be commonly used
                # for each execution below (unless overridden)
                mtf_an.settings(wave=opsys.primary_wavelength, use_pol=True, sampling="512x512")

                mtf_results = {}
                for fld in opsys.system_data.fields:
                    mtf_results[fld] = mtf_an.run(field=fld)
        """
        return FftMtfAnalysis(opsys)

    @staticmethod
    def run_fft_mtf(
        opsys: SeqSystem = None,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: str = None,
        sampling: str = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: float = None,
    ):
        """Execute the FFT-MTF analysis with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.FftMtfAnalysis.settings`
        method, or the corresponding properties of this class.

        Parameters
        ----------
        opsys : :class:`.SeqSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.optical_system`.

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.field` is used.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.wave` is used.

        mtf_type : str
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.mtf_type` is used.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.sampling` is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.show_diff_lim` is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.use_pol` is used.

        max_freq : float
            The maximum frequency. If not given then this will be determined automatically.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.max_freq` is used.

        Returns
        -------
        out : :class:`.MultiSeriesOutput` | :class:`.SingleSeriesOutput`
            An object containing the results from the analysis execution. This will be of type
            :class:`.MultiSeriesOutput` if `field` is "all" *or* if `show_diff_lim` is true,
            otherwise it will be of type :class:`.SingleSeriesOutput`.
        """
        return FftMtfAnalysis(opsys).run(
            surf=surf,
            field=field,
            wave=wave,
            mtf_type=mtf_type,
            sampling=sampling,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
            max_freq=max_freq,
        )
