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

"""
.. _ref_cooke_mtf:

Cooke triplet FFT-MTF analysis
==============================

Run a FFT-MTF analysis on a Cooke Triplet sample file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Draw the system layout, exported as triangle meshes, via PyVista
- Execute a FFT-MTF analysis with specified settings
- Plot the results via automated output plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Objectives/Cooke 40 degree field.zmx")
    opsys.draw()

    out_mtf = opsys.analyses.run_fft_mtf(max_freq=50, sampling="256x256")
    out_mtf.plot()

    zos.close()

    opsys = out_mtf = zos = None
