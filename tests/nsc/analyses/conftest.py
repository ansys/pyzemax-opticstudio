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
