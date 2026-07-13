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

"""Execute a non-sequential ray trace and process the resulting ZRD file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sequential wide angle lens sample file
- Convert this to a non-sequential system
- Execute a NSC Ray Trace, generating a default ZRD file
- Read all the ray data from this file
- Plot the rays as line-segments, and intercepts of rays with each detector.
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()  # Set up logging and other run-time environment settings

import matplotlib.pyplot as plt

# Launch the most recent release version of Ansys ZemaxOpticStudio as a Standalone Application
with zmx.launch_zos() as zos:
    # Load a sequential wide angle lens sample file...
    zos.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    # ... then convert this to a non-sequential system
    opsys = zos.primary_system.infer_as("seq").tools.run_convert_to_nsc().opsys

    # Set each Source object to emit 1000 rays
    for source in opsys.filter_sources():
        source.num_analysis_rays = 1000

    detectors = list(opsys.filter_detectors())
    # Set each Detector object to "ABSORB" material, so rays hitting the detector are terminated
    for detector in detectors:
        detector.material = "ABSORB"

    # Execute a NSC Ray Trace, with a filter for rays hitting any detector, generating
    # a default ZRD file...
    out = opsys.tools.run_nsc_ray_trace(rayfile=True, ray_filter=f"|".join(f"H{d.number}" for d in detectors))
    # ... then read all the rays from this file into structured data.
    rays = out.read_all_rays()

    # Draw the rays on top of the system layout, color coded by source number. This uses ray filtering to
    # only select the first 50 rays hitting each detector.
    sub_rays = [rays.rays_where(lambda d: d.hit_obj == detector.number)[:50] for detector in detectors]
    opsys.draw(rays=sub_rays, ray_color_by="source")

    # Now plot the intercepts of all rays at each detector as spot diagrams
    fig_spot, spot_axes = plt.subplots(ncols=len(detectors), constrained_layout=True)
    for detector, ax_spot in zip(detectors, spot_axes):
        # First select only the ray segments which hit this detector...
        segs = rays.data[rays.data.hit_obj == detector.number]

        # ... and get the wavelengths of these rays for color coding
        seg_ray_indices = rays.indices_where(lambda d: d.hit_obj == detector.number, unique=False)
        wavs = rays.wavelengths.m[seg_ray_indices]

        # Then plot the x, y coordinates of these segments at the detector surface
        scatter = ax_spot.scatter(segs.x.m, segs.y.m, s=0.5, c=wavs, cmap="viridis")
        zmx.utilities.plotting.make_scaled_colorbar(ax_spot, scatter, label=f"Wavelength [{rays.wavelengths.units:~P}]")

        ax_spot.set_aspect("equal")
        ax_spot.grid(alpha=0.5)

        ax_spot.set_xlabel(f"X [{opsys.lens_units:~P}]")
        ax_spot.set_ylabel(f"Y [{opsys.lens_units:~P}]")
        ax_spot.set_title(f"Intercepts at Detector {detector.number}")

    # Adjust figure size based on number of detectors
    w, h = fig_spot.get_size_inches()
    fig_spot.set_size_inches(1.1 * w * len(detectors), h)

plt.show()
