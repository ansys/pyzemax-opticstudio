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
.. _ref_translated_24_nsc_detectors:

NSC detectors
=============

This example demonstrates how to build a non-sequential system with an elliptical source, an aspheric
surface, a standard lens with coatings and scattering, a color detector and a rectangular detector,
run a ray trace, and extract and plot the detector data.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import time

import matplotlib.pyplot as plt
import numpy as np

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, reset the primary system to an empty non-sequential system and activate the
# SCHOTT catalog.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)
test_file = out_dir / "24_nsc_detectors.zmx"

opsys = zos.primary_system.reset("nsc").infer_as("nsc")
opsys.system_data.material_catalogs.activate("SCHOTT")

###############################################################################
# Build the objects
# -----------------
#
# Build an elliptical source, an aspheric surface, a standard lens, a 200 x 150 pixel color detector
# and a 100 x 100 pixel rectangular detector referenced to the color detector. The aspheric surface has
# no dedicated PyZemax class, so its parameters are set through the raw ZOS-API object row.

source = opsys[1].change_type(zmx.NscObjectType.SourceEllipse)
source.num_layout_rays = 100
source.num_analysis_rays = int(1e6)
source.gauss_x = 50
source.gauss_y = 50

asphere = opsys.append(zmx.NscObjectType.AsphericSurface2, x=1.5, z=9.99, material="ABSORB")
asphere.TheRow.GetObjectCell(zmx.get_zosapi_symbol("Editors.NCE.ObjectColumn.Par3")).DoubleValue = 0.5
asphere.TheRow.GetObjectCell(zmx.get_zosapi_symbol("Editors.NCE.ObjectColumn.Par4")).DoubleValue = 1.0
asphere.TheRow.GetObjectCell(zmx.get_zosapi_symbol("Editors.NCE.ObjectColumn.Par9")).IntegerValue = 1

lens = opsys.append(zmx.NscObjectType.StandardLens, y=1.5, z=8.99, material="N-BK7")

det_color = opsys.append(
    zmx.NscObjectType.DetectorColor,
    z=10,
    x_half_width=8.223,
    y_half_width=2.565,
    num_x_pixels=200,
    num_y_pixels=150,
)

det_rect_x, det_rect_y = 10.0, 12.23
det_rect = opsys.append(
    zmx.NscObjectType.DetectorRectangle,
    z=1e-3,
    x_half_width=det_rect_x,
    y_half_width=det_rect_y,
    num_x_pixels=100,
    num_y_pixels=100,
)
det_rect.ref_object = det_color

###############################################################################
# Setup the standard lens faces
# -----------------------------
#
# Make the first face absorbing, coat the second face, and give the third face a Lambertian scatter
# model generating 2 scatter rays. Pixel interpolation of the color detector is disabled through the raw
# ZOS-API object row.

lens.faces[0].face_is = "Absorbing"
lens.faces[1].face_is = "ObjectDefault"
lens.faces[1].coating = "I.50"

scatter_settings = lens.faces[2].create_scatter_model_settings("Lambertian")
scatter_settings._S_Lambertian.ScatterFraction = 0.5
lens.faces[2].change_scatter_model_settings(scatter_settings)
lens.faces[2].number_of_rays = 2

det_color.TheRow.TypeData.UsePixelInterpolation = False

opsys.print()

###############################################################################
# Run a non-sequential ray trace
# ------------------------------
#
# Trace with scattering enabled, clearing all detectors first.

out = opsys.tools.run_nsc_ray_trace(
    clear_detectors=True,
    split_rays=False,
    scatter_rays=True,
    use_pol=False,
    ignore_err=True,
)
print(out)

###############################################################################
# Save the system
# ---------------
#

opsys.save(test_file)
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Plot detector data
# ------------------
#
# Extract and plot the color detector data and the incoherent irradiance of the rectangular detector.

tic = time.time()

xyz = det_color.extract_color_data("CIE 1931 tristimulus xyz")
print(f"Color detector tristimulus data shape: {np.shape(xyz)}, units: {xyz.units:~P}")
print(f"Rays incident on the color detector: {det_color.num_incident_rays}")
det_color.plot_color_data(data_type="power", show=False)

flux = det_rect.extract_flux_data("flux / area")
print(f"Total flux on the rectangular detector: {det_rect.extract_flux_data('flux').sum():~P}")
det_rect.plot_flux_data(data_type="flux / area", cmap="jet", show=False)

print(f"Elapsed time is {round(time.time() - tic, 3)} seconds.")
print(f"Peak irradiance: {flux.max():~P}")

opsys.save()

###############################################################################
# Close OpticStudio
# -----------------
#
# Close OpticStudio, then show the figures.

zos.close()
plt.show()
