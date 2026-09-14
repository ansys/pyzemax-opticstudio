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
    params=(
        "Sequential/Objectives/Double Gauss 28 degree field.zmx",
        "Non-sequential/Miscellaneous/Lens in lens.zmx",
    ),
)
def sys_for_tools(zos_conn, request):
    """Fixture yielding a system loaded from a sample file.

    This has a "package" level scope meaning it can be shared across any tool
    test in this directory. A sequence of sample files is provided in the params
    of the fixture, resulting in any tool test (which uses this fixture) being
    executed for each sample file automatically.
    """
    zos_conn.load_sample(request.param)
    opsys: zmx.typing.SeqSystem | zmx.typing.NscSystem = zos_conn.primary_system

    yield opsys
