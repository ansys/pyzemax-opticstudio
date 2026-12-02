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

SAMPLE = "Non-sequential/Ray Splitting/Beam splitter.zmx"
ZRD_NAME = "10_API_RayTrace.ZRD"
RAY_FILTER = "X_HIT(2, 4)"  # Only rays which hit object 2 exactly 4 times pass this filter
DETECTOR_NUMBER = 4

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, load the beam splitter sample and save it under a new name.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample(SAMPLE)

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)
opsys.save(out_dir / "10_NSC_ray_trace.zmx")
print(f"Working on: {opsys.filepath}")

###############################################################################
# Run a ray trace and save a ZRD file
# -----------------------------------
#
# Clear all detectors, trace, and save the rays to a ZRD file.

out = opsys.tools.run_nsc_ray_trace(clear_detectors=True, ignore_err=True, rayfile=ZRD_NAME)
print(f"Ray trace completed, ZRD file written to: {out.zrd_file}")

###############################################################################
# Show a filtered detector viewer
# -------------------------------
#
# Show the saved ZRD file in false color with the filter string applied. PyZemax has no Detector Viewer
# wrapper, so the analysis is opened with the generic :meth:`open` dispatch and configured through its
# raw ZOS-API settings.

with opsys.analyses.open(zmx.AnalysisType.DetectorViewer) as detector_view:
    settings = detector_view.TheSettings.__implementation__
    settings.RayDatabaseFilename = ZRD_NAME
    settings.ShowAs = zmx.get_zosapi_symbol("Analysis.DetectorViewerShowAsTypes.FalseColor")
    settings.Filter = RAY_FILTER
    detector_view.run()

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

detector = opsys[DETECTOR_NUMBER]
if not detector.is_detector:
    zos.close()
    raise RuntimeError(f"Object {DETECTOR_NUMBER} is not a detector object.")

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

if zos.license_type.name in ("PremiumEdition", "EnterpriseEdition"):
    # PyZemax cannot open Path Analysis (no settings interface), so the raw ZOS-API is used.
    AnalysisIDM = zmx.get_zosapi_symbol("Analysis.AnalysisIDM")
    ray_path = opsys.TheSystem.Analyses.New_Analysis(AnalysisIDM.PathAnalysis)
    ray_path.GetSettings().__implementation__.RayDatabaseFile = ZRD_NAME
    ray_path.ApplyAndWaitForCompletion()

    text_file = out_dir / "10_RayPathAnalysis.txt"
    ray_path.GetResults().GetTextFile(str(text_file))
    ray_path.Close()
    print(f"Ray path analysis written to: {text_file}")
else:
    print("Ray Path Analysis skipped: a Premium or Enterprise edition license is required.")

###############################################################################
# Save the system
# ---------------
#

opsys.save()
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
