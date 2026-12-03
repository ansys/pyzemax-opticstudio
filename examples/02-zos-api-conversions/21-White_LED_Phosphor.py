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
.. _ref_translated_21_white_led_phosphor:

White LED phosphor
==================

This example demonstrates how to model a white LED: a measured blue LED ray file arranged as an array,
the LED geometry from a CAD file, a photoluminescent phosphor volume, an encapsulating lens and a color
detector, followed by a ray trace and true-color detector viewers.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

RAY_FILE = "RAYFILE_LB_T67C_100K_190608_ZEMAX.DAT"
CAD_FILE = "LB_T67C_190608_GEOMETRY.STEP"

###############################################################################
# Define helper functions
# -----------------------
#
# Some object parameters and the data file of CAD objects have no PyZemax wrapper. These helpers access
# them through the raw ZOS-API object row.


def object_cell(obj, column: str):
    """Return the raw ZOS-API object cell for the given NCE column name."""
    return obj.TheNCERow.GetObjectCell(zmx.get_zosapi_symbol(f"Editors.NCE.ObjectColumn.{column}"))


def set_object_file(obj, obj_type_name: str, filename: str):
    """Assign a data file to an NSC object through the raw ZOS-API object type settings."""
    ObjectType = zmx.get_zosapi_symbol(f"Editors.NCE.ObjectType.{obj_type_name}")
    settings = obj.TheNCERow.GetObjectTypeSettings(ObjectType)
    settings.FileName1 = filename
    obj.TheNCERow.ChangeType(settings)


###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and reset the primary system to an empty non-sequential system.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)

opsys = zos.primary_system.reset("nsc").infer_as("nsc")

###############################################################################
# Setup system data
# -----------------
#
# Activate the MISC catalog, set the wavelength to the 0.47 um blue LED pump, and use lumens as the
# source units.

opsys.system_data.material_catalogs.activate("MISC")
opsys.wavelengths[1].wavelength = 0.47
opsys.system_data.units.source_units = "lumen"

###############################################################################
# Setup the LED source
# --------------------
#
# Turn object 1 into a source file using the measured LED ray file. The file name is checked against
# the Objects/Sources/Source Files folder. The source is pre-propagated and arranged as a 5 x 5
# rectangular array. Only the wavelength range has no PyZemax wrapper and uses the raw object cells.

source = opsys[1].change_type(zmx.NscObjectType.SourceFile)
source.filename = RAY_FILE
source.num_layout_rays = 5
source.num_analysis_rays = 1000
source.power = 2.485572
object_cell(source, "Par8").DoubleValue = 0.47  # minimum wavelength
object_cell(source, "Par9").DoubleValue = 0.47  # maximum wavelength

source.pre_propagation_distance = -0.2
source.change_array_settings("Rectangular", nx=5, ny=5)

###############################################################################
# Add the LED geometry
# --------------------
#
# Insert the LED geometry as a CAD Part: STEP/IGES/SAT object, which all rays ignore.

geometry = opsys.append("CADPartSTEPIGESSAT", key="led_geometry")
set_object_file(geometry, "CADPartSTEPIGESSAT", CAD_FILE)
opsys.reload_all()

geometry = opsys[2]
geometry.TheNCERow.TypeData.RaysIgnoreObject = zmx.get_zosapi_symbol("Editors.NCE.RaysIgnoreObjectType.Always")

###############################################################################
# Add the phosphor
# ----------------
#
# Insert a PMMA cylinder volume with a fully Lambertian front face and a photoluminescent bulk, which
# drives the blue-to-white conversion. The photoluminescence model has no PyZemax wrapper and is set up
# through the raw ZOS-API volume physics data.

phosphor = opsys.append("CylinderVolume", z=0.8, material="PMMA", key="phosphor")
object_cell(phosphor, "Par1").DoubleValue = 1.2  # front radius
object_cell(phosphor, "Par2").DoubleValue = 0.1  # z length
object_cell(phosphor, "Par3").DoubleValue = 1.2  # rear radius

front_face = phosphor.faces[1]
lambertian = front_face.create_scatter_model_settings("Lambertian")
lambertian._S_Lambertian.ScatterFraction = 1
front_face.change_scatter_model_settings(lambertian)
front_face.number_of_rays = 1

photo = phosphor.TheNCERow.VolumePhysicsData
photo.Model = zmx.get_zosapi_symbol("Editors.NCE.VolumePhysicsModelType.PhotoluminescenceModel")
photo_settings = photo.ModelSettings._S_PhotoluminescenceModel
photo_settings.BasicAlgorithm = False
photo_settings.AbsorptionFile = "_sample_3.ZAS"
photo_settings.EmissionFile = "_sample_3.ZES"
photo_settings.QuantumYield = "_sample_3.ZQE"
photo_settings.EfficiencySpectrum = zmx.get_zosapi_symbol("Editors.NCE.EfficiencySpectrumType.QuantumYield")
photo_settings.ExtinctionCoefficient = 1e5
photo_settings.ExtinctionWavelength = 0.47
photo_settings.PLDensity = 3.1e17
photo_settings.ConsiderMieScattering = False

###############################################################################
# Add the lens and detector
# -------------------------
#
# Insert the encapsulating standard lens, which picks up its material from the phosphor, and an
# absorbing 150 x 150 pixel color detector.

lens = opsys.append("StandardLens", z=0.9, key="dome")
lens.material.solver.pickup_from(phosphor.material)
lens.front_clear_sdia = 1.2
lens.front_mech_sdia = 1.2
lens.thickness = 1.2
lens.back_radius = -1.2
lens.back_clear_sdia = 1.2
lens.back_mech_sdia = 1.2

detector = opsys.append("DetectorColor", z=7, material="ABSORB", key="detector")
detector.x_half_width = 5
detector.y_half_width = 5
detector.num_x_pixels = 150
detector.num_y_pixels = 150
object_cell(detector, "Par6").IntegerValue = 4  # display data type
object_cell(detector, "Par7").IntegerValue = 3  # display color

opsys.print()

###############################################################################
# Run a non-sequential ray trace
# ------------------------------
#
# Trace with scattering enabled, clearing the detectors first and without saving a ZRD file.

print("Starting Tracing...")
out = opsys.tools.run_nsc_ray_trace(
    show_progress=True,
    clear_detectors=True,
    split_rays=False,
    scatter_rays=True,
    use_pol=False,
    ignore_err=True,
    rayfile=False,
)
print("Finished!")
print(out)

###############################################################################
# Open detector viewers
# ---------------------
#
# Open two true-color detector viewers, one in position space and one in angle space. PyZemax has no
# Detector Viewer wrapper, so both are opened and configured through the raw ZOS-API. They are left
# open so that they are stored with the file when it is saved.

ShowAs = zmx.get_zosapi_symbol("Analysis.DetectorViewerShowAsTypes.TrueColor")
AngleSpace = zmx.get_zosapi_symbol("Analysis.DetectorViewerShowDataTypes.AngleSpace")
DetectorViewer = zmx.get_zosapi_symbol("Analysis.AnalysisIDM.DetectorViewer")

det_position = opsys.TheSystem.Analyses.New_Analysis(DetectorViewer)
settings = det_position.GetSettings().__implementation__
settings.ShowAs = ShowAs
settings.Smoothing = 3
det_position.ApplyAndWaitForCompletion()

det_angle = opsys.TheSystem.Analyses.New_Analysis(DetectorViewer)
settings = det_angle.GetSettings().__implementation__
settings.ShowAs = ShowAs
settings.Smoothing = 3
settings.DataType = AngleSpace
det_angle.ApplyAndWaitForCompletion()

###############################################################################
# Save the system
# ---------------
#

opsys.save(out_dir / "21_White_LED_Phosphor.zmx")
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
