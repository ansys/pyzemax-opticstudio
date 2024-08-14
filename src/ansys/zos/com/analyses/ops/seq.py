"""Sequential analysis launchers and executors."""

from typing import Literal

from ... import Quantity
from ...opsys import SeqSystem
from ...surfaces import Surface
from ...sysdata.field import Field
from ...sysdata.wavelength import Wavelength
from ..mtf import FftMtfAnalysis
from .base import Analyses, SystemAnalyses


class SeqAnalyses(Analyses):
    """An interface through which to open and run sequential mode analyses on any open system."""

    @staticmethod
    def open_fft_mtf(opsys: SeqSystem = None):
        """Open a new FFT-MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.FftMtfAnalysis`
            The newly instantiated analysis object.

        Examples
        --------
        Open a FFT-MTF analysis, run it individually on each system field, and close automatically:

        .. code:: python

            opsys = zos.primary_system
            with zos.analyses.open_fft_mtf() as mtf_an:
                # set some "global" settings for the analysis, to be commonly used
                # for each execution below (unless overridden)
                mtf_an.settings(wave=opsys.primary_wavelength, use_pol=True, sampling="512x512")

                mtf_results = {}
                for fld in opsys.system_data.fields:
                    mtf_results[fld] = mtf_an.run(field=fld)
        """
        return FftMtfAnalysis(opsys)

    @classmethod
    def run_fft_mtf(
        cls,
        opsys: SeqSystem | str = None,
        surf: Surface | int | str = "image",
        field: Field | int | str = "all",
        wave: Wavelength | int | str = "all",
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = "Modulation",
        sampling: Literal[
            "32x32",
            "64x64",
            "128x128",
            "256x256",
            "512x512",
            "1024x1024",
            "2048x2048",
            "4096x4096",
            "8192x8192",
            "16384x16384",
        ] = "128x128",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        max_freq: Quantity | float = None,
    ):
        """Execute a new FFT-MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding to
            a wavelength alias / name.

            Default: "all", such that all wavelengths in the system are considered.

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: "Modulation"

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: "128x128"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.MultiSeriesOutput` | :class:`.SingleSeriesOutput`
            An object containing the results from the analysis execution. This will be of type
            :class:`.MultiSeriesOutput` if `field` is "all" *or* if `show_diff_lim` is true,
            otherwise it will be of type :class:`.SingleSeriesOutput`.
        """
        with cls.open_fft_mtf(opsys) as an:
            return an.run(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            )


class SeqSystemAnalyses(SystemAnalyses):
    """An interface through which to open and run sequential mode analyses on a specific system."""

    def __init__(self, opsys: SeqSystem):
        """Construct an interface instance for a specific optical system."""
        super().__init__(opsys)

    def open_fft_mtf(self):
        """Open a new FFT-MTF analysis.

        Returns
        -------
        analysis : :class:`.FftMtfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_fft_mtf(self.opsys)

    def run_fft_mtf(
        self,
        surf: Surface | int | str = "image",
        field: Field | int | str = "all",
        wave: Wavelength | int | str = "all",
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = "Modulation",
        sampling: Literal[
            "32x32",
            "64x64",
            "128x128",
            "256x256",
            "512x512",
            "1024x1024",
            "2048x2048",
            "4096x4096",
            "8192x8192",
            "16384x16384",
        ] = "128x128",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        max_freq: Quantity | float = None,
    ):
        """Execute a new FFT-MTF analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding to
            a wavelength alias / name.

            Default: "all", such that all wavelengths in the system are considered.

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: "mod", such that a "Modulation" response is chosen.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: "128x128"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.MultiSeriesOutput` | :class:`.SingleSeriesOutput`
            An object containing the results from the analysis execution. This will be of type
            :class:`.MultiSeriesOutput` if `field` is "all" *or* if `show_diff_lim` is true,
            otherwise it will be of type :class:`.SingleSeriesOutput`.
        """
        return SeqAnalyses.run_fft_mtf(
            self.opsys,
            surf=surf,
            field=field,
            wave=wave,
            mtf_type=mtf_type,
            sampling=sampling,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
            max_freq=max_freq,
        )
