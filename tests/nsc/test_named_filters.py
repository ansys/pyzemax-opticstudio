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

"""Test NSC Named Filters functionality."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def nsc_data_sys(zos_conn):
    zos_conn.load_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", no_analyses=True)
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


def test_default_named_filters_empty(nsc_data_sys):
    """Test that the loaded NSC system has no named filters by default."""
    opsys = nsc_data_sys
    named_filters = opsys.system_data.named_filters

    assert named_filters.num == 0
    assert len(named_filters) == 0
    assert list(named_filters.keys()) == []
    assert list(named_filters.values()) == []
    assert list(named_filters.items()) == []
    assert named_filters.text == ""
    assert str(named_filters) == "Named Filters: None"


def test_add_retrieve_delete_named_filters(nsc_data_sys):
    """Test adding, retrieving, and deleting named filters."""
    opsys = nsc_data_sys
    named_filters = opsys.system_data.named_filters

    # Add named filters
    named_filters["Filter1"] = "H5.1 & H6.0"
    named_filters["Filter2"] = "G4 | G5.2"

    assert named_filters.num == 2
    assert len(named_filters) == 2
    assert set(named_filters.keys()) == {"Filter1", "Filter2"}
    assert set(named_filters.values()) == {"H5.1&H6.0", "G4|G5.2"}
    assert dict(named_filters.items()) == {"Filter1": "H5.1&H6.0", "Filter2": "G4|G5.2"}
    assert named_filters.text == "Filter1;H5.1&H6.0\r\nFilter2;G4|G5.2\r\n"

    # Retrieve named filters
    assert named_filters["Filter1"] == "H5.1&H6.0"
    assert named_filters["Filter2"] == "G4|G5.2"
    assert named_filters.get("Filter1") == "H5.1&H6.0"
    assert named_filters.get("Filter3") is None

    # Check existence
    assert "Filter1" in named_filters
    assert "Filter2" in named_filters
    assert "Filter3" not in named_filters

    # Delete a named filter
    f1 = named_filters.pop("Filter1")
    assert f1 == "H5.1&H6.0"
    assert named_filters.num == 1
    assert len(named_filters) == 1
    assert "Filter1" not in named_filters
    assert named_filters.text == "Filter2;G4|G5.2\r\n"

    # Attempt to delete a non-existent filter should raise KeyError
    with pytest.raises(KeyError):
        del named_filters["Filter3"]

    named_filters.clear()
    assert named_filters.num == 0
    assert len(named_filters) == 0
    assert named_filters.text == ""
