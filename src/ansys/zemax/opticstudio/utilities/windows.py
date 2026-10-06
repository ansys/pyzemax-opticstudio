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

"""Utilities for interacting with Windows PE version resources."""

import ctypes
from ctypes import wintypes
from pathlib import Path


class _Translation(ctypes.Structure):
    _fields_ = [
        ("language", wintypes.WORD),
        ("code_page", wintypes.WORD),
    ]


def get_windows_file_property(path: str | Path, name: str) -> str | None:
    """Read a string property from a Windows PE version resource.

    Common names include:
    FileDescription, FileVersion, ProductVersion, ProductName,
    CompanyName, LegalCopyright, OriginalFilename.

    Parameters
    ----------
    path : str | pathlib.Path
        Path to the Windows PE file.

    name : str
        Name of the property to read.

    Returns
    -------
    text : str | None
        The value of the property, or None if it does not exist.
    """
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"No such file: '{path}'")
    path = str(path)

    version_dll = ctypes.WinDLL("version", use_last_error=True)

    version_dll.GetFileVersionInfoSizeW.argtypes = [
        wintypes.LPCWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    version_dll.GetFileVersionInfoSizeW.restype = wintypes.DWORD

    version_dll.GetFileVersionInfoW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
    ]
    version_dll.GetFileVersionInfoW.restype = wintypes.BOOL

    version_dll.VerQueryValueW.argtypes = [
        wintypes.LPCVOID,
        wintypes.LPCWSTR,
        ctypes.POINTER(wintypes.LPVOID),
        ctypes.POINTER(wintypes.UINT),
    ]
    version_dll.VerQueryValueW.restype = wintypes.BOOL

    unused_handle = wintypes.DWORD()
    size = version_dll.GetFileVersionInfoSizeW(path, ctypes.byref(unused_handle))
    if size == 0:
        raise ctypes.WinError(ctypes.get_last_error())

    buffer = ctypes.create_string_buffer(size)
    if not version_dll.GetFileVersionInfoW(path, 0, size, buffer):
        raise ctypes.WinError(ctypes.get_last_error())

    pointer = wintypes.LPVOID()
    length = wintypes.UINT()

    if not version_dll.VerQueryValueW(
        buffer,
        r"\VarFileInfo\Translation",
        ctypes.byref(pointer),
        ctypes.byref(length),
    ):
        return None

    translation = ctypes.cast(pointer, ctypes.POINTER(_Translation)).contents
    block = f"{translation.language:04x}{translation.code_page:04x}"

    query = rf"\StringFileInfo\{block}\{name}"

    if not version_dll.VerQueryValueW(
        buffer,
        query,
        ctypes.byref(pointer),
        ctypes.byref(length),
    ):
        return None

    return ctypes.wstring_at(pointer, length.value).rstrip("\x00")
