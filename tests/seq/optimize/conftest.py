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

from pathlib import Path

import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(
    scope="package",
    params=("DoubleGaussSpotSizeOpt.zmx",),
)
def seq_sys_for_optimization(zos_conn, request):
    """Fixture yielding a sequential system loaded from a sample file.

    This has a "package" level scope meaning it can be shared across any optimization
    test in this directory. A sequence of sample files is provided in the params
    of the fixture, resulting in any optimization test (which uses this fixture) being
    executed for each sample file automatically.
    """
    lens_file: Path = Path(__file__).parent / "data" / request.param
    if not lens_file.is_file():
        pytest.fail(f"Missing test asset file: {lens_file}")

    opsys: zmx.typing.SeqSystem = zos_conn.load(lens_file)
    yield opsys
