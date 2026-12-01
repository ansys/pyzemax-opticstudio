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
.. _ref_translated_05_read_zrd_file:

Read a ZRD file
===============

This example demonstrates how to run a non-sequential ray trace that saves a ray database (ZRD) file,
read that file back with the Ray Database Reader, and print every ray with all of its segment data.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLE = "Non-sequential/Miscellaneous/Digital_projector_flys_eye_homogenizer.zmx"
ZRD_NAME = "Digital_projector_flys_eye_homogenizer.ZRD"

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the non-sequential sample system.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample(SAMPLE)
print(opsys.filepath)

###############################################################################
# Limit the source rays
# ---------------------
#
# Set the first source object to emit only 2 analysis rays, which keeps the printed output short.

source = next(opsys.filter_sources())
source.num_analysis_rays = 2

###############################################################################
# Run a ray trace and save a ZRD file
# -----------------------------------
#
# Trace with ray splitting and polarization enabled, saving the result to a ZRD file.

out = opsys.tools.run_nsc_ray_trace(
    clear_detectors=True,
    split_rays=True,
    scatter_rays=False,
    use_pol=True,
    ignore_err=True,
    rayfile=ZRD_NAME,
)
print(f"Ray trace completed, ZRD file written to: {out.zrd_file}")

###############################################################################
# Read the ZRD file
# -----------------
#
# Open the generated file with the Ray Database Reader and read every ray into a structured
# container. Coordinates, intensity, path length and phases are returned with units attached.

with opsys.tools.open_zrd_reader() as reader:
    reader.zrd_file = out.zrd_file
    print(reader.zrd_file)

    zrd = reader.run()

    rays = zrd.read_all(show_progress=False)
    print(f"Read {rays.num_rays} rays from the ZRD file.\n")

    wavelengths = rays.wavelengths
    for ray_number, segments in enumerate(rays, start=1):
        print(
            "\n\nrayNumber: %d, wavelength: %s, numSegments: %d\n"
            % (ray_number, f"{wavelengths[ray_number - 1]:~P}", segments.num_segments)
        )

        for i in range(segments.num_segments):
            print(
                """segmentLevel: %d, segmentParent: %d,
hitObj: %d, hitFace: %d, insideOf: %d, status: %s,
x: %s, y: %s, z: %s, l: %f, m: %f, n: %f,
exr: %f, exi: %f, eyr: %f, eyi: %f, ezr: %f, ezi: %f,
intensity: %s, pathLength: %s, xybin: %d, lmbin: %d,
xNorm: %f, yNorm: %f, zNorm: %f,
index: %f, startingPhase: %s, phaseOf: %s, phaseAt: %s
"""
                % (
                    segments.level[i],
                    segments.parent[i],
                    segments.hit_obj[i],
                    segments.hit_face[i],
                    segments.inside_of[i],
                    segments.status[i],
                    f"{segments.x[i]:~P}",
                    f"{segments.y[i]:~P}",
                    f"{segments.z[i]:~P}",
                    segments.l[i],
                    segments.m[i],
                    segments.n[i],
                    segments.ex[i].real,
                    segments.ex[i].imag,
                    segments.ey[i].real,
                    segments.ey[i].imag,
                    segments.ez[i].real,
                    segments.ez[i].imag,
                    f"{segments.intensity[i]:~P}",
                    f"{segments.path_length[i]:~P}",
                    segments.xy_bin[i],
                    segments.lm_bin[i],
                    segments.xnorm[i],
                    segments.ynorm[i],
                    segments.znorm[i],
                    segments.nr[i],
                    f"{segments.phase_init[i]:~P}",
                    f"{segments.phase_of[i]:~P}",
                    f"{segments.phase_at[i]:~P}",
                )
            )

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
