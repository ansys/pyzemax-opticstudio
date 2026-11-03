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

"""Tests for OpticStudio version comparisons."""

import operator

import pytest

from ansys.zemax.opticstudio.versioning import AZOSVersion


@pytest.fixture(params=[AZOSVersion, lambda version: AZOSVersion(version).info], ids=["AZOSVersion", "VersionInfo"])
def version_factory(request):
    return request.param


@pytest.mark.parametrize(
    ("earlier", "later"),
    [
        ("27R1.00 ALPHA 2026-10-26", "27R1.00"),
        ("27R1.00 BETA 2026-10-26", "27R1.00"),
        ("27R1.00 ALPHA 2026-10-27", "27R1.00 BETA 2026-10-26"),
        ("27R1.00 ALPHA 2026-10-26", "27R1.00 ALPHA 2026-10-27"),
        ("27R1.00 BETA 2026-10-26", "27R1.00 BETA 2026-10-27"),
        ("26R2.00", "27R1.00 ALPHA 2026-10-26"),
        ("27R1.00", "27R2.00 ALPHA 2026-10-26"),
        ("27R1.00", "27R1.01 ALPHA 2026-10-26"),
        ("27R1.00", "27R1.01"),
    ],
)
def test_version_ordering(earlier, later, version_factory):
    first = version_factory(earlier)
    second = version_factory(later)

    assert first < second
    assert first <= second
    assert second > first
    assert second >= first
    assert not first > second
    assert not first >= second
    assert not second < first
    assert not second <= first
    assert first != second
    assert sorted([second, first]) == [first, second]


@pytest.mark.parametrize("suffix", ["", " ALPHA 2026-10-26", " BETA 2026-10-26"])
def test_version_equality(suffix, version_factory):
    first = version_factory("27R1" + suffix)
    second = version_factory("2027R1.00" + suffix)

    assert first == second
    assert hash(first) == hash(second)
    assert first <= second
    assert first >= second
    assert not first < second
    assert not first > second


def test_version_unrelated_type(version_factory):
    version = version_factory("27R1")

    assert version != "27R1"
    for compare in (operator.lt, operator.le, operator.gt, operator.ge):
        with pytest.raises(TypeError):
            compare(version, "27R1")
