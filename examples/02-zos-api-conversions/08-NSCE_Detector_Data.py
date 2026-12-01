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
.. _ref_translated_08_nsc_detector_data:

NSC detector data
=================

This example demonstrates how to replace an object with a polar detector, align it using the global
transform of another object, run a ray trace, save and reload detector data files, and read
single-value, full-grid and coherent data from polar and rectangular detectors.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import math

import numpy as np

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLE = "Non-sequential/Scattering/ABg scattering surface.zmx"

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the ABg scattering surface sample system.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample(SAMPLE)
print(opsys.filepath)

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)

###############################################################################
# Replace object 3 with a polar detector
# --------------------------------------
#
# Delete the specular ray blocker and insert a polar detector in its place. The detector is co-located
# and co-aligned with object 2 using its global transform, converting the rotation matrix to tilts as
# described in the KBA "Rotation Matrix and Tilt About X/Y/Z in OpticStudio".

opsys.remove(3)
polar_det = opsys.insert(3, zmx.NscObjectType.DetectorPolar, radial_size=20)

rotation, position = opsys[2].global_transform
polar_det.x, polar_det.y, polar_det.z = position

polar_det.tx = math.degrees(math.atan2(-rotation[1, 2], rotation[2, 2]))
polar_det.ty = math.degrees(math.asin(rotation[0, 2]))
polar_det.tz = math.degrees(math.atan2(-rotation[0, 1], rotation[0, 0]))

# Remove the ABSORB material from object 4, which is the rectangular detector
rect_det = opsys[4].infer_as(zmx.NscObjectType.DetectorRectangle)
rect_det.material = ""

###############################################################################
# Run a non-sequential ray trace
# ------------------------------
#
# Trace with scattering enabled. ``clear_detectors=True`` clears all detectors before tracing.

out = opsys.tools.run_nsc_ray_trace(
    clear_detectors=True,
    split_rays=False,
    scatter_rays=True,
    use_pol=False,
    ignore_err=True,
)
print(out)

###############################################################################
# Save and reload detector data
# -----------------------------
#
# Save the detector data to file and load it back. This is not strictly needed here, since the results
# are already loaded, but it demonstrates the API. Polar detectors use ``.DDP`` files and rectangular
# detectors ``.DDR`` files.

polar_file = polar_det.save_data(out_dir / "08_detector3polar.ddp", on_overwrite="pass")
rect_file = rect_det.save_data(out_dir / "08_detector4rect.ddr", on_overwrite="pass")
print(f"Saved detector data to: {polar_file} and {rect_file}")

polar_det.load_data(polar_file)
rect_det.load_data(rect_file)

###############################################################################
# Read polar detector data
# ------------------------
#
# Single values such as the radial RMS (pixel -4) and the chromaticity of the whole detector (pixel 0)
# have no PyZemax wrapper, so they are read with the raw ZOS-API ``GetPolarDetectorData``. Full grids
# are read natively; the CIE 1931 tristimulus data is returned with the X, Y and Z grids stacked along
# the first axis.

the_nce = opsys.NCE
flag_power = zmx.get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Power")
flag_cx = zmx.get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Cx")
flag_cy = zmx.get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Cy")

_, polar_radial_rms = the_nce.GetPolarDetectorData(polar_det.number, -4, flag_power)
_, polar_chrom_x = the_nce.GetPolarDetectorData(polar_det.number, 0, flag_cx)
_, polar_chrom_y = the_nce.GetPolarDetectorData(polar_det.number, 0, flag_cy)
print(f"Polar detector radial RMS: {polar_radial_rms:.6f} deg")
print(f"Polar detector chromaticity: Cx = {polar_chrom_x:.6f}, Cy = {polar_chrom_y:.6f}")

tristimulus = polar_det.extract_polar_data("CIE 1931 tristimulus xyz")
tri_x, tri_y, tri_z = tristimulus
print(f"Tristimulus grids {tri_x.shape}, totals: X = {tri_x.sum():~P}, Y = {tri_y.sum():~P}, Z = {tri_z.sum():~P}")

polar_power = polar_det.extract_polar_data("power")
print(f"Polar detector total power: {polar_power.sum():~P}")

###############################################################################
# Read rectangular detector data
# ------------------------------
#
# The standard deviation over the whole detector (pixel -4) is read with the raw ZOS-API
# ``GetDetectorData``. The flux grids are extracted natively, with units attached.

_, rect_std_dev = the_nce.GetDetectorData(rect_det.number, -4, 0)
print(f"Rectangular detector flux standard deviation: {rect_std_dev:.6g}")
print(f"Rectangular detector incident rays: {rect_det.num_incident_rays}")

rect_flux = rect_det.extract_flux_data("flux")
rect_flux_area = rect_det.extract_flux_data("flux / area")
rect_flux_solid_angle = rect_det.extract_flux_data("flux / solid angle")
print(f"Total flux: {rect_flux.sum():~P}")
print(f"Peak flux / area: {rect_flux_area.max():~P}")
print(f"Peak flux / solid angle: {rect_flux_solid_angle.max():~P}")

###############################################################################
# Read coherent data
# ------------------
#
# Read the coherent data of the rectangular detector. The values are not very meaningful for this file;
# they only demonstrate the API.

print(f"Total coherent amplitude: {rect_det.total_coherent_amplitude:~P}")
print(f"Total coherent power: {rect_det.total_coherent_power:~P}")

coherent = rect_det.extract_coherent_data("complex")
print(f"Coherent field grid {coherent.shape}, peak modulus: {np.abs(coherent).max():.6g}")

###############################################################################
# Save the system
# ---------------
#

saved = opsys.save(out_dir / "08_NSCEDetectorData.zmx")
print(f"Saved file: {saved}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
