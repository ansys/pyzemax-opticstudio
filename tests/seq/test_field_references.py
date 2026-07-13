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

"""Test references to fields, in particular when inserting / removing."""

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    zos_conn.reset_system(mode="seq")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_seq_sys):
    yield default_seq_sys
    zos_conn.reset_system(default_seq_sys, mode="seq")


def test_basic_field_access(default_seq_sys):
    opsys = default_seq_sys

    fields = opsys.system_data.fields
    assert len(fields) == opsys.TheSystem.SystemData.Fields.NumberOfFields

    for i in range(len(fields)):
        assert fields[i + 1] is opsys.get_field(i + 1)

    for field in fields:
        assert fields[field.name] is field


def test_access_appended_field(default_seq_sys):
    opsys = default_seq_sys

    fields = opsys.system_data.fields

    orig_field = fields[1]

    new_field = fields.append(x=0, y=10)
    assert len(fields) == opsys.TheSystem.SystemData.Fields.NumberOfFields

    assert fields[len(fields)] is new_field
    assert fields[new_field.number] is new_field
    assert new_field is not orig_field
    assert new_field.number == orig_field.number + 1


def test_insert_field_check_references(default_seq_sys):
    opsys = default_seq_sys

    fields = opsys.system_data.fields

    orig_field = fields[1]
    orig_field.y = 2
    orig_field_y = orig_field.y

    new_field = fields.insert(1, x=0, y=10)
    assert len(fields) == opsys.TheSystem.SystemData.Fields.NumberOfFields

    assert fields[1] is new_field
    assert new_field.y != orig_field.y

    assert fields[2] is orig_field
    assert fields[2].TheRow is orig_field.TheRow
    assert fields[2].y == orig_field_y


def test_remove_field_check_references(default_seq_sys):
    opsys = default_seq_sys
    y_v = "30 deg"

    fields = opsys.system_data.fields

    orig_field = fields[1]
    orig_field.y = y_v

    new_field = fields.append(x=0, y="55 deg")
    new_y = new_field.y
    assert len(fields) == opsys.TheSystem.SystemData.Fields.NumberOfFields

    data = fields.remove(orig_field)
    assert len(fields) == opsys.TheSystem.SystemData.Fields.NumberOfFields
    assert abs(data.y.to_base_units().m - zmx.Quantity(y_v).to_base_units().m) < 1e-10

    assert fields[1] is new_field
    assert fields[1].TheRow is new_field.TheRow
    assert fields[1].y == new_y
