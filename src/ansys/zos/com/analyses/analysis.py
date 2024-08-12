"""Base analysis object and associated logic."""

from contextlib import contextmanager
import logging
import os
from typing import Iterable
import warnings
import weakref

from ..enums.analyses import AnalysisType
from ..results import Solution, make_output
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..utilities import com
from ..utilities.misc import timed_op
from ..utilities.refs import get_owning_opsys

logger = logging.getLogger(__name__)


class Analysis:
    """A representation of an analysis from the ZOS-API.

    This class acts as a wrapper around the corresponding API analysis object
    and settings interface. Methods are provided for retrieving and updating the
    settings, including temporarily via context managed scopes, and for executing
    the analysis --- returning :class:`.Output` objects which contain the results
    from the execution.

    Each analysis has a pre-defined set of setting name aliases for convenience; see
    :attr:`.Analysis.settings_aliases`.
    """

    _setting_aliases = (
        {  # some common setting names shared by multiple analysis settings interfaces
            "surf": "Surface",
            "obj": "ObjectNumber",
            "face": "FaceNumber",
            "field": "Field",
            "wave": "Wavelength",
            "sampling": "SampleSize",
            "pupil_sampling": "PupilSampleSize",
            "image_sampling": "ImageSampleSize",
            "use_pol": "UsePolarization",
            "ray_density": "RayDensity",
            "field_density": "FieldDensity",
            "scan_type": "ScanType",
            "remove_tilt": "RemoveTilt",
            "num_rays": "NumberOfRays",
            "num_pixels": "NumberOfPixels",
            "check_aper": "CheckApertures",
        }
    )

    def __init__(self, analysis_type, opsys=None):
        """Construct the analysis."""
        from .. import _SESSION
        from ..opsys import OpticalSystem

        if isinstance(analysis_type, str):
            try:
                analysis_type = getattr(AnalysisType, analysis_type)
            except AttributeError:
                raise ValueError(
                    f"Argument analysis_type: '{analysis_type}' does not correspond "
                    "to any valid analysis."
                )

        self.__analysis_type = AnalysisType(analysis_type)
        # Get the AnalysisIDM enum corresponding to analysis_type
        COM_idm = _SESSION.ZOSAPI.Analysis.AnalysisIDM(self.analysis_type.value)

        if opsys:  # Use a specified optical system
            if isinstance(opsys, str):
                opsys_name = opsys
                opsys = _SESSION.zos.get_system(opsys_name)
                if opsys is None:
                    raise ValueError(f"No optical system of name '{opsys_name}' exists!")

            if not isinstance(opsys, OpticalSystem):
                raise TypeError("Expected opsys argument to be of type OpticalSystem.")
        else:  # Default to the primary system
            opsys = _SESSION.zos.primary_system
        self.__TheAnalysis = opsys.TheSystem.Analyses.New_Analysis_SettingsFirst(COM_idm)

        # and also the COM interface type
        self.__TheSettings = com.getsettingsinterface(self.analysis_type)(
            self.TheAnalysis.GetSettings()
        )
        self.__COM_setting_names = com.getsettingnames(self.TheSettings)

        self.__opsys = weakref.ref(opsys)

        self.__locked_settings = set()
        self.__is_valid = True
        self.__solution = None

    def __del__(self):
        """Close the underlying analysis on deletion."""
        self.close()

    def __enter__(self):
        """Context-manager entry point, returns this instance."""
        return self

    def __exit__(self, *exc):
        """Context-manager exit point, closes the analysis."""
        self.close()

    @property
    def analysis_type(self):
        """The analysis type."""
        return self.__analysis_type

    @property
    def locked_settings(self):
        """Names of the settings which are currently locked."""
        return self.__locked_settings.copy()

    @property
    @com.raise_if_owner_destroyed("system", "analysis")
    def opsys(self):
        """The :class:`.OpticalSystem` associated with this analysis."""
        return self.__opsys()

    @property
    def settings_aliases(self):
        """Dict of aliases for setting names."""
        return self._setting_aliases.copy()

    @property
    def solution(self):
        """The :class:`.Solution` object associated with the analysis.

        If not ``None``, then any calls to :meth:`.Analysis.run` on this analysis
        will result in the returned output being appended to the solution.
        """
        return self.__solution

    @property
    @com.raise_if_disconnected
    def TheAnalysis(self):
        """The underlying ZOS-API analysis object.

        Type: ``ZOSAPI.Analysis.IA_``
        """
        return self.__TheAnalysis

    @property
    @com.raise_if_disconnected
    def TheSettings(self):
        """The underlying ZOS-API analysis settings object.

        Type: Derivative of base ``ZOSAPI.Analysis.Settings.IAS_``
        """
        return self.__TheSettings

    def __update_settings(self, cfg_file: str, **kwargs) -> dict[str]:
        def _validate_name(com_name: str):
            if not com_name:
                return com_name

            # Ensure name is in PascalCasing format
            return com_name[0].upper() + ("" if len(com_name) == 1 else com_name[1:])

        if cfg_file:
            if not cfg_file.casefold().endswith(".cfg"):
                cfg_file += ".cfg"

            cfg_file = os.path.normpath(os.path.abspath(cfg_file))
            if not os.path.isfile(cfg_file):
                raise FileNotFoundError(f"The file '{cfg_file}' could not be found.")

            if not self.TheSettings.LoadFrom(cfg_file):
                raise RuntimeError(f"The file '{cfg_file}' could not be loaded.")

        opsys = self.opsys
        waves = opsys.system_data.wavelengths
        prev_values = {}
        for name, value in kwargs.items():
            # Grab the name as it appears in the COM settings
            COM_name = _validate_name(self._setting_aliases.get(name) or name)
            if COM_name in self.__COM_setting_names:
                if COM_name in self.__locked_settings:
                    warnings.warn(f"The setting '{name}' is locked and will not be updated.")
                    continue

                setting_value = getattr(self.TheSettings, COM_name)
                setting_type = type(setting_value)
                # cache the current value
                # TODO (sjr) May need to copy setting_value here
                prev_values[COM_name] = setting_value
                try:
                    match COM_name:
                        case "Surface":
                            SurfaceSettings = self.TheSettings.Surface
                            if isinstance(value, str):
                                if value.casefold() == "image":
                                    SurfaceSettings.UseImageSurface()
                                elif value.casefold() == "stop":
                                    SurfaceSettings.SetSurfaceNumber(opsys.stop_surface.number)
                                elif value.casefold() == "object":
                                    SurfaceSettings.SetSurfaceNumber(opsys.object_surface.number)
                                else:
                                    SurfaceSettings.SetSurfaceNumber(opsys[value].number)
                            elif isinstance(value, Surface):
                                if get_owning_opsys(value) is not opsys:
                                    raise ValueError(
                                        f"Surface {value} is associated with a different optical "
                                        "system to the analysis!"
                                    )
                                SurfaceSettings.SetSurfaceNumber(value.number)
                            else:
                                SurfaceSettings.SetSurfaceNumber(int(value))
                        case "Detector":
                            self.TheSettings.Detector.SetDetectorNumber(int(value))
                        case "Field":
                            fields = opsys.system_data.fields
                            FieldSettings = self.TheSettings.Field
                            if isinstance(value, str):
                                if value.casefold() == "all":
                                    FieldSettings.UseAllFields()
                                else:
                                    FieldSettings.SetFieldNumber(fields[value].number)
                            elif isinstance(value, Field):
                                if get_owning_opsys(value) is not opsys:
                                    raise ValueError(
                                        f"Field {value} is associated with a different optical "
                                        "system to the analysis!"
                                    )
                                FieldSettings.SetFieldNumber(value.number)
                            else:
                                FieldSettings.SetFieldNumber(int(value))
                        case "Wavelength":
                            WaveSettings = self.TheSettings.Wavelength
                            if isinstance(value, str):
                                if value.casefold() == "all":
                                    WaveSettings.UseAllWavelengths()
                                else:
                                    WaveSettings.SetWavelengthNumber(waves[value].number)
                            elif isinstance(value, Wavelength):
                                if get_owning_opsys(value) is not opsys:
                                    raise ValueError(
                                        f"Wavelength {value} is associated with a different optical "
                                        "system to the analysis!"
                                    )
                                WaveSettings.SetWavelengthNumber(value.number)
                            else:
                                WaveSettings.SetWavelengthNumber(int(value))
                        case _:
                            if type(value) == setting_type:
                                setattr(self.TheSettings, COM_name, value)
                            # The setting type is often an enum from the COM module, so our
                            # value will likely be of a different type. Here we attempt to
                            # "marshall" the value into the correct type for the setting.
                            else:
                                if isinstance(value, str):
                                    if COM_name == "SampleSize" or COM_name == "Sampling":
                                        if not value.startswith("S_"):
                                            value = f"S_{value}"

                                    setattr(
                                        self.TheSettings,
                                        COM_name,
                                        getattr(setting_type, value.strip()),
                                    )
                                else:
                                    if hasattr(value, "value"):  # value is enum-like
                                        value = value.value
                                    setattr(self.TheSettings, COM_name, setting_type(value))
                except:
                    raise ValueError(f"Invalid value '{value}' for setting '{name}'.")
            else:
                raise KeyError(
                    f"The argument '{name}', with COM conversion '{COM_name}', does not correspond to "
                    "a valid setting for this analysis, or no alias has been created for this name."
                )

        return prev_values

    def close(self):
        """Close the underlying analysis, cleaning up any resources it holds."""
        if self.__is_valid:
            self.TheAnalysis.Close()

        self.__is_valid = False

    def get(self, key: str = None):
        """Get the value of the setting specified by the name `key`.

        If `key` is None, returns a dict of all the setting names and values.

        The `key` can be either the full name of the setting as defined in the API, or
        an alias if it exists in :attr:`.Analysis.settings_aliases`.

        If `key` is None, the returned dict will contain the mappings of the API setting
        names to their values; as well as mappings for the aliases to these same values.

        .. note::

            The returned dict, when `key` is not specified, is *not* a view of the
            settings held by the analysis; i.e. modifying the values of this dict
            does not modify the analysis settings.

        Parameters
        ----------
        key : str | None
            The name / alias of the setting value to retrieve, or not specified to
            obtain all the setting names and values as a dict.

        Returns
        -------
        value : Any | dict[str, Any]
            The value of the specified setting name if `key` was given, otherwise
            a dict of all the setting name (and alias) to value mappings.
        """
        if key is None:
            sd = {
                COM_name: getattr(self.TheSettings, COM_name)
                for COM_name in self.__COM_setting_names
            }
            for alias, COM_name in self._setting_aliases.items():
                if COM_name in sd:
                    sd[alias] = sd[COM_name]

            return sd

        COM_name = self._setting_aliases.get(key, key)
        if COM_name not in self.__COM_setting_names:
            raise KeyError(
                f"The argument '{key}' does not correspond to a valid setting "
                "for this analysis, or no alias has been created for this name."
            )

        return getattr(self.TheSettings, COM_name)

    def lock_settings(self, *args):
        """Lock a combination of settings.

        Settings which are locked will be read-only until they are explicitly unlocked.

        Parameters
        ----------
        args : tuple, optional
            The names (or aliases) of settings to lock. If not given, then all of
            the settings will be locked.
        """
        if not args:
            sn = self.__COM_setting_names
        else:
            sn = tuple(self._setting_aliases.get(arg) or arg for arg in args)

        self.__locked_settings.update(sn)

    def run(self, key: str = None, label: str = None, **kwargs):
        """Execute the analysis using settings specified via keyword arguments.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.Analysis.settings` method.

        Parameters
        ----------
        key : str | None
            An optional key to assign to the :class:`.Output` object generated from
            this run call. This can be used to conveniently access the results when
            storing the outputs in a :class:`.Solution` instance. If this is not
            specified, but ``label`` is, then the ``key`` will be set equal to the
            ``label``.

            Default: None

        label : str | None
            An optional label to assign to the :class:`.Output` object generated from
            this run call. If the output is stored in a :class:`.Solution` instance,
            then this label is grabbed when performing the automated plotting from that
            object. If this is not specified, but ``key`` is, then the ``label`` will
            be set equal to the ``key``.

            Default: None

        kwargs : Keyword Arguments
            The settings to use for this analysis execution, specified as keyword
            arguments. Note: a settings .cfg file can also be specified here via
            the name `cfg_file`.

        Returns
        -------
        out : :class:`.Output`
            An object containing the results from the analysis execution.
        """
        from .. import _SESSION

        opsys_name = self.opsys.name
        with self.temp_settings(lock=True, **kwargs):
            logger.info("Running a %s analysis on system '%s'", self.analysis_type.name, opsys_name)
            # TODO (sjr) Add some pretty-printing for settings
            logger.debug("With the following settings: %s", self.settings())

            dur, status = timed_op(lambda: self.TheAnalysis.ApplyAndWaitForCompletion())
            if status and status.ErrorCode != _SESSION.ZOSAPI.Analysis.ErrorType.Success:
                raise RuntimeError(
                    f"Execution of {self.analysis_type.name} analysis, on system '{opsys_name}', "
                    f"failed with message: {status.Text}"
                )
            logger.info(
                f"{self.analysis_type.name} analysis on system '{opsys_name}' completed in {dur:.3f~#P}"
            )

        TheResults = self.TheAnalysis.GetResults()
        if n_msg := TheResults.NumberOfMessages:
            messages = TheResults.Messages
            if n_msg == 1:
                logger.error(
                    "%s analysis execution, on system '%s', resulted in the message:\n\t%s",
                    self.analysis_type.name,
                    opsys_name,
                    messages[0].Text,
                )
            else:
                logger.error(
                    "%s analysis execution, on system '%s', resulted in the following messages:\n%s",
                    self.analysis_type.name,
                    opsys_name,
                    "\t\n".join(f"{i + 1}. {msg.Text}" for i, msg in messages),
                )

        output = make_output(TheResults, self.analysis_type, key, label)
        if self.__solution:
            self.__solution.append(output)

        return output

    def settings(
        self, cfg_file: str = None, lock: bool | str | Iterable[str] = False, **kwargs
    ) -> dict[str]:
        """Specify / retrieve values for the settings of the analysis.

        If the path to a .cfg file is given (via the argument `cfg_file`), then the settings
        are loaded from this file first. Then, any settings specified via keyword arguments
        are used. Note that any settings in `kwargs` will override the corresponding settings
        in `cfg_file`.

        Parameters
        ----------
        cfg_file : str | None
            An optional .cfg file to load settings from.

            Default: None

        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the settings specified via ``kwargs`` will be locked.

            Default: False

        kwargs : Keyword Arguments
            The names and value of the settings to set, specified as keyword arguments. These
            take priority over settings loaded from the `cfg_file` (if any).

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        self.__update_settings(cfg_file, **kwargs)
        if lock:
            to_lock = _get_lock_names(lock, kwargs.keys())
            if to_lock:
                self.lock_settings(*to_lock)

        return self.get()

    @contextmanager
    def temp_settings(self, cfg_file: str = None, lock=False, **kwargs):
        """Use temporary settings in a context managed scope.

        See Also
        --------
        :meth:`.Analysis.settings`
        """
        prev_values = {}
        try:
            # Store the current setting values
            prev_values = self.__update_settings(cfg_file, **kwargs)
            if lock:
                to_lock = _get_lock_names(lock, kwargs.keys())
                if to_lock:
                    self.lock_settings(*to_lock)

            yield
        finally:
            if lock and to_lock:
                self.unlock_settings(*to_lock)

            # and reset once done
            for name, value in prev_values.items():
                match name:
                    case "Surface":
                        self.TheSettings.Surface.SetSurfaceNumber(value.GetSurfaceNumber())
                    case "Detector":
                        self.TheSettings.Detector.SetDetectorNumber(value.GetDetectorNumber())
                    case "Field":
                        self.TheSettings.Field.SetFieldNumber(value.GetFieldNumber())
                    case "Wavelength":
                        self.TheSettings.Wavelength.SetWavelengthNumber(value.GetWavelengthNumber())
                    case _:
                        setattr(self.TheSettings, name, value)

    def unlock_settings(self, *args):
        """Unlock a combination of settings.

        Parameters
        ----------
        args : tuple, optional
            The names (or aliases) of settings to unlock. If not given, then all of
            the settings will be unlocked.
        """
        if not args:
            self.__locked_settings.clear()
        else:
            for arg in args:
                name = self._setting_aliases.get(arg)
                sname = name if name else arg
                try:
                    self.__locked_settings.remove(sname)
                except KeyError:
                    warnings.warn(
                        f"Setting '{sname}' is invalid, or is already unlocked. The "
                        f"currently locked settings are: {', '.join(self.locked_settings)}"
                    )

    def use_solution(self, solution: Solution = None, name: str = None):
        """Tells the analysis to store any outputs in the specified :class:`.Solution` instance.

        If no object is specified then a new :class:`.Solution` instance is created.

        Parameters
        ----------
        solution : :class:`.Solution`
            A solution object handle to use in this analysis. If not specified, a new
            solution instance is created and returned.

        Returns
        -------
        soln : :class:`.Solution`
            The solution object to be used by this analysis.
        """
        if solution is None:
            if name is None:
                name = f"{self.analysis_type.name}"
            solution = Solution(name)
        else:
            if name is not None:
                warnings.warn(
                    "Ignoring 'name' arg passed to use_solution as this is only used "
                    "if no 'solution' object is passed to this method."
                )

        if self.solution:
            logger.warn("Replacing the existing solution object handle kept by the analysis.")

        self.__solution = solution
        logger.info('Associated solution "%s" with the analysis.', self.solution.name)
        return self.solution


def _get_lock_names(lock, named_settings):
    if type(lock) == bool:
        to_lock = named_settings
    elif isinstance(lock, str):
        to_lock = (lock,)
    else:
        to_lock = lock

    return to_lock
