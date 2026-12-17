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
.. _ref_translated_11_basic_seq:

Basic sequential system
=======================

This example demonstrates how to set up a sequential system with Gaussian apodization, build a
cemented doublet, scale the lens to inches, add a rectangular aperture, run quick focus, open a
universal plot, and run a spot diagram.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, reset the primary system to an empty sequential system and save it.

zos = zmx.launch_zos()

opsys = zos.primary_system.reset("seq")
opsys.save(zos.samples_dir / "API" / "Python" / "11_basic_seq.zmx")

###############################################################################
# Setup system data
# -----------------
#
# Set a 20 mm aperture, activate the SCHOTT catalog, apply a Gaussian apodization with a factor of 1
# and select the F, d, C visible wavelength preset.

opsys.aperture_value = "20 mm"
opsys.system_data.material_catalogs.activate("SCHOTT")

opsys.system_data.aperture.apodization_type = zmx.ApodizationType.Gaussian
opsys.system_data.aperture.apodization_factor = 1

opsys.wavelengths.select_preset("FdC_Visible")

###############################################################################
# Build the optical system stack
# ------------------------------
#
# Build the stop followed by a cemented N-BK7 / F2 doublet. The first created surface automatically
# becomes the stop.

surface_1, surface_2, surface_3, surface_4 = opsys.construct(
    zmx.surfaces.StandardData(thickness="5 mm"),
    zmx.surfaces.StandardData(radius="100 mm", thickness="5 mm", material="N-BK7"),
    zmx.surfaces.StandardData(radius="-30 mm", thickness="3 mm", material="F2"),
    zmx.surfaces.StandardData(radius="-80 mm"),
)

print(f"Lens units before scaling: {opsys.system_data.units.lens_units:~P}")

###############################################################################
# Scale the lens to inches
# ------------------------
#
# There is no dedicated executor for the Scale Lens tool, so it is opened with the generic
# :meth:`open` dispatch and configured through the raw ZOS-API tool properties.

with opsys.tools.open(zmx.ToolType.Scale) as scale_lens:
    scale_lens.TheTool.ScaleByUnits = True
    scale_lens.TheTool.ScaleToUnit = zmx.get_zosapi_symbol("Tools.General.ScaleToUnits.Inches")
    print(scale_lens.run())

print(f"Lens units after scaling: {opsys.system_data.units.lens_units:~P}")

###############################################################################
# Add an aperture and quick focus
# -------------------------------
#
# Add a rectangular aperture to the stop surface and run quick focus.

surface_1.change_aperture_type("RectangularAperture", half_width_x=0.1, half_width_y=0.1)

opsys.tools.run_quick_focus()

###############################################################################
# Open a universal plot
# ---------------------
#
# Plot the RMS spot radius versus the thickness of the last surface before the image plane. The
# Universal Plot 1D has no PyZemax wrapper and no ZOS-API settings interface, so it is configured by
# editing its ``.cfg`` file with ``ModifySettings`` and loading it back with ``LoadFrom``.

univ_plot = opsys.TheSystem.Analyses.New_Analysis(zmx.get_zosapi_symbol("Analysis.AnalysisIDM.UniversalPlot1D"))
univ_plot_settings = univ_plot.GetSettings()
print("Universal Plot has analysis specific settings? ", univ_plot.HasAnalysisSpecificSettings)

cfg = zos.data_dir / "Configs" / "UNI.CFG"
univ_plot_settings.Save()
thickness = surface_4.thickness.value.m
univ_plot_settings.ModifySettings(str(cfg), "UN1_SURFACE", str(opsys.num_surfaces - 2))
univ_plot_settings.ModifySettings(str(cfg), "UN1_STARTVAL", str(thickness - 0.4 / 25.4))
univ_plot_settings.ModifySettings(str(cfg), "UN1_STOPVAL", str(thickness + 0.1 / 25.4))
univ_plot_settings.ModifySettings(str(cfg), "UN1_STEPS", str(20))
univ_plot_settings.ModifySettings(str(cfg), "UN1_PAR1", str(10))
univ_plot_settings.ModifySettings(str(cfg), "UN1_OPERAND", "RSRE")
univ_plot_settings.LoadFrom(str(cfg))

###############################################################################
# Run a spot diagram
# ------------------
#
# Open a standard spot diagram with a ray density of 15. The analysis is created through the raw
# ZOS-API and left open (not closed after running) so that it is stored in the session file when
# the system is saved, matching the original ZOS-API example.

spot = opsys.TheSystem.Analyses.New_StandardSpot()
print("Spot has analysis specific settings? ", spot.HasAnalysisSpecificSettings)
spot.GetSettings().RayDensity = 15
spot.ApplyAndWaitForCompletion()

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
