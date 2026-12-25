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

"""
.. _ref_translated_26_modify_preferences:

Modify OpticStudio preferences
==============================

This example demonstrates how to read, reset and change the General OpticStudio preferences.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

from pathlib import Path

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio._backend import PythonNetBackend

zmx.auto_configure()

DATE_TIME_NONE = "Preferences.DateTimeType.None"
ENCODING_ANSI = "Preferences.EncodingType.ANSI"
PREFERENCES_FILE_NAME = "26_preferences.CFG"

###############################################################################
# Define a helper function
# ------------------------
#
# Print the General page of the preferences. The ``.NET`` enum values print their own member name.


def print_general_preferences(prefs_general, header: str):
    """Print the General page of the OpticStudio preferences."""
    print(f"\n==={header}===")
    print(f"DateTimeFormat: {prefs_general.DateTimeFormat}")
    print(f"Language: {prefs_general.Language}")
    print(f"ZMXFileEncoding: {prefs_general.ZMXFileEncoding}")
    print(f"TXTFileEncoding: {prefs_general.TXTFileEncoding}")
    print(f"UseSessionFiles: {prefs_general.UseSessionFiles}")
    print(f"IncludeCalculatedDataInSession: {prefs_general.IncludeCalculatedDataInSession}")
    print(f"UpdateMostRecentlyUsedList: {prefs_general.UpdateMostRecentlyUsedList}")
    print(f"UserPreferences: {prefs_general.UserPreferences}")


###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and print the initial General preferences. PyZemax does not wrap the
# application preferences, so they are accessed through the raw ZOS-API
# ``zos.TheApplication.Preferences``.
#
# Preference changes are only applied and saved if ``PreferencesFile`` is set on the ZOS-API
# connection before the application is created. :func:`.launch_zos` has no option for this, so the
# backend method that creates the application is wrapped to set it first. A separate preferences file
# is used so the default OpticStudio preferences are not modified.
#
# The file is placed in the ``Configs`` folder of the OpticStudio data directory
# (``zos.metadata.data_dir``). That directory is only known once OpticStudio runs, so OpticStudio is
# launched briefly to look it up, then launched again with the preferences file.

zos = zmx.launch_zos()
preferences_file = Path(zos.metadata.data_dir) / "Configs" / PREFERENCES_FILE_NAME
zos.close()

_create_standalone_application = PythonNetBackend.create_standalone_application


def _create_with_preferences_file(self, *args, **kwargs):
    self.connection.PreferencesFile = str(preferences_file)
    return _create_standalone_application(self, *args, **kwargs)


PythonNetBackend.create_standalone_application = _create_with_preferences_file

zos = zmx.launch_zos()
print(f"Preferences file: {preferences_file}")

preferences = zos.TheApplication.Preferences
prefs_general = preferences.General

print_general_preferences(prefs_general, "Check Settings")

###############################################################################
# Reset and change preferences
# ----------------------------
#
# Reset all preferences to their defaults, then change the date/time format, the file encodings, the
# session file options, the most-recently-used list option and the user preferences string. The enum
# values are resolved with :func:`.get_zosapi_symbol`, which also reaches the ``None`` member whose
# name collides with the Python keyword.

preferences.ResetToDefaults()
prefs_general = preferences.General

prefs_general.DateTimeFormat = zmx.get_zosapi_symbol(DATE_TIME_NONE)
prefs_general.ZMXFileEncoding = zmx.get_zosapi_symbol(ENCODING_ANSI)
prefs_general.TXTFileEncoding = zmx.get_zosapi_symbol(ENCODING_ANSI)
prefs_general.UseSessionFiles = False
prefs_general.IncludeCalculatedDataInSession = False
prefs_general.UpdateMostRecentlyUsedList = False
prefs_general.UserPreferences = "Never gonna tell a lie and hurt you"

print_general_preferences(prefs_general, "Final Settings")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
