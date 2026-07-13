# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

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
