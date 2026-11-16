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

"""Tests for recursive, ranked sample file lookup without an OpticStudio connection."""

from collections.abc import Iterator
from functools import partial
from pathlib import Path
from unittest.mock import Mock

import pytest

from ansys.zemax.opticstudio.zos import ZOS


@pytest.fixture
def sample_zos(tmp_path: Path) -> ZOS:
    zos = Mock(spec=ZOS, samples_dir=tmp_path)
    zos.find_samples = partial(ZOS.find_samples, zos)
    zos.find_sample = partial(ZOS.find_sample, zos)
    return zos


@pytest.mark.parametrize("pattern", ["*gauss*.zmx", "*gauss", "*gauss*"])
def test_find_samples_recursive_ranking(sample_zos: ZOS, tmp_path: Path, pattern: str):
    closest = tmp_path / "Sequential" / "Objectives" / "Gauss.zmx"
    middle = tmp_path / "Gauss 2.zmx"
    furthest = tmp_path / "Non-sequential" / "A much longer Gauss example.zmx"
    unrelated = tmp_path / "Cooke.zmx"
    wrong_extension = tmp_path / "Gauss.txt"
    for path in (furthest, middle, closest, unrelated, wrong_extension):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (tmp_path / "Gauss directory.zmx").mkdir()

    matches = sample_zos.find_samples(pattern)

    assert isinstance(matches, Iterator)
    assert list(matches) == [closest, middle, furthest]
    assert list(matches) == []
    assert sample_zos.find_sample(pattern) == closest


@pytest.mark.parametrize("pattern", ["Gauss", "Gauss*", "Gauss*.zmx", "Gauss*.ZMX", "*", "*.zmx", "*.ZMX"])
def test_find_samples_default_extension(sample_zos: ZOS, tmp_path: Path, pattern: str):
    matching = tmp_path / "Gauss.zmx"
    matching.touch()
    (tmp_path / "Gauss.txt").touch()
    (tmp_path / "Gauss.zmx.bak").touch()
    (tmp_path / "Gauss directory.zmx").mkdir()

    assert list(sample_zos.find_samples(pattern)) == [matching]
    assert sample_zos.find_sample(pattern) == matching


@pytest.mark.parametrize(
    "pattern",
    ["GAUSS?.ZMX", "gauss[12].zmx", r"sequential\gauss?.zmx", r"**\Gauss?.zmx"],
)
def test_find_samples_glob_patterns(sample_zos: ZOS, tmp_path: Path, pattern: str):
    matching = tmp_path / "Sequential" / "Gauss1.zMx"
    matching.parent.mkdir()
    matching.touch()
    (matching.parent / "Gauss12.zmx").touch()
    (matching.parent / "Cooke1.zmx").touch()

    assert list(sample_zos.find_samples(pattern)) == [matching]


def test_find_samples_ties_are_sorted_by_path(sample_zos: ZOS, tmp_path: Path):
    last = tmp_path / "Z" / "Gauss.zmx"
    first = tmp_path / "a" / "Gauss.zmx"
    for path in (last, first):
        path.parent.mkdir()
        path.touch()

    assert list(sample_zos.find_samples("Gauss.zmx")) == [first, last]
    assert sample_zos.find_sample("Gauss.zmx") == first


@pytest.mark.parametrize("with_files", [False, True])
def test_find_samples_no_matches(sample_zos: ZOS, tmp_path: Path, with_files: bool):
    if with_files:
        (tmp_path / "Cooke.zmx").touch()

    assert list(sample_zos.find_samples("*gauss*.zmx")) == []
    with pytest.raises(FileNotFoundError, match=r"\*gauss\*\.zmx") as exc:
        sample_zos.find_sample("*gauss*.zmx")
    assert str(tmp_path) in str(exc.value)


def test_find_sample_uses_find_samples(sample_zos: ZOS, tmp_path: Path):
    first = tmp_path / "First.zmx"
    second = tmp_path / "Second.zmx"
    matches = iter([first, second])
    find_samples = Mock(return_value=matches)
    sample_zos.find_samples = find_samples

    assert sample_zos.find_sample("*.zmx") == first
    find_samples.assert_called_once_with("*.zmx")
    assert next(matches) == second
