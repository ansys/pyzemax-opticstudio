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
    params=(("Sequential/Objectives/Double Gauss 28 degree field.zmx", True),),
)
def nsc_sys_for_analyses(zos_conn, request):
    """Fixture yielding a sequential system loaded from a sample file.

    This has a "package" level scope meaning it can be shared across any analysis
    test in this directory. A sequence of sample files is provided in the params
    of the fixture, resulting in any analysis test (which uses this fixture) being
    executed for each sample file automatically.
    """
    zos_conn.close_all_analyses()
    sample_file, needs_conversion = request.param
    opsys = zos_conn.load_sample(sample_file)
    if needs_conversion:
        opsys = opsys.convert_to_nsc()

    opsys_: zmx.typing.NscSystem = opsys

    # Some NSC analyses require a ray trace to function correctly.
    opsys_.tools.run_nsc_ray_trace(num_rays_per_source=1000)

    yield opsys_
