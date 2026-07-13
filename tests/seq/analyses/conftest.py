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

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(
    scope="package",
    # TODO (sjr) Add more sample files to test against. More complicated ones
    #            may require additional info being stored / passed to the tests
    #            as, e.g., they may contain regions of some results where NaNs
    #            are fully expected (in fans of some telescope for example); or
    #            they may require increased sampling values for PSF / MTF analyses
    #            to execute successfully. Note also that adding new sample files
    #            here *significantly* increases the number of tests being run, as
    #            each analysis test will be executed for every file defined here!
    params=(
        "Sequential/Objectives/Double Gauss 28 degree field.zmx",
        "Sequential/Objectives/Cooke 40 degree field.zmx",
        "Sequential/Objectives/Wide angle lens 100 degree field.zmx",
    ),
)
def seq_sys_for_analyses(zos_conn, request):
    """Fixture yielding a sequential system loaded from a sample file.

    This has a "package" level scope meaning it can be shared across any analysis
    test in this directory. A sequence of sample files is provided in the params
    of the fixture, resulting in any analysis test (which uses this fixture) being
    executed for each sample file automatically.
    """
    zos_conn.close_all_analyses()
    zos_conn.load_sample(request.param)
    opsys: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys


@pytest.fixture(
    scope="package",
    params=("Sequential/Objectives/Double Gauss 28 degree field.zmx",),
)
def seq_sys_for_slow_analyses(zos_conn, request):
    """Fixture yielding a sequential system loaded from a sample file.

    This is intended for use in analyses which are expected to be slow to execute,
    and so only a limited number of sample files is provided in the params. This has a
    "package" level scope meaning it can be shared across any analysis test in this directory.
    """
    zos_conn.close_all_analyses()
    zos_conn.load_sample(request.param)
    opsys: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys


@pytest.fixture(
    scope="package",
    params=(
        ("Sequential/Diffractive components/Grating.zmx", 3),
        ("Sequential/Diffractive components/Achromatic singlet.zmx", 2),
    ),
)
def seq_sys_for_phase_analyses(zos_conn, request):
    """Fixture yielding a sequential system loaded from a phase related file.

    This has a "package" level scope meaning it can be shared across any analysis
    test in this directory. A sequence of sample files is provided in the params
    of the fixture, resulting in any analysis test (which uses this fixture) being
    executed for each sample file automatically.
    """
    sample, surf = request.param
    zos_conn.load_sample(sample)
    opsys: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys, surf
