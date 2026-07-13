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

"""Tests for Pythonic NSC sequence list wrappers."""

from dataclasses import FrozenInstanceError

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.opsys.nsc import NscSequence, NscSequenceElement, NscSequenceGroup


@pytest.fixture(scope="module")
def nsc_sys_with_sequences(zos_conn):
    zos_conn.load_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
    opsys: zmx.typing.NscSystem = zos_conn.primary_system

    try:
        opsys.tools.run_sequence_generator(
            mode="straight-through-paths",
            clear_existing=True,
            enable_auto_grouping=False,
            add_to_group=None,
        )
    except Exception as ex:
        pytest.skip(f"Sequence selector tool unavailable in this environment: {ex}")

    if len(opsys.sequences) == 0:
        pytest.skip("No sequences were generated in this sample system")

    yield opsys


def test_sequences_property_is_cached(nsc_sys_with_sequences):
    opsys = nsc_sys_with_sequences

    assert opsys.sequences is opsys.sequences


def test_sequence_list_container_protocols(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences

    assert len(seqs) > 0

    first = seqs[0]
    assert isinstance(first, NscSequence)
    assert first.index == 0

    by_name = seqs[first.name]
    assert isinstance(by_name, NscSequence)
    assert by_name.name == first.name

    sliced = seqs[:2]
    assert isinstance(sliced, list)
    assert all(isinstance(item, NscSequence) for item in sliced)


def test_sequence_elements_are_wrapped_and_immutable(nsc_sys_with_sequences):
    seq = nsc_sys_with_sequences.sequences[0]

    source = seq.source
    image = seq.image
    first_element = seq.get_element_at(0)
    all_elements = seq.elements

    assert isinstance(source, NscSequenceElement)
    assert isinstance(image, NscSequenceElement)
    assert isinstance(first_element, NscSequenceElement)
    assert all(isinstance(element, NscSequenceElement) for element in all_elements)

    if seq.stop is not None:
        assert isinstance(seq.stop, NscSequenceElement)

    with pytest.raises(FrozenInstanceError):
        first_element.object_number = 999  # pyright: ignore[reportAttributeAccessIssue]


def test_open_session_reuses_selector(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences

    with seqs.open_session():
        count_a = len(seqs)
        count_b = len(seqs)
        names = seqs.names

    assert count_a == count_b
    assert len(names) == count_a


def test_sequence_group_access_returns_wrapper(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences

    group_name = "pytest_group_wrapper"
    renamed_group_name = "pytest_group_wrapper_renamed"

    for existing in (group_name, renamed_group_name):
        if existing in seqs.group_names:
            seqs.remove_group(existing)

    seqs.make_new_group(group_name)
    seqs.add_sequence_to_group(group_name, seqs[0])

    group = seqs.get_sequence_group(group_name)
    assert isinstance(group, NscSequenceGroup)
    assert group.name == group_name
    assert len(group) == 1

    seq_name = seqs[0].name
    assert group[0].name == seq_name
    assert group[seq_name].name == seq_name
    assert seq_name in group

    group.rename(renamed_group_name)
    assert group.name == renamed_group_name
    assert renamed_group_name in seqs.group_names

    group.delete()
    assert renamed_group_name not in seqs.group_names


def test_sequence_rename_and_enable_disable(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences
    seq = seqs[0]

    original_name = seq.name
    original_enabled = seq.is_enabled

    temp_name = f"{original_name}_pytest_tmp"
    if seqs.contains_name(temp_name):
        temp_name = f"{temp_name}_2"

    seq.rename(temp_name)
    assert seqs[0].name == temp_name

    seq.is_enabled = not original_enabled
    assert seqs[0].is_enabled is (not original_enabled)

    seq.is_enabled = original_enabled
    seq.rename(original_name)


def test_sequence_views_invalidate_after_structural_change(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences
    stale_view = seqs[0]

    seqs.sort("size")

    with pytest.raises(RuntimeError, match="stale"):
        _ = stale_view.name


def test_sequence_list_tabulate_supports_limit_and_filter(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences

    all_table = seqs.tabulate(show=False)
    assert all_table.row_count == len(seqs)

    limited_table = seqs.tabulate(max_rows=1, show=False)
    assert limited_table.row_count == 1

    zero_table = seqs.tabulate(max_rows=0, show=False)
    assert zero_table.row_count == 0

    first_name = seqs[0].name
    filtered_table = seqs.tabulate(filter_fn=lambda sequence: sequence.name == first_name, show=False)
    assert filtered_table.row_count == 1


def test_sequence_group_tabulate_supports_limit_and_filter(nsc_sys_with_sequences):
    seqs = nsc_sys_with_sequences.sequences

    group_name = "pytest_group_tabulate"
    if group_name in seqs.group_names:
        seqs.remove_group(group_name)

    seqs.make_new_group(group_name)
    max_members = min(2, len(seqs))
    for index in range(max_members):
        seqs.add_sequence_to_group(group_name, index)

    group = seqs.get_sequence_group(group_name)

    all_table = group.tabulate(show=False)
    assert all_table.row_count == len(group)

    limited_table = group.tabulate(max_rows=1, show=False)
    assert limited_table.row_count == 1

    zero_table = group.tabulate(max_rows=0, show=False)
    assert zero_table.row_count == 0

    first_name = group[0].name
    filtered_table = group.tabulate(filter_fn=lambda sequence: sequence.name == first_name, show=False)
    assert filtered_table.row_count == 1

    group.delete()
