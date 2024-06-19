"""Base analysis object and associated logic."""

from contextlib import contextmanager
import os
import warnings

from . import _SESSION
from .enums.analyses import AnalysisType
from .results import Output, Solution
from .utilities import com


class Analysis:
    """A representation of an analysis from the ZOS-API.

    This class acts as a wrapper around the corresponding API analysis object
    and settings interface. Methods are provided for retrieving and updating the
    settings, including temporarily via context managed scopes, and for executing
    the analysis --- returning :class:`.Output` objects which contain the results
    from the execution.

    Each analysis has a pre-defined set of setting name aliases for convenience; see
    :attr:`.Analysis.settings_aliases`. Additional aliases can be registered through
    the `settings_aliases` argument on construction of this object, or by calling
    :meth:`.Analysis.register_aliases`.

    Analysis instances are, preferably, to be created via the :meth:`.ZOS.make_analyis`
    and :meth:`.ZOS.make_managed_analyis` methods; using the :class:`.ZOS` object that
    was instantiated via a launch call. Direct instantiation is not recommended.

    Access the underlying ZOS-API types via:

      - :attr:`.Analysis.COM_analysis` --- gets the COM API analysis object.
      - :attr:`.Analysis.COM_settings` --- gets the COM API settings object.
    """

    def __init__(self, analysis_type, settings_aliases: dict = None):
        """Construct the analysis."""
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
        COM_idm = _SESSION.zos.ZOSAPI.Analysis.AnalysisIDM(self.analysis_type.value)
        self.__COM_analysis = _SESSION.zos.TheSystem.Analyses.New_Analysis(COM_idm)

        # and also the COM interface type
        self.__COM_settings = com.getsettingsinterface(self.analysis_type)(
            self.COM_analysis.GetSettings()
        )
        self.__COM_setting_names = com.getsettingnames(self.COM_settings)

        self.__settings_aliases = com.getsettingsaliases(self.analysis_type)
        if settings_aliases:
            self.__settings_aliases.update(settings_aliases)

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
    def COM_analysis(self):
        """The underlying ZOS-API analysis object."""
        return self.__COM_analysis

    @property
    def COM_settings(self):
        """The underlying ZOS-API analysis settings object."""
        return self.__COM_settings

    @property
    def locked_settings(self):
        """Names of the settings which are currently locked."""
        return self.__locked_settings.copy()

    @property
    def settings_aliases(self):
        """Dict of aliases for setting names."""
        return self.__settings_aliases.copy()

    @property
    def solution(self):
        """The :class:`.Solution` object associated with the analysis.

        If not ``None``, then any calls to :meth:`.Analysis.run` on this analysis
        will result in the returned output being appended to the solution.
        """
        return self.__solution

    def __update_settings(self, cfg_file: str, **kwargs):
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

            if not self.COM_settings.LoadFrom(cfg_file):
                raise RuntimeError(f"The file '{cfg_file}' could not be loaded.")

        prev_values = {}
        for name, value in kwargs.items():
            # Grab the name as it appears in the COM settings
            COM_name = _validate_name(self.__settings_aliases.get(name) or name)
            if COM_name in self.__COM_setting_names:
                if COM_name in self.__locked_settings:
                    warnings.warn(f"The setting '{name}' is locked and will not be updated.")
                    continue

                setting_value = getattr(self.COM_settings, COM_name)
                setting_type = type(setting_value)
                # cache the current value
                # TODO (sjr) May need to copy setting_value here
                prev_values[COM_name] = setting_value
                try:
                    match COM_name:
                        case "Surface":
                            if isinstance(value, str) and value.casefold() == "image":
                                self.COM_settings.Surface.UseImageSurface()
                            else:
                                self.COM_settings.Surface.SetSurfaceNumber(int(value))
                        case "Detector":
                            self.COM_settings.Detector.SetDetectorNumber(int(value))
                        case "Field":
                            if isinstance(value, str) and value.casefold() == "all":
                                self.COM_settings.Field.UseAllFields()
                            else:
                                self.COM_settings.Field.SetFieldNumber(int(value))
                        case "Wavelength":
                            if isinstance(value, str) and value.casefold() == "all":
                                self.COM_settings.Wavelength.UseAllWavelengths()
                            else:
                                self.COM_settings.Wavelength.SetWavelengthNumber(int(value))
                        case _:
                            if type(value) == setting_type:
                                setattr(self.COM_settings, COM_name, value)
                            # The setting type is often an enum from the COM module, so our
                            # value will likely be of a different type. Here we attempt to
                            # "marshall" the value into the correct type for the setting.
                            else:
                                if isinstance(value, str):
                                    setattr(
                                        self.COM_settings, COM_name, getattr(setting_type, value)
                                    )
                                else:
                                    if hasattr(value, "value"):  # value is enum-like
                                        value = value.value
                                    setattr(self.COM_settings, COM_name, setting_type(value))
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
            self.COM_analysis.Close()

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
        key : (str | None)
            The name / alias of the setting value to retrieve, or not specified to
            obtain all the setting names and values as a dict.

        Returns
        -------
        value : (Any | dict[str, Any])
            The value of the specified setting name if `key` was given, otherwise
            a dict of all the setting name (and alias) to value mappings.
        """
        if key is None:
            sd = {
                COM_name: getattr(self.COM_settings, COM_name)
                for COM_name in self.__COM_setting_names
            }
            for alias, COM_name in self.__settings_aliases.items():
                if COM_name in sd:
                    sd[alias] = sd[COM_name]

            return sd

        COM_name = self.__settings_aliases.get(key, key)
        if COM_name not in self.__COM_setting_names:
            raise KeyError(
                f"The argument '{key}' does not correspond to a valid setting "
                "for this analysis, or no alias has been created for this name."
            )

        return getattr(self.COM_settings, COM_name)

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
            sn = tuple(self.__settings_aliases.get(arg) or arg for arg in args)

        self.__locked_settings.update(sn)

    def register_aliases(self, **kwargs):
        """Register new settings names aliases via keyword arguments."""
        self.__settings_aliases.update(**kwargs)

    def run(self, key=None, label=None, **kwargs):
        """Execute the analysis using settings specified via keyword arguments.

        Parameters
        ----------
        key : (str | None)
            An optional key to assign to the :class:`.Output` object generated from
            this run call. This can be used to conveniently access the results when
            storing the outputs in a :class:`.Solution` instance. If this is not
            specified, but ``label`` is, then the ``key`` will be set equal to the
            ``label``.

        label : (str | None)
            An optional label to assign to the :class:`.Output` object generated from
            this run call. If the output is stored in a :class:`.Solution` instance,
            then this label is grabbed when performing the automated plotting from that
            object. If this is not specified, but ``key`` is, then the ``label`` will
            be set equal to the ``key``.

        kwargs : dict
            The settings to use for this analysis execution, specified as keyword
            arguments. Note: a settings .cfg file can also be specified here via
            the name `cfg_file`.

        Returns
        -------
        out : :class:`.Output`
            An object containing the results from the analysis execution.
        """
        with self.temp_settings(lock=True, **kwargs):
            self.COM_analysis.ApplyAndWaitForCompletion()

        output = Output(self.COM_analysis.GetResults(), self.analysis_type, key, label)
        if self.__solution:
            self.__solution.append(output)

        return output

    def settings(self, cfg_file: str = None, lock=False, **kwargs) -> dict[str]:
        """Specify / retrieve values for the settings of the analysis.

        If the path to a .cfg file is given (via the argument `cfg_file`), then the settings
        are loaded from this file first. Then, any settings specified via keyword arguments
        are used. Note that any settings in `kwargs` will override the corresponding settings
        in `cfg_file`.

        Parameters
        ----------
        cfg_file : (str | None)
            An optional .cfg file to load settings from.

        lock : (bool | str | Iterable[str]), optional
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the settings specified via ``kwargs`` will be locked.

        kwargs : dict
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
                        self.COM_settings.Surface.SetSurfaceNumber(value.GetSurfaceNumber())
                    case "Detector":
                        self.COM_settings.Detector.SetDetectorNumber(value.GetDetectorNumber())
                    case "Field":
                        self.COM_settings.Field.SetFieldNumber(value.GetFieldNumber())
                    case "Wavelength":
                        self.COM_settings.Wavelength.SetWavelengthNumber(
                            value.GetWavelengthNumber()
                        )
                    case _:
                        setattr(self.COM_settings, name, value)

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
                name = self.__settings_aliases.get(arg)
                sname = name if name else arg
                try:
                    self.__locked_settings.remove(sname)
                except KeyError:
                    warnings.warn(
                        f"Setting '{sname}' is invalid, or is already unlocked. The "
                        f"currently locked settings are: {', '.join(self.locked_settings)}"
                    )

    def use_solution(self, solution: Solution = None):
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
            solution = Solution()

        if self.solution:
            warnings.warn("Replacing the existing solution object handle kept by the analysis.")

        self.__solution = solution
        return self.solution


def _get_lock_names(lock, named_settings):
    if type(lock) == bool:
        to_lock = named_settings
    elif isinstance(lock, str):
        to_lock = (lock,)
    else:
        to_lock = lock

    return to_lock
