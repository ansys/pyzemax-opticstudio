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
.. _ref_diffr_grating:

Diffraction grating parameter scan
==================================

Example demonstrating parameter scan of diffraction grating spacing and effect on geometric MTF.

Steps:

- Launch OpticStudio and load a sample sequential system with a diffraction grating.
- Access the diffraction grating surface and its spacing parameter.
- Open a geometric MTF analysis and configure it for a specific field and wavelength.
- Perform a parameter scan on the grating spacing from 2 to 5 um with 40 steps.
- Auto-plot the resulting MTF curves to visualize the impact of grating frequency variations.
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Diffractive components/Grating.zmx")

    grating = opsys.find_type("DiffractionGrating")
    with opsys.analyses.open_geometric_mtf() as geometric_mtf:
        geometric_mtf.settings(wave=opsys.primary_wavelength)
        out = zmx.parameter.actions.scan_param_analysis(
            geometric_mtf,
            grating.spacing,
            "2 um",
            "5 um",
            num=40,
            show_progress=True,
        )
        out.plot()

    zos.close()

design = opsys = out = zos = None
