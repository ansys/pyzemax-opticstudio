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
.. _ref_translated_17_nsc_bulk_scatter:

NSC bulk scatter
================

This example demonstrates how to build a non-sequential system with a point source, a rectangular
volume with an angle-scattering bulk model and a detector, open a shaded model and a detector viewer,
and run a ray trace with scattering enabled.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, reset the primary system to an empty non-sequential system, activate the
# SCHOTT catalog and save the system.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)

opsys = zos.primary_system.reset("nsc").infer_as("nsc")
opsys.system_data.material_catalogs.activate("SCHOTT")
opsys.save(out_dir / "17_NSC_BulkScatter.zmx")

###############################################################################
# Insert the source and volume
# ----------------------------
#
# Insert a point source and an N-BK7 rectangular volume 2 lens units downstream. The rectangular volume
# has no dedicated PyZemax class, so its geometry parameters keep their ZOS-API names.

source = opsys.insert(1, zmx.NscObjectType.SourcePoint, num_layout_rays=3, num_analysis_rays=1_000_000, key="source")

volume = opsys.insert(2, "RectangularVolume", z=2, material="N-BK7", key="volume")
volume.X1HalfWidth = 12
volume.Y1HalfWidth = 12
volume.ZLength = 40
volume.X2HalfWidth = 12
volume.Y2HalfWidth = 12

###############################################################################
# Add bulk scatter
# ----------------
#
# Give the volume an angle-scattering model with a 5 lens unit mean free path and a 30 degree scatter
# angle, and draw it at 50% opacity. Volume physics and draw settings have no PyZemax wrapper, so they
# are set through the raw ZOS-API object row.

vol_phys = volume.TheNCERow.VolumePhysicsData
vol_phys.Model = zmx.get_zosapi_symbol("Editors.NCE.VolumePhysicsModelType.AngleScattering")
vol_phys.ModelSettings._S_AngleScattering.MeanPath = 5
vol_phys.ModelSettings._S_AngleScattering.Angle = 30

volume.TheNCERow.DrawData.Opacity = zmx.get_zosapi_symbol("Common.ZemaxOpacity.P50")

###############################################################################
# Insert the detector
# -------------------
#
# Turn object 3 into an absorbing 25 x 25 pixel rectangular detector, 42 lens units behind the volume
# it references. The display-only columns are set through the raw object data.

detector = opsys[3].change_type(zmx.NscObjectType.DetectorRectangle)
detector.ref_object = volume
detector.z = 42
detector.material = "ABSORB"
detector.x_half_width = 15
detector.y_half_width = 15
detector.num_x_pixels = 25
detector.num_y_pixels = 25
detector.TheData.DataType = 0
detector.TheData.Color = 2
detector.TheData.Smoothing = 1

print(opsys)

###############################################################################
# Open a shaded model
# -------------------
#
# Open an NSC shaded model and rotate the view. The rotation is set with ZPL MODIFYSETTINGS keywords
# (see the help files: The Programming Tab > About the ZPL > Keywords), which have no PyZemax
# counterpart, so the ``.cfg`` file is edited with the raw ``ModifySettings`` call. The analysis is
# opened through the raw ZOS-API and left open so that it is stored with the file when it is saved.

cfg_file = out_dir / "17_NSC_BulkScatter.cfg"
shaded = opsys.TheSystem.Analyses.New_Analysis(zmx.get_zosapi_symbol("Analysis.AnalysisIDM.NSCShadedModel"))
shaded_settings = shaded.GetSettings()
shaded_settings.SaveTo(str(cfg_file))
shaded_settings.ModifySettings(str(cfg_file), "SHA_ROTX", "20")
shaded_settings.ModifySettings(str(cfg_file), "SHA_ROTY", "-20")
shaded_settings.ModifySettings(str(cfg_file), "SHA_ROTZ", "30")
shaded_settings.LoadFrom(str(cfg_file))
shaded.ApplyAndWaitForCompletion()

###############################################################################
# Open a detector viewer
# ----------------------
#
# Show the detector as a false-color cross-section with smoothing enabled, using the same approach.

det_cfg_file = out_dir / "17_DetectorViewer.cfg"
det_viewer = opsys.TheSystem.Analyses.New_Analysis(zmx.get_zosapi_symbol("Analysis.AnalysisIDM.DetectorViewer"))
det_settings = det_viewer.GetSettings()
det_settings.SaveTo(str(det_cfg_file))
det_settings.ModifySettings(str(det_cfg_file), "DVW_SHOW", "2")
det_settings.ModifySettings(str(det_cfg_file), "DVW_SMOOTHING", "1")
det_settings.LoadFrom(str(det_cfg_file))
det_viewer.ApplyAndWaitForCompletion()

###############################################################################
# Run a non-sequential ray trace
# ------------------------------
#
# Trace with scattering enabled, without ray splitting or polarization and without saving a ZRD file.

out = opsys.tools.run_nsc_ray_trace(
    clear_detectors=True,
    split_rays=False,
    scatter_rays=True,
    use_pol=False,
    ignore_err=True,
    rayfile=False,
)
print(out)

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
