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
.. _ref_translated_22_seq_spot_diagram:

Sequential spot diagram
=======================

This example demonstrates how to build a spot diagram manually from batch ray traces with a random
pupil sampling, and how to compare it with the RMS and GEO spot radii of the native Standard Spot
analysis.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import matplotlib.pyplot as plt
import numpy as np

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLE = "Sequential/Objectives/Double Gauss 28 degree field.zmx"
MAX_RAYS = 30
HY_VALUES = (0.0, 0.707, 1.0)
COLORS = ("b", "g", "r", "c", "m", "y", "k")

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the Double Gauss sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample(SAMPLE)
print(opsys.filepath)

fields = opsys.fields
wavelengths = tuple(opsys.wavelengths)

###############################################################################
# Sample the pupil
# ----------------
#
# Determine the maximum Y field, used to label the plots, and build a random set of points uniformly
# distributed inside the unit pupil.

max_field = max(field.y.value.m for field in fields)
field_type = "Angle" if fields.field_type.name == "Angle" else "Height"

num_rays = (MAX_RAYS + 1) * (MAX_RAYS + 1)
rng = np.random.default_rng()
radius = np.sqrt(rng.random(num_rays))
angle = rng.random(num_rays) * 2 * np.pi
px = radius * np.cos(angle)
py = radius * np.sin(angle)

###############################################################################
# Trace rays and plot the spots
# -----------------------------
#
# For each normalized field height, trace the whole pupil for all wavelengths with a batch ray trace,
# keep only the rays traced without error or vignetting, and plot their image-plane intercepts.

plt.rcParams["figure.figsize"] = (15, 4)

for n, hy in enumerate(HY_VALUES, start=1):
    plt.subplot(1, 3, n, aspect="equal").set_title(f"Hy: {hy * max_field:.2f} ({field_type})")

    out = opsys.tools.run_batch_ray_trace(
        pupil=True,
        polarization=False,
        ray_trace_type="real",
        wave="all",
        end_surf="image",
        field=-1,  # no field, the normalized hx/hy coordinates are used instead
        hx=np.zeros(num_rays),
        hy=np.full(num_rays, hy),
        px=px,
        py=py,
    )

    for nw, wave in enumerate(wavelengths):
        data = out[wave]

        valid = (data.error_code == 0) & (data.vignette_code == 0)
        x = data.x.m[valid]
        y = data.y.m[valid]

        plt.plot(x, y, ".", ms=1, color=COLORS[nw % len(COLORS)])

plt.suptitle(f"Spot Diagram: {opsys.filepath.name}")
plt.subplots_adjust(wspace=0.8)
plt.draw()

###############################################################################
# Run a standard spot analysis
# ----------------------------
#
# Run the native Standard Spot analysis, referenced to the centroid, for all fields and wavelengths,
# and print the RMS and GEO spot radii at the primary wavelength.

spot = opsys.analyses.run_standard_spot(field="all", wave="all", refer_to="centroid")

primary = opsys.primary_wavelength
rms = [spot[(field, primary)].rms_spot_size for field in fields]
geo = [spot[(field, primary)].geo_spot_size for field in fields]

print("RMS radius: " + "  ".join(f"{value:~P}" for value in rms))
print("GEO radius: " + "  ".join(f"{value:~P}" for value in geo))

spot.plot(cmap="cet_rainbow")

###############################################################################
# Close OpticStudio
# -----------------
#
# Close OpticStudio, then show the manual spot diagram.

zos.close()
plt.show()
