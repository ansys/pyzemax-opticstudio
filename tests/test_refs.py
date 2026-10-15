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

"""Tests for ownership reference helpers."""

import pytest

from ansys.zemax.opticstudio.nsc_objects import NullObject
from ansys.zemax.opticstudio.surfaces import Standard
from ansys.zemax.opticstudio.utilities.refs import get_owning_opsys


class _RecursiveStringObject:
    def __str__(self):
        # Intentionally call get_owning_opsys again to emulate recursive formatting hazards.
        return str(get_owning_opsys(self))


def test_get_owning_opsys_error_message_avoids_recursive_stringification():
    obj = _RecursiveStringObject()

    with pytest.raises(AttributeError, match=r"Could not find an 'opsys' attribute on object of type"):
        get_owning_opsys(obj)


@pytest.fixture(params=[NullObject, Standard])
def removed_row(request):
    row = object.__new__(request.param)
    object.__setattr__(row, "_EditorRowBase__invalid", False)
    row._invalidate()
    return row


def test_removed_row_allows_gallery_type_checks(removed_row):
    from matplotlib.animation import Animation

    assert removed_row.__class__ is type(removed_row)
    assert not isinstance(removed_row, Animation)


@pytest.mark.parametrize("attr", ["name", "number", "TheRow", "owner", "getdata"])
def test_removed_row_access_raises_without_recursion(removed_row, attr):
    with pytest.raises(RuntimeError, match="has been removed.*unusable") as exc_info:
        getattr(removed_row, attr)

    assert type(exc_info.value) is RuntimeError
