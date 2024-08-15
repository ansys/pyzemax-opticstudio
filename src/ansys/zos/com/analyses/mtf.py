"""MTF analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .. import Quantity
from ..enums.analyses import AnalysisType
from ..results.output import MultiSeriesOutput, SingleSeriesOutput
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..utilities.settings import _generate_settings
from ..utilities.units import to_quantity
from .analysis import Analysis


class FftMtfAnalysis(Analysis):
    """A sequential mode FFT-MTF analysis."""

    _setting_aliases = {
        **Analysis._setting_aliases,
        **{
            "mtf_type": "Type",
            "show_diff_lim": "ShowDiffractionLimit",
            "max_freq": "MaximumFrequency",
        },
    }

    def __init__(self, opsys=None):
        """Construct the FFT-MTF analysis."""
        super().__init__(AnalysisType.FftMtf, opsys)

    @property
    def surf(self) -> Surface:
        """Surface at which MTF is evaluated."""
        return self.opsys[self.get("surf").GetSurfaceNumber()]

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings(surf=value)

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.opsys.get_field(self.get("field").GetFieldNumber())

    @field.setter
    def field(self, value: Wavelength | int | str):
        self.settings(field=value)

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.opsys.get_wavelength(self.get("wave").GetWavelengthNumber())

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings(wave=value)

    @property
    def mtf_type(self) -> str:
        """Type of response."""
        return str(self.get("mtf_type"))

    @mtf_type.setter
    def mtf_type(self, value: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]):
        self.settings(mtf_type=value)

    @property
    def sampling(self) -> str:
        """Resolution of ray grid used to sample the pupil."""
        return str(self.get("sampling")).replace("S_", "")

    @sampling.setter
    def sampling(
        self,
        value: Literal[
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
        ],
    ):
        self.settings(sampling=value)

    @property
    def show_diff_lim(self) -> bool:
        """Whether diffraction limited data will be computed."""
        return self.get("show_diff_lim")

    @show_diff_lim.setter
    def show_diff_lim(self, value: bool):
        self.settings(show_diff_lim=value)

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.get("use_pol")

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings(use_pol=value)

    @property
    def max_freq(self) -> Quantity:
        """The maximum frequency."""
        return self.get("max_freq")

    @max_freq.setter
    def max_freq(self, value: Quantity | float):
        self.settings(max_freq=value)

    def __make_kwargs(
        self,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: str = None,
        sampling: str = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ):
        """Validate and pre-process kwargs to pass to base methods."""

        def _validate_mtftype(value):
            aliases = {
                "modulation": "Modulation",
                "mod": "Modulation",
                "real": "Real",
                "imaginary": "Imaginary",
                "imag": "Imaginary",
                "phase": "Phase",
                "square": "SquareWave",
            }
            value = aliases.get(value) or value
            expect = set(aliases.values())
            if value not in expect:
                raise ValueError(
                    f"mtf_type must be one of: {expect}, or one of the "
                    f"aliases to these: {aliases.keys()}"
                )
            return value

        def _validate_sampling(value):
            expect = (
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
            )
            if value not in expect:
                raise ValueError(f"sampling must be one of: {expect}")
            return value

        def _validate_maxfreq(value):
            if value < 0:
                raise ValueError("max_freq cannot be negative!")
            return value

        opsys = self.opsys
        if max_freq is not None:
            max_freq = to_quantity(max_freq, opsys.system_data.units.mtf_units).m

        return _generate_settings(
            surf=surf,
            field=field,
            wave=wave,
            mtf_type=(mtf_type, _validate_mtftype),
            sampling=(sampling, _validate_sampling),
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
            max_freq=(max_freq, _validate_maxfreq),
        )

    def run(
        self,
        key: str = None,
        label: str = None,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = None,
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
        ] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ) -> MultiSeriesOutput | SingleSeriesOutput:
        """Execute the FFT-MTF analysis with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.FftMtfAnalysis.settings`
        method, or the corresponding properties of this class.

        Parameters
        ----------
        key : str | None
            An optional key to assign to the :class:`.Output` object generated from
            this run call. This can be used to conveniently access the results when
            storing the outputs in a :class:`.Solution` instance. If this is not
            specified, but ``label`` is, then the ``key`` will be set equal to the
            ``label``.

        label : str | None
            An optional label to assign to the :class:`.Output` object generated from
            this run call. If the output is stored in a :class:`.Solution` instance,
            then this label is grabbed when performing the automated plotting from that
            object. If this is not specified, but ``key`` is, then the ``label`` will
            be set equal to the ``key``.

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.field` is used.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.wave` is used.

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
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

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.max_freq` is used.

        Returns
        -------
        out : :class:`.MultiSeriesOutput` | :class:`.SingleSeriesOutput`
            An object containing the results from the analysis execution. This will be of type
            :class:`.MultiSeriesOutput` if `field` is "all" *or* if `show_diff_lim` is true,
            otherwise it will be of type :class:`.SingleSeriesOutput`.
        """
        return super().run(
            key,
            label,
            **self.__make_kwargs(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        )

    def settings(
        self,
        cfg_file: str = None,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = None,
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
        ] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ) -> dict[str]:
        """Specify / retrieve values for the FFT-MTF analysis settings.

        If the path to a .cfg file is given (via the argument `cfg_file`), then the settings
        are loaded from this file first. Then, all the other specified settings are used. Note
        that any of these other settings will override the corresponding settings in `cfg_file`.

        Parameters
        ----------
        cfg_file : str | None
            An optional .cfg file to load settings from.

            Default: None

        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the specified settings will be locked.

            Default: False

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        return super().settings(
            cfg_file,
            lock,
            **self.__make_kwargs(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        cfg_file: str = None,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = None,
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
        ] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ):
        """Use temporary settings in a context-managed scope.

        If the path to a .cfg file is given (via the argument `cfg_file`), then the settings
        are loaded from this file first. Then, all the other specified settings are used. Note
        that any of these other settings will override the corresponding settings in `cfg_file`.

        Parameters
        ----------
        cfg_file : str | None
            An optional .cfg file to load settings from.

            Default: None

        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the specified settings will be locked.

            Default: False

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string  corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically.  If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).
        """
        with super().temp_settings(
            cfg_file,
            lock,
            **self.__make_kwargs(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        ):
            yield
