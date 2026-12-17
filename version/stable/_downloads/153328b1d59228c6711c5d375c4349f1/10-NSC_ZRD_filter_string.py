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
.. _ref_translated_10_zrd_filter_string:

ZRD filter string
=================

This example demonstrates how to save a ray database (ZRD) file, display it in a filtered Detector
Viewer, apply the same filter string when reading the file back, retrieve detector data, and save a
Ray Path Analysis.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

RAY_FILTER = "X_HIT(2, 4)"  # Only rays which hit object 2 exactly 4 times pass this filter

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, load the beam splitter sample and save it under a new name.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample("Non-sequential/Ray Splitting/Beam splitter.zmx")

detector = opsys[4].infer_as("DetectorRectangle")

opsys.save(zos.samples_dir / "API" / "Python" / "10_NSC_ray_trace.zmx")

###############################################################################
# Run a ray trace and save a ZRD file
# -----------------------------------
#
# Clear all detectors, trace, and save the rays to a ZRD file.

out = opsys.tools.run_nsc_ray_trace(split_rays=True, rayfile=zmx.ZRDFileOption("10_API_RayTrace.ZRD"))

###############################################################################
# Show a filtered detector viewer
# -------------------------------
#
# Show the saved ZRD file in false color with the filter string applied. PyZemax has no Detector Viewer
# wrapper, so the analysis is opened with the generic :meth:`open` dispatch and configured through its
# raw ZOS-API settings.

opsys.analyses.run_detector_viewer(detector=detector, zrd_file=out.zrd_file, ray_filter=RAY_FILTER).plot()

###############################################################################
# Read the ZRD file with a filter
# -------------------------------
#
# The same filter string can be applied natively when reading the ZRD file back.

with opsys.tools.open_zrd_reader() as reader:
    # Set the settings persistently: passing them to run() would try to restore the default ZRD file
    # (named after the lens file) afterwards, which does not exist.
    reader.settings(zrd_file=out.zrd_file, ray_filter=RAY_FILTER)
    zrd = reader.run()
    rays = zrd.read_all(show_progress=False)
    print(f"Read {rays.num_rays} rays passing the filter '{RAY_FILTER}' from the ZRD file.")

###############################################################################
# Read detector data
# ------------------
#
# Retrieve the total hits, total flux and per-pixel flux of the detector.

total_hits = detector.num_incident_rays
pixel_flux = detector.extract_flux_data("flux")
total_flux = pixel_flux.sum()
x_pixels, y_pixels = detector.resolution

print(f" total hits  =  {total_hits}")
print(f" total flux  =  {total_flux:~P}")
print(f" detector resolution = {x_pixels} x {y_pixels} pixels ({detector.num_pixels} in total)")

pix = pixel_flux.ravel()
print(f" first pixel flux = {pix[0]:~P}")

###############################################################################
# Save a ray path analysis
# ------------------------
#
# Export a Ray Path Analysis text file. This analysis requires a Premium license and has no PyZemax
# wrapper, so its settings and text export use the raw ZOS-API objects.

opsys.tools.run_sequence_generator(mode="via-ray-database", zrd_file=out.zrd_file.name, ray_filter=RAY_FILTER)
opsys.sequences.tabulate()

###############################################################################
# Save the system
# ---------------
#

opsys.save()

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
