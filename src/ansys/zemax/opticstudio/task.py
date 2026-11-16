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

"""Base logic and generic setting views for analyses and tools."""

import abc
from contextlib import contextmanager
import logging
from pathlib import Path
import shutil
import tempfile
from typing import Any, ClassVar, Iterable, Literal
import warnings
import weakref

from ._setting_info import _SettingInfo
from ._typing import Self
from .component import Component
from .env import _DETAIL_LOG_LEVEL, logdetail, logtrace, temp_log_level
from .exceptions import UnsupportedAttributeError
from .nsc_objects.faces import NscObjectFace
from .nsc_objects.nscobj import NscObject
from .opsys.nsc import NscSequence, NscSequenceGroup, NscSystem
from .opsys.seq import SeqSystem
from .results import Output
from .results.solution import OutputSolution
from .sysdata.field import Field
from .sysdata.wavelength import Wavelength
from .utilities import net
from .utilities.json import dump as _json_dump
from .utilities.json import load as _json_load
from .utilities.misc import PrintableBase
from .utilities.net import get_zosapi_symbol
from .utilities.refs import get_owning_opsys, resolve_opsys
from .utilities.strings import get_longest, indent, quoted

logger = logging.getLogger(__name__)


class SettingsView(PrintableBase):
    """View of the settings of a task object."""

    def __init__(self, task: "Task", has_interface: bool):
        """Initialize the settings view."""
        self.__task = weakref.ref(task)
        self.__has_interface = has_interface
        self.__tmp_cfg_path: Path | None = None
        self.__delay_cfg_reload = False
        self.__default_settings_path: Path | Literal[False] | None = None

        unreadable = tuple(task._setting_metadata[name].name for name in task._unreadable_settings)
        self.__no_interface_settings_cache: dict[str, Any] = {}
        if self.__has_interface:
            self.__COMNames = net.getsettingnames(task._TheSettingsInterface, unreadable=unreadable)
        else:
            self.__COMNames = ()

            with tempfile.NamedTemporaryFile(suffix=".cfg") as tmp_f:
                self.__tmp_cfg_path = Path(tmp_f.name)

            if task._TheSettingsInterface.SaveTo(str(self.__tmp_cfg_path)):
                logger.debug(
                    "Created a temporary CFG file at '%s'. This will be used internally to set "
                    "setting values, as %s has no underlying ZOS-API settings interface.",
                    self.__tmp_cfg_path,
                    task.name,
                )
            else:
                msg = f"Could not create a temporary CFG file at '{self.__tmp_cfg_path}'!"
                logger.error(msg)
                raise RuntimeError(msg)

        self.__locked = set()
        self.__in_tmp_reset_stage = False

        if not hasattr(task._TheSettingsInterface, "Reset"):
            with tempfile.NamedTemporaryFile(suffix=".json") as tmp_f:
                self.__default_settings_path = Path(tmp_f.name)

            with temp_log_level("WARN"):
                try:
                    self.export_json(self.__default_settings_path)
                except Exception as ex:
                    logger.warning(
                        "Attempted to store default settings for %s to temporary JSON file at '%s', "
                        "as it does not have a native Reset method for its settings interface, but an "
                        "error occurred: %s",
                        task.name,
                        self.__default_settings_path,
                        ex,
                    )
                    self.__default_settings_path = False

            if self.__default_settings_path:
                logger.debug(
                    "Stored default settings to temporary JSON file at '%s', as %s does "
                    "not have a native Reset method for its settings interface.",
                    self.__default_settings_path,
                    task.name,
                )

    def _cleanup(self):
        """Clean-up any temporary resources held by the settings."""
        if self.__tmp_cfg_path and self.__tmp_cfg_path.is_file():
            self.__tmp_cfg_path.unlink()
            logger.debug("Deleted temporary CFG file at '%s'.", self.__tmp_cfg_path)

        if self.__default_settings_path and self.__default_settings_path.is_file():
            self.__default_settings_path.unlink()
            logger.debug(
                "Deleted temporary default settings JSON file at '%s'.",
                self.__default_settings_path,
            )

    def __str__(self) -> str:
        """Make a string representation of the settings."""
        names = self.names
        len_longest_name = len(get_longest(names))

        s = ""
        for name in names:
            pad = " " * (len_longest_name - len(name))
            s += name + pad + " : "
            value = getattr(self, name)
            if descr := getattr(value, "description", None):
                s += descr
            else:
                if isinstance(value, (str, Path)):
                    s += quoted(value)
                else:
                    s += str(value)
            s += "\n"
        return s.strip()

    def __getattr__(self, name: str) -> Any:
        """Get the setting value with given ``name``."""
        task = self.owner

        if name in task._unreadable_settings:
            return getattr(task, name)

        if not self.__has_interface:
            if value := self.__no_interface_settings_cache.get(name, None):
                logger.debug("Retrieved cached value of setting '%s': %s", name, value)
                return value

            raise AttributeError(
                f"The task '{task.name}' has no specific settings interface in the underlying "
                f"ZOS-API, and the setting '{name}' has not been set yet, so its value is unknown OR "
                f"it is not a valid setting through the current interface."
            )

        info = task._setting_metadata.get(name, _SettingInfo(name))
        com_name = info.name
        info.raise_if_unsupported(name)

        if "/" in com_name:
            getter, _ = [s.strip() for s in com_name.split("/")]
            value = getattr(task._TheSettingsInterface, getter)()
        else:
            if com_name not in self.__COMNames:
                raise AttributeError(f"No setting named '{name}' exists!")

            value = getattr(task._TheSettingsInterface, com_name)

        # Convert .NET Enum objects into strings of their name
        if COMTypeMethod := getattr(value, "GetType", None):
            if getattr(COMTypeMethod(), "IsEnum", False):
                value = str(value)

        # Use the custom converter function if the setting has one defined
        if info.converter:
            return info.converter(value, task.opsys, self)

        # TODO (sjr) Block below can be removed eventually in favour of using
        #            the converter functions for specific settings. For now, it
        #            is left to support generic task settings.

        # Handle some special cases, return a nice object rather than an obscure .NET type
        match com_name:
            case "Surface":
                if isinstance(value, get_zosapi_symbol("Analysis.Settings.IAS_Surface")):
                    surf_num = int(value.GetSurfaceNumber())  # pyright: ignore[reportAttributeAccessIssue]
                else:
                    surf_num = int(value)
                return task.opsys[surf_num] if surf_num > 0 else task.opsys.image_surface
            case "Field":
                if isinstance(value, get_zosapi_symbol("Analysis.Settings.IAS_Field")):
                    fnum = int(value.GetFieldNumber())  # pyright: ignore[reportAttributeAccessIssue]
                else:
                    fnum = int(value)
                return task.opsys.get_field(fnum) if fnum > 0 else "all"
            case "Wavelength":
                if isinstance(value, get_zosapi_symbol("Analysis.Settings.IAS_Wavelength")):
                    wnum = int(value.GetWavelengthNumber())  # pyright: ignore[reportAttributeAccessIssue]
                else:
                    wnum = int(value)
                return task.opsys.get_wavelength(wnum) if wnum > 0 else "all"
            case "SampleSize" | "Sampling":
                return str(value).replace("S_", "")

        return value

    def __setattr__(self, name: str, value):
        """Set the setting ``value`` with given ``name``."""
        if name.startswith("_"):
            return super().__setattr__(name, value)

        task = self.owner
        opsys = task.opsys

        if name in self.__locked:
            logger.warning("The setting '%s' is locked and will not be updated.", name)
            return

        info = task._setting_metadata.get(name, _SettingInfo(name))
        com_name = info.name
        info.raise_if_unsupported(name)

        # Run the validation function, associated with the setting, on the given value
        if info.validator:
            try:
                display_value = quoted(value) if isinstance(value, (str, Path)) else value
                try:
                    logtrace(logger, "Value of setting '%s' before validation: %s", name, display_value)
                except:
                    logtrace(
                        logger,
                        "Value of setting '%s' before validation could not be logged, this may be "
                        "due to a change in an underlying type which invalidated reference(s).",
                        name,
                    )
                value = info.validator(value, opsys, self)
                display_value = quoted(value) if isinstance(value, (str, Path)) else value
                logtrace(logger, "Value of setting '%s' after validation: %s", name, display_value)
            except:
                logger.exception("Validation of setting '%s' failed:", name)
                raise

        if info.callback:
            try:
                if not info.callback(value, self):
                    logtrace(
                        logger,
                        "Callback function for setting '%s' returned False, so the setting value will not be updated.",
                        name,
                    )
                    return
            except:
                logger.exception("Callback function for setting '%s' raised an exception:", name)
                raise

        # The setting has a flag-like setting linked to it, so toggle the
        # state of that based on the return from the validator
        if info.linked_flag:
            if value is None or not value:
                setattr(self, info.linked_flag, False)
                return
            else:
                setattr(self, info.linked_flag, True)

        if isinstance(value, Path):
            value = str(value)

        Settings = task._TheSettingsInterface
        if not self.__has_interface:
            com_name = com_name.upper()
            if an_type := getattr(task, "analysis_type", None):
                if prefix := net.getsettingstypecodeprefix(an_type):
                    if not com_name.startswith(prefix):
                        com_name = f"{prefix}_{com_name}"

            # Enable use of objects like Surface, Field, etc.
            cast_value = getattr(value, "number", value)
            if "WAVE" in com_name or "FIELD" in com_name:
                if isinstance(value, str) and value.casefold() == "all":
                    cast_value = 0
            if Settings.ModifySettings(str(self.__tmp_cfg_path), com_name, str(cast_value)):
                logger.debug(
                    "Set '%s' to %s, via temporary CFG file: '%s'",
                    com_name,
                    cast_value,
                    self.__tmp_cfg_path,
                )
                if not self.__delay_cfg_reload:
                    self.__reload_tmp_cfg()
                self.__no_interface_settings_cache[name] = value
                self.__no_interface_settings_cache[com_name] = value
            else:
                msg = (
                    f"Could not set '{com_name}' to {cast_value} via temporary CFG file "
                    f"'{self.__tmp_cfg_path}'. This indicates that: '{com_name}' is not an "
                    f"expected setting name for this task, OR {value} is not of a valid type "
                    f"for this setting, OR '{self.__tmp_cfg_path}' could not be written to."
                )
                logger.error(msg)
                raise ValueError(msg)

            return

        if name in task._unreadable_settings:
            # For unreadable settings, set the value directly on the task object
            # using its property setter, not on the Settings interface
            setattr(task, name, value)
            return

        if "/" in com_name:
            _, setter = [s.strip() for s in com_name.split("/")]
            logtrace(
                logger,
                "Calling setter '%s' for setting '%s' with value '%s'",
                setter,
                name,
                value,
            )
            status = str(getattr(Settings, setter)(value))
            if status and status != "True":
                logger.warning(
                    "Setting '%s' with value '%s' returned unexpected status: '%s'",
                    name,
                    value,
                    status,
                )
            return

        if com_name not in self.__COMNames:
            raise AttributeError(f"No setting named '{name}' exists!")
        value_type = type(getattr(Settings, com_name))

        match com_name:
            case "Surface":
                self.__set_surface(com_name, Settings, opsys, value)
            case "Detector":
                self.__set_detector(com_name, Settings, opsys, value)
            case "Field":
                self.__set_field(com_name, Settings, opsys, value)
            case "Wavelength":
                self.__set_wavelength(com_name, Settings, opsys, value)
            case _:
                try:
                    if info.needs_special_setter is not None:
                        match info.needs_special_setter:
                            case "Surface":
                                self.__set_surface(com_name, Settings, opsys, value)
                            case "NscObject":
                                self.__set_nsc_object(com_name, Settings, opsys, value)
                            case "NscObjectFace":
                                self.__set_nsc_object_face(com_name, Settings, opsys, value)
                            case "Detector":
                                self.__set_detector(com_name, Settings, opsys, value)
                            case "Field":
                                self.__set_field(com_name, Settings, opsys, value)
                            case "NscSequenceGroup":
                                self.__set_nsc_sequence_group(com_name, Settings, opsys, value)
                            case "NscSequence":
                                self.__set_nsc_sequence(com_name, Settings, opsys, value)
                            case "Wavelength":
                                self.__set_wavelength(com_name, Settings, opsys, value)
                        return

                    if type(value) == value_type:
                        logtrace(
                            logger,
                            "Setting '%s' (type: %s) with value %s (type: %s)",
                            com_name,
                            value_type,
                            value,
                            type(value),
                        )
                        setattr(Settings, com_name, value)
                    # The setting type is often an enum from the COM module, so our
                    # value will likely be of a different type. Here we attempt to
                    # "marshall" the value into the correct type for the setting.
                    else:
                        if isinstance(value, str):
                            if com_name == "SampleSize" or com_name == "Sampling":
                                if "_" not in value:
                                    value = f"S_{value}"

                            value = getattr(value_type, value.strip())
                            logtrace(
                                logger,
                                "Setting '%s' (type: %s) with value '%s'",
                                com_name,
                                value_type,
                                value,
                            )
                            setattr(Settings, com_name, value)
                        else:
                            value = getattr(value, "value", value)
                            logtrace(
                                logger,
                                "Setting '%s' (type: %s) with value %s",
                                com_name,
                                value_type,
                                value,
                            )
                            setattr(Settings, com_name, value_type(value))
                except Exception as ex:
                    if self.__in_tmp_reset_stage:
                        # We are in the stage of temp_settings where previous setting
                        # values are being restored...
                        if isinstance(ex, TypeError) and "read-only" in str(ex):
                            # ... and so if the setting is read-only in the ZOS-API,
                            #     we will simply do nothing here and move on
                            return

                    logger.error(
                        "An error occurred when trying to set '%s' with value '%s':\n\t%s",
                        name,
                        value,
                        str(ex),
                    )
                    raise ValueError(str(ex))

    def __set_surface(self, TheName, TheSettings, opsys, value):
        SurfaceSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(SurfaceSettings, get_zosapi_symbol("Analysis.Settings.IAS_Surface"))
        if isinstance(value, str):
            value = opsys[value]
        if isinstance(value, Component):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(f"Surface {value} is associated with a different optical system to the analysis!")
            logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
            if is_special_type:
                SurfaceSettings.SetSurfaceNumber(value.number)
            else:
                SurfaceSettings = value.number
                setattr(TheSettings, TheName, value.number)
        else:
            logtrace(logger, "Setting '%s' with integer value: %s", TheName, int(value))
            if is_special_type:
                SurfaceSettings.SetSurfaceNumber(int(value))
            else:
                SurfaceSettings = int(value)
                setattr(TheSettings, TheName, int(value))

    def __set_nsc_object(self, TheName, TheSettings, opsys, value):
        ObjectSettings = getattr(TheSettings, TheName)
        # Note: There is no IAS_NscObject interface in the ZOS-API currently, but if one is added in the
        #       future then replace below with:
        # is_special_type = isinstance(ObjectSettings, get_zosapi_symbol("Analysis.Settings.IAS_NscObject"))
        is_special_type = False
        if isinstance(value, str):
            value = opsys[value]
        if isinstance(value, Component):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(
                    f"NSC object {value.description} is associated with a different optical system to the analysis!"
                )
            logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
            if is_special_type:
                ObjectSettings.SetObjectNumber(value.number)
            else:
                ObjectSettings = value.number
                setattr(TheSettings, TheName, value.number)
        else:
            logtrace(logger, "Setting '%s' with integer value: %s", TheName, int(value))
            if is_special_type:
                ObjectSettings.SetObjectNumber(int(value))
            else:
                ObjectSettings = int(value)
                setattr(TheSettings, TheName, int(value))

    def __set_nsc_object_face(self, TheName, TheSettings, opsys, value):
        ObjectSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(ObjectSettings, get_zosapi_symbol("Analysis.Settings.IAS_ObjectFace"))
        if isinstance(value, NscObjectFace):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(f"{value.description} is associated with a different optical system to the analysis!")
            if is_special_type:
                if hasattr(TheSettings, "GetObjectFaceList") and callable(getattr(TheSettings, "GetObjectFaceList")):
                    logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
                    face_name_list = [str(s) for s in TheSettings.GetObjectFaceList()]
                    try:
                        ObjectSettings.SetObjectFaceNumber(face_name_list.index(value.element_str))
                    except ValueError:
                        raise ValueError(
                            f"{value.description} is not a valid face for the current analysis! Valid object-face "
                            f"combinations are: {', '.join(face_name_list)}"
                        )
                else:
                    is_special_type = False

            if not is_special_type:
                if hasattr(TheSettings, "SetObjectFace") and callable(getattr(TheSettings, "SetObjectFace")):
                    logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
                    TheSettings.SetObjectFace(value.owner.number, value.number)
                else:
                    raise RuntimeError(
                        f"Cannot set {value.description} on the current NSC object - unrecognized interface!"
                    )
        else:
            raise NotImplementedError(f"Cannot set NSC object face with value of type {type(value)}!")

    def __set_detector(self, TheName, TheSettings, opsys, value):
        DetectorSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(DetectorSettings, get_zosapi_symbol("Analysis.Settings.IAS_Detector"))
        if isinstance(value, str):
            value = opsys[value]
        if isinstance(value, NscObject):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(
                    f"NSC object {value.description} is associated with a different optical system to the analysis!"
                )
            if not value.is_detector:
                raise ValueError(f"NSC object {value.description} is not a detector!")
            logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
            if is_special_type:
                DetectorSettings.SetDetectorNumber(value.number)
            else:
                DetectorSettings = value.number
                setattr(TheSettings, TheName, value.number)
        else:
            if isinstance(value, get_zosapi_symbol("Analysis.Settings.IAS_Detector")):
                value = int(value.GetDetectorNumber())

            logtrace(logger, "Setting '%s' with integer value: %s", TheName, int(value))
            if is_special_type:
                DetectorSettings.SetDetectorNumber(int(value))
            else:
                DetectorSettings = int(value)
                setattr(TheSettings, TheName, int(value))

    def __set_field(self, TheName, TheSettings, opsys, value):
        FieldSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(FieldSettings, get_zosapi_symbol("Analysis.Settings.IAS_Field"))
        if isinstance(value, str):
            if value.casefold() == "all":
                if is_special_type:
                    FieldSettings.UseAllFields()
                else:
                    if hasattr(TheSettings, "SetFieldsAll") and callable(getattr(TheSettings, "SetFieldsAll")):
                        TheSettings.SetFieldsAll()
                    else:
                        # Note: I3DViewerExport unfortunately doesn't define a SetFieldsAll method, but it treats
                        #       a field number of -1 as "all fields", so we will do that here for compatibility
                        from .tools.seq_3dview_export import Seq3DViewExportTool

                        FieldSettings = -1 if isinstance(self.owner, Seq3DViewExportTool) else 0
                return
            else:
                value = opsys.system_data.fields[value]
        if isinstance(value, Field):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(f"Field {value} is associated with a different optical system to the analysis!")
            logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
            if is_special_type:
                FieldSettings.SetFieldNumber(value.number)
            else:
                FieldSettings = value.number
        else:
            logtrace(logger, "Setting '%s' with integer value: %s", TheName, int(value))
            if is_special_type:
                FieldSettings.SetFieldNumber(int(value))
            else:
                FieldSettings = int(value)

    def __set_nsc_sequence_group(self, TheName, TheSettings, opsys, value):
        ObjectSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(ObjectSettings, get_zosapi_symbol("Analysis.Settings.IAS_Group"))
        if isinstance(value, str):
            if value.casefold() == "all":
                if is_special_type:
                    ObjectSettings.UseAllGroups()
                    return
            else:
                value = opsys.sequences.get_group(value)
                if value is None:
                    raise ValueError(f"NSC sequence group '{value}' does not exist in the current system!")
        if isinstance(value, NscSequenceGroup):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(
                    f"NSC sequence group {value} is associated with a different optical system to the analysis!"
                )
            if is_special_type:
                if hasattr(TheSettings, "GetGroupList") and callable(getattr(TheSettings, "GetGroupList")):
                    logtrace(logger, "Setting '%s' with value: %s", TheName, value.name)
                    group_name_list = [str(s) for s in TheSettings.GetGroupList()]
                    try:
                        ObjectSettings.SetGroupNumber(group_name_list.index(value.name))
                    except ValueError:
                        raise ValueError(
                            f"NSC sequence group {value} is not a valid group for the current analysis! Valid groups "
                            f"are: {', '.join(group_name_list)}"
                        )
                else:
                    is_special_type = False

            if not is_special_type:
                if hasattr(TheSettings, "SetGroup") and callable(getattr(TheSettings, "SetGroup")):
                    logtrace(logger, "Setting '%s' with value: %s", TheName, value.name)
                    TheSettings.SetGroup(value.name)
                else:
                    setattr(TheSettings, TheName, value.name)
        else:
            raise NotImplementedError(f"Cannot set NSC sequence group with value of type {type(value)}!")

    def __set_nsc_sequence(self, TheName, TheSettings, opsys, value):
        ObjectSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(ObjectSettings, get_zosapi_symbol("Analysis.Settings.IAS_Sequence"))
        if isinstance(value, str):
            if value.casefold() == "all":
                if is_special_type:
                    ObjectSettings.UseAllSequences()
                    return
            else:
                value = opsys.sequences.get(value)
                if value is None:
                    raise ValueError(f"NSC sequence '{value}' does not exist in the current system!")
        if isinstance(value, NscSequence):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(f"NSC sequence {value} is associated with a different optical system to the analysis!")
            if is_special_type:
                if hasattr(TheSettings, "GetSequenceList") and callable(getattr(TheSettings, "GetSequenceList")):
                    logtrace(logger, "Setting '%s' with value: %s", TheName, value.name)
                    sequence_name_list = [str(s) for s in TheSettings.GetSequenceList()]
                    try:
                        ObjectSettings.SetSequenceNumber(sequence_name_list.index(value.name) + 1)
                    except ValueError:
                        raise ValueError(
                            f"NSC sequence {value} is not a valid sequence for the current analysis! Valid sequences "
                            f"are: {', '.join(sequence_name_list)}"
                        )
                else:
                    is_special_type = False

            if not is_special_type:
                if hasattr(TheSettings, "SetSequence") and callable(getattr(TheSettings, "SetSequence")):
                    logtrace(logger, "Setting '%s' with value: %s", TheName, value.name)
                    TheSettings.SetSequence(value.name)
                else:
                    setattr(TheSettings, TheName, value.name)
        else:
            raise NotImplementedError(f"Cannot set NSC sequence with value of type {type(value)}!")

    def __set_wavelength(self, TheName, TheSettings, opsys, value):
        WaveSettings = getattr(TheSettings, TheName)
        is_special_type = isinstance(WaveSettings, get_zosapi_symbol("Analysis.Settings.IAS_Wavelength"))
        if isinstance(value, str):
            if value.casefold() == "source":
                if hasattr(TheSettings, "UseSourceWavelength") and callable(
                    getattr(TheSettings, "UseSourceWavelength")
                ):
                    TheSettings.UseSourceWavelength()
                    return
                if is_special_type and hasattr(WaveSettings, "UseSourceWavelength"):
                    WaveSettings.UseSourceWavelength()
                    return
                raise ValueError("The current analysis does not support source wavelength mode.")
            if value.casefold() == "all":
                if is_special_type:
                    WaveSettings.UseAllWavelengths()
                else:
                    if hasattr(TheSettings, "SetWavelengthsAll") and callable(
                        getattr(TheSettings, "SetWavelengthsAll")
                    ):
                        TheSettings.SetWavelengthsAll()
                    else:
                        # Note: I3DViewerExport unfortunately doesn't define a SetWavelengthsAll method, but it treats
                        #       a wavelength number of -1 as "all waves", so we will do that here for compatibility
                        from .tools.seq_3dview_export import Seq3DViewExportTool

                        WaveSettings = -1 if isinstance(self.owner, Seq3DViewExportTool) else 0
                        setattr(TheSettings, TheName, WaveSettings)
                return
            else:
                value = opsys.system_data.wavelengths[value]
        if isinstance(value, Wavelength):
            if get_owning_opsys(value) is not opsys:
                raise ValueError(f"Wavelength {value} is associated with a different optical system to the analysis!")
            logtrace(logger, "Setting '%s' with value: %s", TheName, value.description)
            if is_special_type:
                WaveSettings.SetWavelengthNumber(value.number)
            else:
                WaveSettings = value.number
                setattr(TheSettings, TheName, value.number)
        else:
            logtrace(logger, "Setting '%s' with integer value: %s", TheName, int(value))
            if is_special_type:
                WaveSettings.SetWavelengthNumber(int(value))
            else:
                WaveSettings = int(value)
                setattr(TheSettings, TheName, int(value))

    def __reload_tmp_cfg(self):
        if self.owner._TheSettingsInterface.LoadFrom(str(self.__tmp_cfg_path)):
            logger.debug(
                "Reloaded modified settings from temporary CFG file: '%s'",
                self.__tmp_cfg_path,
            )
        else:
            msg = f"Could not reload modified settings from temporary CFG file: '{self.__tmp_cfg_path}'"
            logger.error(msg)
            raise RuntimeError(msg)

    @property
    def locked(self) -> set[str]:
        """The names of the settings which are currently locked."""
        return self.__locked.copy()

    @property
    def names(self) -> tuple[str, ...]:
        """The names of the settings (which can be used to set the setting values)."""
        supported = tuple(name for name, info in self.owner._setting_metadata.items() if info.is_supported)
        return supported or self.__COMNames

    @property
    @net.raise_if_owner_destroyed("analysis or tool", "settings view")
    def owner(self) -> "Task":
        """The :class:`.Analysis` or :class:`.Tool` which owns with these settings."""
        return self.__task()  # pyright: ignore[reportReturnType]

    def asdict(self) -> dict[str, Any]:
        """Make a dict of setting names mapping to their current values.

        Returns
        -------
        d : dict[str, Any]
            A dict mapping setting names to their values.
        """
        return {name: getattr(self, name) for name in self.names}

    def export_json(self, json_file: str | Path, **kwargs):
        """Export the settings to a JSON file.

        Parameters
        ----------
        json_file : str | pathlib.Path
            The name (possibly including path) of the JSON file to write to.
        """
        json_file = Path(json_file).with_suffix(".json").resolve()
        with open(json_file, mode="w") as fp:
            _json_dump(self.asdict(), fp, **kwargs)

        if json_file.is_file():
            logger.info(
                "Settings JSON file for '%s' successfully written to: '%s'",
                self.owner.name,
                json_file,
            )

    def get(self, name: str, default=None) -> Any | None:
        """Retrieve the value of the setting with given ``name``, or ``default`` if not found.

        Parameters
        ----------
        name : str
            Name of the setting to retrieve.

        default : Any
            Default value to return if the setting ``name`` does not exist.

            Default: None

        Returns
        -------
        value : Any
            The value of the setting.
        """
        try:
            return getattr(self, name)
        except AttributeError:
            return default

    def import_json(self, json_file: str | Path):
        """Import settings from a JSON file.

        Parameters
        ----------
        json_file : str | pathlib.Path
            The name (possibly including path) of the JSON file to read and load settings from.
        """
        with open(Path(json_file).with_suffix(".json").resolve(), mode="r") as fp:
            data = _json_load(fp, strip_metadata=False)
            if not isinstance(data, dict):
                raise RuntimeError(
                    f"Expected loaded data from '{json_file}' to be a dict " "mapping setting names to their values."
                )
            for name, value in data.items():
                setattr(self, name, value)

    def lock(self, *args):
        """Lock the specified settings.

        Settings which are locked are read-only until they are explicitly unlocked.

        Parameters
        ----------
        args : tuple[str]
            The names of the settings to lock. If not given then all of the settings are locked.
        """
        if not args:
            self.__locked.update(self.names)
        else:
            # FIXME (sjr) This currently doesn't check for invalid names in args
            self.__locked.update((name for name in args))
        logtrace(logger, "Currently locked settings: %s", self.__locked)

    def reset(self):
        """Reset the settings back to their default values."""
        if self.__default_settings_path:
            self.import_json(self.__default_settings_path)
        elif self.__default_settings_path is None:
            self.owner._TheSettingsInterface.Reset()
        else:
            logger.error(
                "The default settings for %s could not be restored, as it does not have "
                "a native Reset method for its settings interface, and the earlier attempt "
                "to store default settings to a temporary JSON file failed.",
                self.owner.name,
            )

    @contextmanager
    def temp(self, lock: bool | str | Iterable[str] = False, **kwargs):
        """Use temporary settings in a context managed scope.

        This sets values for the specified settings, and then resets all
        settings to their previous values on exit from a context managed block.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If this
            is set to True, then all the settings specified via keyword args
            are locked.

            Any settings locked here, or further within the context block, are
            unlocked on exit from the block.

            Default: False

        kwargs : Keyword Arguments
            The names and values of the settings to set.
        """
        if not self.__has_interface and kwargs and self.__tmp_cfg_path is not None:
            logger.debug(
                "The task '%s' has no specific settings interface in the underlying ZOS-API, so "
                "a copy of the temporary CFG file '%s' is being created to reload initial settings.",
                self.owner.name,
                self.__tmp_cfg_path,
            )

            tcp = self.__tmp_cfg_path
            shutil.copy(tcp, tcp.with_name(f"{tcp.name}_backup"))

        prev_values = self.asdict()
        prev_locked = self.locked
        try:
            self.update(lock=lock, **kwargs)

            yield
        finally:
            if lock:
                if lock_diff := self.locked - prev_locked:
                    self.unlock(*lock_diff)

            if not self.__has_interface and kwargs and self.__tmp_cfg_path is not None:
                tcp = self.__tmp_cfg_path
                shutil.move(tcp.with_name(f"{tcp.name}_backup"), tcp)
                self.__reload_tmp_cfg()

            try:
                self.__in_tmp_reset_stage = True
                for name, value in prev_values.items():
                    if name not in prev_locked:
                        setattr(self, name, value)
            finally:
                self.__in_tmp_reset_stage = False

    def unlock(self, *args):
        """Unlock the specified settings.

        Parameters
        ----------
        args : tuple[str]
            The names of the settings to unlock. If not given then all of the settings are unlocked.
        """
        if not args:
            self.__locked.clear()
        else:
            for name in args:
                try:
                    self.__locked.remove(name)
                except KeyError:
                    warnings.warn(f"Setting '{name}' is invalid, or is already unlocked.")
        logtrace(logger, "Currently locked settings: %s", self.__locked)

    def update(self, lock: bool | str | Iterable[str] = False, **kwargs):
        """Update the settings values as specified via keyword arguments.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If this
            is set to True, then all the settings specified via keyword args
            are locked.

            Default: False

        kwargs : Keyword Arguments
            The names and values of the settings to set.
        """
        self.__delay_cfg_reload = True
        for name, value in kwargs.items():
            if name == "_cfg_file":
                if load_func := getattr(self, "load", None):
                    if callable(load_func):
                        load_func(value)

                continue

            try:
                setattr(self, name, value)
            except UnsupportedAttributeError as ex:
                logger.error(
                    "Ignoring arg '%s', in %s, because: %s",
                    name,
                    self.owner.name,
                    ex,
                )
            except AttributeError:
                logger.error(
                    "Ignoring arg '%s', in %s, as this does not correspond to any setting.",
                    name,
                    self.owner.name,
                )

        if not self.__has_interface and self.__delay_cfg_reload:
            self.__reload_tmp_cfg()

        if lock:
            to_lock = _get_lock_names(lock, kwargs.keys())
            if to_lock:
                self.lock(*to_lock)


class ConfigSettingsView(SettingsView):
    """View of the settings of a task, with additional handling for loading `.cfg` files."""

    def load(self, cfg_file: str | Path):
        """Load settings from the specified `.cfg` file.

        Parameters
        ----------
        cfg_file : str | pathlib.Path
            A settings config file to load settings from.
        """
        cfg_file = Path(cfg_file).with_suffix(".cfg").resolve()
        if not cfg_file.is_file():
            raise FileNotFoundError(f"The file '{cfg_file}' could not be found.")

        if not self.owner._TheSettingsInterface.LoadFrom(str(cfg_file)):
            raise RuntimeError(f"The file '{cfg_file}' could not be loaded.")

    def save(self, cfg_file: str | Path):
        """Save settings to the specified `.cfg` file.

        Parameters
        ----------
        cfg_file : str | pathlib.Path
            A settings config file to save the settings to.
        """
        cfg_file = Path(cfg_file).with_suffix(".cfg").resolve()
        if not self.owner._TheSettingsInterface.SaveTo(str(cfg_file)):
            raise RuntimeError(f"The settings could not be saved to the file: '{cfg_file}'")

    @contextmanager
    def temp(
        self,
        lock: bool | str | Iterable[str] = False,
        cfg_file: str | Path | None = None,
        **kwargs,
    ):
        """Use temporary settings in a context managed scope.

        This sets values for the specified settings, and then resets all
        settings to their previous values on exit from a context managed block.

        If ``cfg_file`` is given, then the settings are loaded from this file first. Then
        any settings specified via keyword arguments are used. Note that any settings in
        ``kwargs`` override the corresponding settings in ``cfg_file``.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If this
            is set to True, then all the settings specified via keyword args
            are locked.

            Any settings locked here, or further within the context block, are
            unlocked on exit from the block.

            Default: False

        cfg_file : str | pathlib.Path
            A settings config file to load settings from.

            Default: None

        kwargs : Keyword Arguments
            The names and values of the settings to set.
        """
        if cfg_file:
            kwargs["_cfg_file"] = cfg_file
        with super().temp(lock=lock, **kwargs):
            yield

    def update(
        self,
        lock: bool | str | Iterable[str] = False,
        cfg_file: str | Path | None = None,
        **kwargs,
    ):
        """Update the settings values as specified via keyword arguments.

        If ``cfg_file`` is given, then the settings are loaded from this file first. Then
        any settings specified via keyword arguments are used. Note that any settings in
        ``kwargs`` override the corresponding settings in ``cfg_file``.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If this
            is set to True, then all the settings specified via keyword args
            are locked.

            Default: False

        cfg_file : str | pathlib.Path
            A settings config file to load settings from.

            Default: None

        kwargs : Keyword Arguments
            The names and values of the settings to set.
        """
        if cfg_file:
            kwargs["_cfg_file"] = cfg_file
        return super().update(lock, **kwargs)


class Task(abc.ABC):
    """Base logic for :class:`.Analysis` and :class:`.Tool`."""

    _setting_metadata: ClassVar[dict[str, _SettingInfo]] = {}
    _unreadable_settings: ClassVar[tuple[str, ...]] = ()

    _only_enabled_for: ClassVar[str | None] = None
    _settings_view_cls: ClassVar[type[SettingsView] | None] = None

    def __init__(self, opsys: SeqSystem | NscSystem | str | None = None) -> None:
        """Initialize the task."""
        from .launcher import get_zos

        opsys = resolve_opsys(opsys)

        if self._only_enabled_for == "seq" and not opsys.is_seq:
            raise TypeError("opsys argument must be of type SeqSystem for this task")
        if self._only_enabled_for == "nsc" and not opsys.is_nsc:
            raise TypeError("opsys argument must be of type NscSystem for this task")
        self.__opsys = weakref.ref(opsys)

        self._TheSettingsInterface: Any = None
        self.__settings_view: SettingsView | ConfigSettingsView = None  # pyright: ignore[reportAttributeAccessIssue]
        self.__last_settings: dict[str, Any] | None = None
        self.__name: str | None = None

        self.__solution: OutputSolution | None = None

        self._is_open = False

        get_zos()._open_tasks[opsys.name].append(self)
        logtrace(logger, "Added task %s to zos._open_tasks['%s'] list.", repr(self), opsys.name)

    def _initialize(self, TheSettingsInterface, has_interface: bool, support_cfg_files=False):
        self._TheSettingsInterface = TheSettingsInterface
        view_cls = self._settings_view_cls or (ConfigSettingsView if support_cfg_files else SettingsView)
        self.__settings_view = view_cls(self, has_interface)
        self._is_open = True

    @net.suppress_remoting_exception
    def __del__(self):
        """Close the underlying analysis on deletion."""
        try:
            self.close()
        except:
            pass

    def __enter__(self) -> Self:
        """Context-manager entry point, returns this instance."""
        return self

    def __exit__(self, *exc):
        """Context-manager exit point, closes the analysis."""
        self.close()

    def __repr__(self):
        """Get the string representation of this task."""
        return f"<{self.__class__.__name__} object, of opsys='{self.opsys.name}', at {hex(id(self))}>"

    @property
    def is_open(self) -> bool:
        """Whether this task is currently open and usable."""
        return self._is_open

    @property
    @abc.abstractmethod
    def default_name(self) -> str:
        """Default, fallback name of the task."""
        pass

    @property
    def name(self) -> str:
        """Name of the task."""
        return self.__name or self.default_name

    @name.setter
    def name(self, value: str):
        if not isinstance(value, str):
            raise TypeError("Expected name to be a string.")
        self.__name = value

    @property
    @net.raise_if_owner_destroyed("system", "analysis or tool")
    def opsys(self) -> SeqSystem | NscSystem:
        """The :class:`.OpticalSystem` associated with this task."""
        return self.__opsys()  # pyright: ignore[reportReturnType]

    @property
    def settings_view(self) -> SettingsView | ConfigSettingsView:
        """A readable and writable view of the settings for this task."""
        return self.__settings_view

    @property
    def last_settings(self) -> dict[str, Any] | None:
        """The settings for the most recent execution (if any) of this task."""
        return self.__last_settings.copy() if self.__last_settings else None

    @property
    def solution(self) -> OutputSolution | None:
        """The :class:`.Solution` object associated with the task.

        If not ``None``, then any calls to :meth:`.Task.run` on this task
        result in the returned output being appended to the solution.
        """
        return self.__solution

    @staticmethod
    def _wraps_run(method):
        """Decorate Task.run method."""

        def wrapper(task: Task, *args, **kwargs):
            try:
                result = method(task, *args, **kwargs)
            except Exception as ex:
                logger.exception(str(ex))
                raise

            if task.solution:
                task.solution.append(result)

            if logger.isEnabledFor(_DETAIL_LOG_LEVEL):
                logdetail(logger, "Meta-data from %s execution:\n%s", task.name, indent(result))

            return result

        return wrapper

    def _cache_settings(self):
        """Cache the current settings of the task."""
        self.__last_settings = self.settings_view.asdict()

    def attach_solution(self, solution: OutputSolution | None = None, name: str | None = None) -> OutputSolution:
        """Tells the task to store any outputs in the specified :class:`.Solution` instance.

        If no object is specified then a new :class:`.Solution` instance is created.

        Parameters
        ----------
        solution : :class:`.OutputSolution` | None
            A solution object handle to use in this task. If not specified, a new
            solution instance is created and returned.

            Default: None

        name : str | None
            The name to assign to the solution object if a new one is created. If a solution object is
            passed, this argument is ignored.

            Default: None, such that the solution object is named after the task if a new one is created.

        Returns
        -------
        soln : :class:`.OutputSolution`
            The solution object to be used by this task.
        """
        if solution is None:
            solution = OutputSolution(name or self.name)
        else:
            if name is not None:
                warnings.warn(
                    "Ignoring 'name' arg passed to attach_solution as this is only used "
                    "if no 'solution' object is passed to this method."
                )

        if self.solution:
            logger.info(
                "Replacing the existing solution object '%s' kept by the analysis '%s'.",
                self.solution.name,
                self.name,
            )

        self.__solution = solution
        logger.debug("Associated solution '%s' with the analysis '%s'.", self.__solution.name, self.name)
        return self.__solution

    def close(self):
        """Close the underlying resource."""
        from .launcher import get_zos

        zos = get_zos()
        try:
            zos._open_tasks[self.opsys.name].remove(self)
            logtrace(logger, "Removed task %s from zos._open_tasks['%s'] list.", repr(self), self.opsys.name)
        except (ValueError, KeyError):
            pass

    def export_settings(self, json_file: str | Path):
        """Export the settings to a JSON file.

        Parameters
        ----------
        json_file : str | pathlib.Path
            The name (possibly including path) of the JSON file to write to.
        """
        self.settings_view.export_json(json_file)

    def detach_solution(self):
        """Disassociate the :attr:`.Task.solution` object from this task.

        .. hint::

            Use this if you want to continue using a specific task instance, but without
            automatically adding any outputs, to the previously attached solution, on run calls.
        """
        self.__solution = None

    def get_last_settings(self) -> dict[str, Any]:
        """Retrieve the settings for the most recent execution (if any) of this task.

        Returns
        -------
        settings : dict[str, Any]
            A dict mapping setting names to their values for the most recent execution.
        """
        if self.__last_settings is None:
            raise RuntimeError(f"The task '{self.name}' has not been executed yet.")

        return self.__last_settings.copy()

    def import_settings(self, json_file: str | Path):
        """Import settings from a JSON file.

        Parameters
        ----------
        json_file : str | pathlib.Path
            The name (possibly including path) of the JSON file to read and load settings from.
        """
        self.settings_view.import_json(json_file)

    def reset_settings(self):
        """Reset the settings back to their default values."""
        self.settings_view.reset()

    @abc.abstractmethod
    def run(self, name: str | None = None, *, show_progress: bool = False, **kwargs) -> Output:
        """Execute the task, using optional settings specified via keyword arguments.

        .. note::

            Any settings specified here are reset to their values prior to this method call
            on completion. To keep setting values, use the :meth:`.Task.settings` method, or
            set corresponding attributes of the :attr:`.Task.settings_view`.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the :class:`.Output` object returned by this method.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the task progress (if supported).

            Default: False

        kwargs : Keyword Arguments
            The names and values of the settings to temporarily set for the run.

        Returns
        -------
        out : :class:`.Output`
            A derivative of the base :class:`.Output` object, holding results data (if any).
        """
        pass

    def settings(self, lock: bool | str | Iterable[str] = False, **kwargs):
        """Specify / retrieve values for the settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If this
            is set to True, then all the settings specified via keyword args
            are locked.

            Default: False

        kwargs : Keyword Arguments
            The names and values of the settings to set.

        Returns
        -------
        settings : :class:`.SettingsView` | :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        self.__settings_view.update(lock, **kwargs)
        return self.settings_view

    @contextmanager
    def temp_settings(self, lock: bool | str | Iterable[str] = False, **kwargs):
        """Use temporary settings in a context managed scope.

        This sets values for the specified settings, and then resets all
        settings to their previous values on exit from a context managed block.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If this
            is set to True, then all the settings specified via keyword args
            are locked.

            Any settings locked here, or further within the context block, are
            unlocked on exit from the block.

            Default: False

        kwargs : Keyword Arguments
            The names and values of the settings to set.
        """
        with self.settings_view.temp(lock=lock, **kwargs):
            yield self.settings_view


def _get_lock_names(lock, named_settings: Iterable[str]) -> Iterable[str]:
    if type(lock) == bool:
        to_lock = named_settings
    elif isinstance(lock, str):
        to_lock = (lock,)
    else:
        to_lock = lock

    return to_lock
