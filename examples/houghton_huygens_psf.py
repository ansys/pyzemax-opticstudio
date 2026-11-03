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
.. _ref_houghton_huygens_psf:

Houghton Huygens PSF
====================

Run a Huygens PSF analysis on the Houghton telescope sample file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Draw the system layout as a static image, using the shaded model export tool
- Execute a Huygens PSF analysis with the primary wavelength
- Plot the results, as a log-scaled surface, via automated output plotting method
"""

import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

fig, (ax_layout, ax_psf) = plt.subplots(1, 2, figsize=(18, 9))
with zmx.launch_zos(load="Samples/Sequential/Telescopes/Houghton.zmx") as zos:
    opsys = zos.primary_system.infer_as("seq")

    fig.sca(ax_layout)
    opsys.static_draw("shaded model", fig=fig, show=False)

    out = zos.analyses.seq.run_huygens_psf(wave=opsys.primary_wavelength)

    fig.sca(ax_psf)
    out.plot(fig=fig, plot_type="surface", log=True)

    opsys = out = zos = None
