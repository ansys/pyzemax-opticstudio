"""Base tool object and associated logic."""

from contextlib import contextmanager
import logging
from pathlib import Path
import weakref

from alive_progress import alive_bar

from ..enums.tools import ToolType
from ..utilities import com
from ..utilities.misc import timed_op

logger = logging.getLogger(__name__)


# TODO (sjr) There is some cross-over with some of the code used here and the Analysis class,
#            particularly with the way I'm handling settings. Might be worth making a base
#            class for both Analysis and Tool to derive from.


class Tool:
    """A representation of a tool from the ZOS-API."""

    _setting_aliases: dict[str, str] = {}
    _nonread_settings: tuple[str] = ()

    def __init__(self, tool_type: ToolType | str, opsys=None):
        """Construct the tool."""
        from .. import _SESSION
        from ..opsys import OpticalSystem

        if isinstance(tool_type, str):
            tool_type = getattr(ToolType, tool_type)

        self.__tool_type = ToolType(tool_type)

        if opsys:  # Use a specified optical system
            if isinstance(opsys, str):
                opsys_name = opsys
                opsys = _SESSION.zos.get_system(opsys_name)
                if opsys is None:
                    raise ValueError(f"No optical system of name '{opsys_name}' exists!")

            # TODO (sjr) Need to add checks to ensure that opsys is correct derived type
            #            of OpticalSystem for the tool
            if not isinstance(opsys, OpticalSystem):
                raise TypeError("Expected opsys argument to be of type OpticalSystem.")
        else:  # Default to the primary system
            opsys = _SESSION.zos.primary_system

        self.__TheTool = getattr(opsys.TheSystem.Tools, f"Open{self.tool_type.name}")()
        if not self.TheTool:
            raise RuntimeError(
                f"Unable to open a new '{self.tool_type.name}' instance. Ensure you have closed "
                "any other tools which may be blocking this one before continuing."
            )
        com_unreadable = tuple(self._setting_aliases[name] for name in self._nonread_settings)
        self.__COM_setting_names = com.getsettingnames(self.TheTool, com_unreadable)

        self.__opsys = weakref.ref(opsys)

        self.__is_valid = True

    def __del__(self):
        """Close the underlying tool on deletion."""
        self.close()

    def __enter__(self):
        """Context-manager entry point, returns this instance."""
        return self

    def __exit__(self, *exc):
        """Context-manager exit point, closes the tool."""
        self.close()

    def __update_settings(self, **kwargs) -> dict[str]:
        def _validate_name(com_name: str):
            if not com_name:
                return com_name

            # Ensure name is in PascalCasing format
            return com_name[0].upper() + ("" if len(com_name) == 1 else com_name[1:])

        com_unreadable = tuple(self._setting_aliases[name] for name in self._nonread_settings)
        prev_values = {}
        for name, value in kwargs.items():
            COM_name = _validate_name(self._setting_aliases.get(name) or name)
            if COM_name not in com_unreadable and COM_name not in self.__COM_setting_names:
                raise KeyError(
                    f"The argument '{name}', with COM conversion '{COM_name}', does not correspond to "
                    "a valid setting for this tool, or no alias has been created for this name."
                )

            if COM_name in com_unreadable:
                setting_value = getattr(self, name)
            else:
                setting_value = getattr(self.TheTool, COM_name)
            if isinstance(setting_value, Path):
                setting_value = str(setting_value)

            setting_type = type(setting_value)
            prev_values[COM_name] = setting_value
            try:
                if type(value) == setting_type:
                    setattr(self.TheTool, COM_name, value)
                else:
                    if isinstance(value, str):
                        if COM_name == "SampleSize" or COM_name == "Sampling":
                            if not value.startswith("S_"):
                                value = f"S_{value}"

                        setattr(
                            self.TheTool,
                            COM_name,
                            getattr(setting_type, value.strip()),
                        )
                    else:
                        if hasattr(value, "value"):  # value is enum-like
                            value = value.value
                        setattr(self.TheTool, COM_name, setting_type(value))
            except:
                raise ValueError(f"Invalid value '{value}' for setting '{name}'.")

        return prev_values

    @property
    def settings_aliases(self):
        """Dict of aliases for setting names."""
        return self._setting_aliases.copy()

    @property
    def tool_type(self) -> ToolType:
        """The tool type."""
        return self.__tool_type

    @property
    @com.raise_if_owner_destroyed("system", "analysis")
    def opsys(self):
        """The :class:`.OpticalSystem` associated with this tool."""
        return self.__opsys()

    @property
    @com.raise_if_disconnected
    def TheTool(self):
        """The underlying ZOS-API tool object.

        Type: Derivative of base ``ZOSAPI.Tools.ISystemTool``
        """
        return self.__TheTool

    def close(self):
        """Close the tool instance."""
        if self.__is_valid:
            self.TheTool.Close()

        self.__is_valid = False

    def get(self, key: str = None):
        """Get the value of the setting specified by the name `key`.

        If `key` is None, returns a dict of all the setting names and values.

        The `key` can be either the full name of the setting as defined in the API, or
        an alias if it exists in :attr:`.Tool.settings_aliases`.

        If `key` is None, the returned dict will contain the mappings of the API setting
        names to their values; as well as mappings for the aliases to these same values.

        .. note::

            The returned dict, when `key` is not specified, is *not* a view of the
            settings held by the tool; i.e. modifying the values of this dict
            does not modify the tool settings.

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
                COM_name: getattr(self.TheTool, COM_name) for COM_name in self.__COM_setting_names
            }
            for alias, COM_name in self._setting_aliases.items():
                if COM_name in sd:
                    sd[alias] = sd[COM_name]
                else:
                    if alias in self._nonread_settings:
                        sd[alias] = getattr(self, alias)

            return sd

        if key in self._nonread_settings:
            return getattr(self, key)

        COM_name = self._setting_aliases.get(key, key)
        if COM_name not in self.__COM_setting_names:
            raise KeyError(
                f"The argument '{key}' does not correspond to a valid setting "
                "for this tool, or no alias has been created for this name."
            )

        return getattr(self.TheTool, COM_name)

    def _base_run_block(self, show_progress: bool):
        opsys_name = self.opsys.name
        logger.info("Running a %s on system '%s'", self.tool_type.name, opsys_name)
        logger.debug("With the following settings: %s", self.settings())

        if show_progress:
            success = self.TheTool.Run()
            if success:
                with alive_bar(
                    manual=True, title=f"Running {self.tool_type.name}", force_tty=True
                ) as bar:
                    prev_progress = 0
                    while self.TheTool.IsRunning:
                        progress = int(self.TheTool.Progress)
                        if progress > prev_progress:
                            bar(progress / 100)
                            prev_progress = progress
                    bar(1)
            success = self.TheTool.Succeeded
            self.TheTool.WaitForCompletion()
        else:
            dur, success = timed_op(lambda: self.TheTool.RunAndWaitForCompletion())
            logger.info(f"{self.tool_type.name} on system '{opsys_name}' completed in {dur:.3f~#P}")

        if not success:
            # TODO (sjr) Add error message, need to see where to grab this from
            raise RuntimeError(
                f"Execution of {self.tool_type.name} tool, on system '{opsys_name}', failed"
            )

    def run(self, show_progress: bool = False, **kwargs):
        """Execute the tool, and wait for completion, using settings specified via keyword arguments.

        Any settings specified here will be reset to their values prior to this method call on
        completion. To keep setting values, use the :meth:`.Tool.settings` method, or the
        corresponding properties of the tool class you instantiated.

        Parameters
        ----------
        kwargs : Keyword Arguments
            The settings to use for this tool execution, specified as keyword arguments.
        """
        with self.temp_settings(**kwargs):
            self._base_run_block(show_progress)

    def settings(self, **kwargs) -> dict[str]:
        """Specify / retrieve values for the settings of the tool.

        Parameters
        ----------
        kwargs : Keyword Arguments
            The names and value of the settings to set, specified as keyword arguments.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        self.__update_settings(**kwargs)
        return self.get()

    @contextmanager
    def temp_settings(self, **kwargs):
        """Use temporary settings in a context managed scope.

        See Also
        --------
        :meth:`.Tool.settings`
        """
        prev_values = {}
        try:
            # Store the current setting values
            prev_values = self.__update_settings(**kwargs)

            yield
        finally:
            # and reset once done
            for name, value in prev_values.items():
                setattr(self.TheTool, name, value)
