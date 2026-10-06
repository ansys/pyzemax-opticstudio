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

"""Face wrappers for non-sequential objects."""

from collections.abc import Iterator
import logging
import numbers
import re
from typing import TYPE_CHECKING, Any, Literal
import weakref

from ..enums import FaceIsType, ObjectScatteringTypes
from ..env import logdetail
from ..utilities.misc import PrintableBase
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import indent, quoted, suggest_matches

if TYPE_CHECKING:
    from .nscobj import NscObject

logger = logging.getLogger(__name__)


class NscObjectFace(PrintableBase):
    """A wrapper around coat/scatter settings for one non-sequential object face."""

    def __init__(self, owner: "NscObject", face_number: int):
        """Initialize a face wrapper.

        Parameters
        ----------
        owner : :class:`.NscObject`
            The NSC object that owns this face.

        face_number : int
            The 0-based index of the face within the owning object.
        """
        self.__owner = weakref.ref(owner)
        self.__face_number = int(face_number)

    def __eq__(self, other) -> bool:
        """Compare faces by owner and number, or by face name for string compatibility."""
        if isinstance(other, NscObjectFace):
            return self.owner is other.owner and self.face_number == other.face_number
        if isinstance(other, str):
            return self.name == other
        return False

    def __hash__(self) -> int:
        """Hash the face by its owning object identity and face number."""
        return hash((id(self.owner), self.face_number))

    def __str__(self) -> str:
        """Make a string representation of the face."""
        return self.name

    @property
    def description(self) -> str:
        """A brief description of the face."""
        return f"{self.owner.name} Face: {self.name}"

    @property
    def element_str(self) -> str:
        """A compact string representation of the face's owning object and face number."""
        return f"{self.owner.number}.{self.face_number}"

    @property
    def face_number(self) -> int:
        """The 0-based face number."""
        return self.__face_number

    @property
    def number(self) -> int:
        """The 0-based face number."""
        return self.face_number

    @property
    def name(self) -> str:
        """The face name."""
        return str(self.TheFaceData.FaceName)

    @property
    @raise_if_owner_destroyed("NSC object", "face")
    def owner(self) -> "NscObject":
        """The :class:`.NscObject` which owns this face."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheFaceData(self):
        """The underlying face coat/scatter data object.

        Type: ``ZOSAPI.Editors.NCE.INCECoatScatterFaceData``
        """
        return self.owner.faces.TheCoatScatterData.GetFaceData(self.face_number)

    @property
    def is_valid(self) -> bool:
        """Whether the underlying face data is valid."""
        return bool(self.TheFaceData.IsValid)

    @property
    def is_read_only(self) -> bool:
        """Whether the face settings are read-only."""
        return bool(self.TheFaceData.IsReadOnly)

    @property
    def is_custom(self) -> bool:
        """Whether this face uses custom coat/scatter settings."""
        return bool(self.TheFaceData.IsCustom)

    @property
    def is_profile(self) -> bool:
        """Whether this face uses a saved profile."""
        return bool(self.TheFaceData.IsProfile)

    @property
    def profile_name(self) -> str:
        """The active coat/scatter profile name."""
        return str(self.TheFaceData.ProfileName)

    @property
    def face_is(self) -> FaceIsType:
        """The behavior of this face.

        This can be set to any of: "ObjectDefault", "Reflective", "Absorbing".
        """
        return FaceIsType(int(self.TheFaceData.FaceIs))

    @face_is.setter
    def face_is(self, value: FaceIsType | Literal["ObjectDefault", "Reflective", "Absorbing"]):
        self._raise_if_read_only()
        value = self._coerce_face_is(value)
        self.TheFaceData.FaceIs = get_zosapi_symbol(f"Editors.NCE.FaceIsType.{value.name}")
        logdetail(logger, "Set face behavior for %s to: %s", self.description, value.name)
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    def coating(self) -> str:
        """The coating applied to this face."""
        return str(self.TheFaceData.Coating)

    @coating.setter
    def coating(self, value: str):
        self._raise_if_read_only()
        value = str(value)
        available = self.available_coatings
        if value and value not in available:
            msg = f"'{value}' is not an available coating for {self.description}."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable coatings are: " + ", ".join(available)
            raise ValueError(msg)

        self.TheFaceData.Coating = value
        logdetail(logger, "Set coating for %s to: %s", self.description, quoted(value))
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    def current_scatter_model(self) -> ObjectScatteringTypes | None:
        """The current scatter model for this face."""
        csm = int(self.TheFaceData.CurrentScatterModel)
        if csm == 0:
            return None
        return ObjectScatteringTypes(csm)

    @property
    def TheScatterModelSettings(self):
        """The current underlying scatter model settings object for this face.

        Type: ``ZOSAPI.Editors.NCE.IObjectScatteringSettings``
        """
        return self.TheFaceData.CurrentScatterModelSettings

    @property
    def thin_window_scattering(self) -> bool:
        """Whether thin-window scattering is enabled for this face."""
        return bool(self.TheFaceData.ThinWindowScattering)

    @thin_window_scattering.setter
    def thin_window_scattering(self, value: bool):
        self._raise_if_read_only()
        self.TheFaceData.ThinWindowScattering = bool(value)
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    def number_of_rays(self) -> int:
        """The number of rays generated when scattering at this face."""
        return int(self.TheFaceData.NumberOfRays)

    @number_of_rays.setter
    def number_of_rays(self, value: int):
        self._raise_if_read_only()
        self.TheFaceData.NumberOfRays = int(value)
        logdetail(logger, "Set number of scatter rays for %s to: %d", self.description, value)
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    def available_coatings(self) -> tuple[str, ...]:
        """The coatings available for this face."""
        return tuple(str(c) for c in self.TheFaceData.GetAvailableCoatings())

    @property
    def available_profiles(self) -> tuple[str, ...]:
        """The saved coat/scatter profiles available for this face."""
        return tuple(str(p) for p in self.TheFaceData.GetAvailableProfiles())

    def use_custom_settings(self):
        """Use custom coat/scatter settings for this face."""
        self._raise_if_read_only()
        was_set = bool(self.TheFaceData.UseCustomSettings())
        if not was_set:
            raise RuntimeError(f"Failed to set custom coat/scatter settings for {self.description}.")

        logdetail(logger, "Set custom coat/scatter settings for %s", self.description)
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    def use_profile(self, profile: str):
        """Use a saved coat/scatter profile for this face.

        Parameters
        ----------
        profile : str
            The name of the saved coat/scatter profile to use.
        """
        self._raise_if_read_only()

        opsys = get_owning_opsys(self)
        scatter_file = opsys.system_data.files.scatter_profile_file

        profile = str(profile)
        if profile not in self.available_profiles:
            msg = f"'{profile}' is not an available profile for {self.description}."
            if close_matches := suggest_matches(profile, self.available_profiles):
                msg += " " + close_matches
            msg += "\n\nAvailable profiles are: " + ", ".join(self.available_profiles)
            raise ValueError(msg)
        was_set = bool(self.TheFaceData.UseProfile(profile))
        if not was_set:
            msg = f"Failed to set profile '{profile}' for {self.description}."
            if scatter_file:
                msg += f" Profile file: {scatter_file}"
            raise RuntimeError(msg)

        logdetail(
            logger,
            "Set coat/scatter profile for %s to %s from file: %s",
            self.description,
            quoted(profile),
            scatter_file,
        )
        opsys._auto_check_status("MajorValueChanges")

    def save_profile(self, profile_name: str):
        """Save this face's coat/scatter settings as a profile.

        Parameters
        ----------
        profile_name : str
            The name to save the coat/scatter profile as.
        """
        was_saved = bool(self.TheFaceData.SaveProfile(str(profile_name)))
        if not was_saved:
            raise RuntimeError(f"Failed to save profile '{profile_name}' for {self.description}.")

        opsys = get_owning_opsys(self)
        if scatter_file := opsys.system_data.files.scatter_profile_file:
            logdetail(logger, "Saved profile '%s' for %s to file: %s", profile_name, self.description, scatter_file)
        opsys._auto_check_status("StructuralChanges")

    def delete_profile(self):
        """Delete the active coat/scatter profile."""
        self._raise_if_read_only()

        opsys = get_owning_opsys(self)
        scatter_file = opsys.system_data.files.scatter_profile_file
        was_deleted = bool(self.TheFaceData.DeleteProfile())
        if not was_deleted:
            msg = f"Failed to delete profile '{self.profile_name}' for {self.description}"
            if scatter_file:
                msg += f" from file: {scatter_file}"
            raise RuntimeError(msg)

        if scatter_file:
            logdetail(
                logger,
                "Deleted profile '%s' for %s from file: %s",
                self.profile_name,
                self.description,
                scatter_file,
            )
        opsys._auto_check_status("StructuralChanges")

    def create_scatter_model_settings(self, scatter_type: ObjectScatteringTypes | str | None):
        """Create settings for a scatter model.

        Returns the raw ``ZOSAPI.Editors.NCE.IObjectScatteringSettings`` object.
        """
        if scatter_type is None:
            zosapi_type = get_zosapi_symbol("Editors.NCE.ObjectScatteringTypes.None")
        else:
            scatter_type = self._coerce_scatter_type(scatter_type)
            zosapi_type = get_zosapi_symbol(f"Editors.NCE.ObjectScatteringTypes.{scatter_type.name}")
        return self.TheFaceData.CreateScatterModelSettings(zosapi_type)

    def change_scatter_model_settings(self, new_settings) -> bool:
        """Apply scatter model settings to this face."""
        self._raise_if_read_only()
        was_changed = bool(self.TheFaceData.ChangeScatterModelSettings(new_settings))
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")
        return was_changed

    def copy_settings_from(self, from_face: "NscObjectFace"):
        """Copy coat/scatter settings from another face to this face.

        Parameters
        ----------
        from_face : :class:`.NscObjectFace`
            The face from which to copy the coat/scatter settings.
        """
        self._raise_if_read_only()
        self.TheFaceData.CopySettingsFrom(from_face.TheFaceData)
        logdetail(logger, "Copied coat/scatter settings from %s to %s", from_face.description, self.description)
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    def copy_settings_to_all(self):
        """Copy this face's coat/scatter settings to all faces on the owning object."""
        self.owner.faces.copy_settings_to_all(self)

    def _raise_if_read_only(self):
        if self.is_read_only:
            raise RuntimeError(f"Cannot modify read-only coat/scatter data for {self.description}.")

    @staticmethod
    def _coerce_face_is(value: FaceIsType | str) -> FaceIsType:
        if isinstance(value, FaceIsType):
            return value
        return FaceIsType[str(value)]

    @staticmethod
    def _coerce_scatter_type(value: ObjectScatteringTypes | str) -> ObjectScatteringTypes:
        if isinstance(value, ObjectScatteringTypes):
            return value
        return ObjectScatteringTypes[str(value)]


class NscObjectFaces(PrintableBase):
    """A container for the faces of a non-sequential object."""

    def __init__(self, owner: "NscObject"):
        """Initialize the face container.

        Parameters
        ----------
        owner : :class:`.NscObject`
            The non-sequential object that owns this face container.
        """
        self.__owner = weakref.ref(owner)
        self._faces: list[NscObjectFace] = []
        self.refresh()

    def __bool__(self) -> bool:
        """Whether this container has any faces."""
        return bool(self._faces)

    def __contains__(self, item: object) -> bool:
        """Check whether a face or face name exists in this container."""
        try:
            self.index(item)  # pyright: ignore[reportArgumentType]
        except (KeyError, TypeError, ValueError):
            return False
        return True

    def __getitem__(self, key: str | int) -> NscObjectFace:
        """Access a face by 0-based number or face name."""
        return self._faces[self.index(key)]

    def __iter__(self) -> Iterator[NscObjectFace]:
        """Get an iterator over the faces."""
        return iter(self._faces)

    def __len__(self) -> int:
        """Get the number of faces."""
        return len(self._faces)

    def __reversed__(self) -> Iterator[NscObjectFace]:
        """Get a reverse iterator over the faces."""
        return reversed(self._faces)

    def __str__(self) -> str:
        """Make a string representation of all face data."""
        return f"NSC object faces, {len(self)} faces\n\n" + "\n\n".join(indent(f.description) for f in self)

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.names

    @property
    @raise_if_owner_destroyed("NSC object", "faces container")
    def owner(self) -> "NscObject":
        """The :class:`.NscObject` which owns these faces."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheCoatScatterData(self):
        """The underlying object coat/scatter data object.

        Type: ``ZOSAPI.Editors.NCE.INCECoatScatterData``
        """
        return self.owner.TheRow.CoatScatterData

    @property
    def is_available(self) -> bool:
        """Whether coat/scatter face data are available for the owning object."""
        csdata = self.TheCoatScatterData
        return bool(csdata and csdata.IsCoatScatterAvailable)

    @property
    def names(self) -> tuple[str, ...]:
        """The face names."""
        return tuple(face.name for face in self)

    def get(self, key: str | int | NscObjectFace, default: Any = None) -> NscObjectFace | Any:
        """Get a face by key, returning a default if not found.

        Parameters
        ----------
        key : str | int | :class:`.NscObjectFace`
            The key identifying the face.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.

        default : Any
            The value to return if the face is not found.

            Default: ``None``

        Returns
        -------
        face : :class:`.NscObjectFace` | Any
            The resolved face if found, otherwise the default value.
        """
        try:
            return self[key] if not isinstance(key, NscObjectFace) else self[key.face_number]
        except (KeyError, TypeError, ValueError):
            return default

    def index(self, key: str | int | NscObjectFace) -> int:
        """Resolve a face key to a 0-based face number.

        Parameters
        ----------
        key : str | int | :class:`.NscObjectFace`
            The key identifying the face.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.

        Returns
        -------
        index : int
            The 0-based face number corresponding to the given key.
        """
        if isinstance(key, NscObjectFace):
            if key.owner is not self.owner:
                raise ValueError(f"Face {key.description} belongs to a different NSC object.")
            return key.face_number

        if isinstance(key, str):
            return self._index_by_name(key)

        if isinstance(key, numbers.Integral):
            key = int(key)
            if 0 <= key < len(self):
                return key
            raise ValueError(f"Face index {key} is out of range ([0, {len(self) - 1}]) for {self.owner.description}.")

        raise TypeError(f"Expected key to be of type str | int | NscObjectFace, but got: {type(key)}")

    def refresh(self):
        """Refresh the internal face wrapper list from ZOS-API."""
        self._faces.clear()

        csdata = self.TheCoatScatterData
        if not csdata or not csdata.IsCoatScatterAvailable:
            return

        for face_number in range(int(csdata.NumberOfFaces)):
            self._faces.append(NscObjectFace(self.owner, face_number))

    def copy_settings_to_all(self, from_face: str | int | NscObjectFace):
        """Copy one face's coat/scatter settings to all faces on the owning object.

        Parameters
        ----------
        from_face : str | int | :class:`.NscObjectFace`
            The key identifying the face.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys[5].faces[1]``)
                - a string representing the face name (for example, "1, Front Face")
                - an integer face number (0-based indexing)

            .. hint::

                When a string is given, the face will be looked-up on the object using a regular expression search
                with caseless matching - for example, if the object has a face named "1, Front Face" then
                `face="front"` will match this face.
        """
        face = self[from_face] if not isinstance(from_face, NscObjectFace) else from_face
        self.TheCoatScatterData.CopySettingsToAllFaces(face.TheFaceData)
        logdetail(
            logger,
            "Copied coat/scatter settings from %s to all faces on %s",
            face.description,
            self.owner.description,
        )
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    def _index_by_name(self, name: str) -> int:
        exact_matches = [face.face_number for face in self if face.name.casefold() == name.casefold()]
        if len(exact_matches) == 1:
            return exact_matches[0]
        if len(exact_matches) > 1:
            raise ValueError(f"Face name '{name}' is ambiguous for {self.owner.description}.")

        partial_matches = [face.face_number for face in self if re.search(re.escape(name), face.name, re.IGNORECASE)]
        if len(partial_matches) == 1:
            return partial_matches[0]
        if len(partial_matches) > 1:
            matched_names = "; ".join(self[face_number].name for face_number in partial_matches)
            raise ValueError(f"Face name '{name}' is ambiguous for {self.owner.description}: {matched_names}")

        msg = f"Face '{name}' not found for NSC object {self.owner.description}."
        if close_matches := suggest_matches(name, self.names):
            msg += " " + close_matches
        msg += "\n\nAvailable faces are: " + "; ".join(self.names)
        raise KeyError(msg)
