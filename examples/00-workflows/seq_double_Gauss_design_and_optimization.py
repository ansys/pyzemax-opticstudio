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
.. _ref_01_sequential_design_workflow:

Sequential optical system design and optimization
=================================================

This example demonstrates an end-to-end sequential workflow for building and
optimizing a four-element, F/4 Double Gauss objective. The complete optical
system is built programmatically using PyZemax, without loading a starting ZMX
file.

The workflow consists of three main steps:

**Step 1 - Build the starting design**
    Build the sequential optical system and define its surfaces, aperture,
    fields, and wavelengths.

**Step 2 - Prepare and analyze the starting design**
    Apply an F-number solve and use Quick Focus to set the image distance.
    Check the system status, then generate the layout and spot diagram of the
    starting design for comparison with the optimized design.

**Step 3 - Optimize and assess the final design**
    Define the optimization variables, construct the merit function using the
    Sequential Optimization Wizard, and optimize the system using Local and
    Hammer optimization. The optimized layout and spot diagram are then
    generated for comparison with the starting design.

PyZemax is used for the main operations. Native ZOS-API access is used
to configure the Sequential Optimization Wizard.

All generated files are saved in a folder named ``Example 1`` next to this script.
"""

# %%
# Imports and configuration
# -------------------------
# Import the required packages, configure PyZemax, and define the output directory.

from pathlib import Path
import matplotlib.pyplot as plt
import ansys.zemax.opticstudio as zmx

# Configure PyZemax and show INFO-level messages during execution.
zmx.auto_configure(log_level="INFO")

# Specify an output directory to save the OpticStudio files generated in this example.
OUT = Path.cwd() / "Example 1"
OUT.mkdir(exist_ok=True)

###############################################################################
# Launch OpticStudio
# ------------------
#
# Launch a new OpticStudio instance in standalone mode.

zos = zmx.launch_zos()

###############################################################################
# Step 1: Build the starting design
# ---------------------------------
#
# Create a sequential optical system and configure the aperture, fields, and
# wavelengths in the System Explorer. Then build the Double Gauss lens in the
# Lens Data Editor and apply pickup solves to maintain its symmetry.

###############################################################################
# Create a sequential optical system
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Reset the current system to create a new sequential optical system before
# entering the lens prescription.

opsys = zos.primary_system
opsys.title = "4-Glass F/4 10-degree Double Gauss"

###############################################################################
# Configure the System Explorer
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Configure the system aperture, fields, wavelengths, and material catalogs
# required for the Double Gauss design.

# Set the system aperture to a 25 mm entrance pupil diameter.
opsys.aperture_type = "EntrancePupilDiameter"
opsys.aperture_value = "25 mm"

# Define four field points as angles between 0 and 10 degrees.
opsys.fields.field_type = "Angle"
opsys.fields[1].y = 0
opsys.fields.append(x=0, y="5 deg", weight=1.0)
opsys.fields.append(x=0, y="7 deg", weight=1.0)
opsys.fields.append(x=0, y="10 deg", weight=1.0)

# Use the visible F, d, and C wavelengths and assign equal weight to each.
opsys.wavelengths.select_preset("FdC_Visible")
for wavelength in opsys.wavelengths:
    wavelength.weight = 1.0

# Check that the required materials are available in the active
# material catalogs. If a material is not available, find a catalog containing
# the material and activate it.
catalogs = opsys.system_data.material_catalogs
available_materials = list(catalogs.get_available_materials())
for material in ("N-LAK21", "SF6"):
    if material not in available_materials:
        catalog = catalogs.find_catalog(material, False)
        catalog.activate()
    else:
        print(f"{material} is available in the active catalog {catalogs.active_names}")

###############################################################################
# Build the lens system in the Lens Data Editor (LDE)
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Build the four-element Double Gauss lens by defining the surface radii,
# thicknesses, and materials. Use the existing surface 1 for the front surface
# of the first lens, then append the remaining Standard surfaces before the
# IMAGE surface. The aperture surface is set as the system stop.

# Define the first lens using N-LAK21.
opsys[1].setdata(name="L1 front", comment="L1 front", radius=30, thickness=5, material="N-LAK21")
opsys.append("Standard", name="L1 back", comment="L1 back", radius=60, thickness=5)

# Define the second lens using SF6.
opsys.append("Standard", name="L2 front", comment="L2 front", radius=30, thickness=5, material="SF6")
opsys.append("Standard", name="L2 back", comment="L2 back", radius=20, thickness=5)

# Add the aperture surface and set it as the system stop.
opsys.append("Standard", name="Aperture Stop").set_as_stop()

# Define the third lens using SF6.
opsys.append("Standard", name="L3 front", comment="L3 front", material="SF6")
opsys.append("Standard", name="L3 back", comment="L3 back")

# Define the fourth lens using N-LAK21.
opsys.append("Standard", name="L4 front", comment="L4 front", material="N-LAK21")
opsys.append("Standard", name="L4 back", comment="L4 back", thickness=150.0)

# The lens is symmetric with respect to the STOP, so the thicknesses of surfaces 5-8 copy ("pick up") those of surfaces 4-1.
opsys['Aperture Stop'].thickness.solver.pickup_from(opsys['L2 back'].thickness)
opsys['L3 front'].thickness.solver.pickup_from(opsys['L2 front'].thickness)
opsys['L3 back'].thickness.solver.pickup_from(opsys['L1 back'].thickness)
opsys['L4 front'].thickness.solver.pickup_from(opsys['L1 front'].thickness)

opsys['L3 front'].radius.solver.pickup_from(opsys['L2 back'].radius, scale_factor = -1)
opsys['L3 back'].radius.solver.pickup_from(opsys['L2 front'].radius, scale_factor = -1)
opsys['L4 front'].radius.solver.pickup_from(opsys['L1 back'].radius, scale_factor = -1)
opsys['L4 back'].radius.solver.pickup_from(opsys['L1 front'].radius, scale_factor = -1)

opsys['L3 front'].clear_sdia.solver.pickup_from(opsys['L2 back'].clear_sdia)
opsys['L3 back'].clear_sdia.solver.pickup_from(opsys['L2 front'].clear_sdia)
opsys['L4 front'].clear_sdia.solver.pickup_from(opsys['L1 back'].clear_sdia)
opsys['L4 back'].clear_sdia.solver.pickup_from(opsys['L1 front'].clear_sdia)

###############################################################################
# Step 2: Check the starting design
# -----------------------------------------------
#
# Apply an F-number solve and use Quick Focus to set the image distance. Then
# check the system status and generate the layout and spot diagram of the
# starting design for comparison with the optimized design.

###############################################################################
# Apply an F-number solve
# ^^^^^^^^^^^^^^^^^^^^^^^
#
# Apply an F-number solve to the radius of surface 9 to maintain an F-number
# of 4. With the entrance pupil diameter set to 25 mm, this corresponds to an
# effective focal length of approximately 100 mm.

# opsys[9].radius.solver.f_number(4.0)

###############################################################################
# Check the system status
# ^^^^^^^^^^^^^^^^^^^^^^^
#
# Check the current system for errors and warnings before analyzing the
# starting design.

opsys.check_current_status()

###############################################################################
# Tabulate and save the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Tabulate the Lens Data Editor (LDE) to review the completed starting design, then
# save the system as a ZMX file before optimization.

opsys.tabulate(strip_zero_columns=True)
opsys.title = "4-Glass F/4 10-degree Double Gauss\n[Starting]"
opsys.save(OUT / "4glass_f4_double_gauss_starting.zmx")

###############################################################################
# Visualize the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Generate a cross-section of the starting design with nine rays per field and
# save the layout as a PNG file.

opsys.static_draw(
    "cross-section",
    num_rays=9,
    fletch_rays=True,
    surf_line_thickness="thick",
    save_path=OUT / "layout_starting.png",
    title = False,
    show=False
)

###############################################################################
# Analyze the starting spot diagram
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run the Standard Spot Diagram analysis using a hexapolar ray pattern with a
# ray density of 32. Plot the resulting spot diagram and save the figure for
# comparison with the optimized design.

with zmx.temp_log_level("WARNING"):
    spot_starting = opsys.analyses.run_standard_spot(pattern="hexapolar", ray_density=20, refer_to = "chief")

spot_starting.plot(cmap="cet_CET_R2", markersize=3,show=False)

plt.savefig(OUT / "spot_diagram_starting.png", dpi=300, bbox_inches="tight")

###############################################################################
# Step 3: Optimize the design
# ---------------------------
#
# Define the independent radii and thicknesses as optimization variables. Build
# a merit function for minimizing the RMS spot radius using the Sequential
# Optimization Wizard, then run a local optimization to improve the design.

###############################################################################
# Run Quick Focus
# ^^^^^^^^^^^^^^^
#
# Run Quick Focus to minimize the RMS spot size, using the centroid as the
# reference.

opsys.tools.run_quick_focus(criterion="spot", use_centroid=True)

###############################################################################
# Define the optimization variables
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Set the independent surface radii and thicknesses as variables for
# optimization. Surface 9 is excluded from the radius variables because its
# radius is controlled by the F-number solve. The thicknesses of surfaces 5
# through 8 are also excluded because they are controlled by pickup solves.

for surface_number in (1, 2, 3, 4):
    opsys[surface_number].radius.solver.make_variable()

for surface_number in (1, 2, 3, 4, 9):
    opsys[surface_number].thickness.solver.make_variable()

# Retrieve the variable parameters and report the total number of variables.
variables = opsys.get_variable_params()
print("Number of variables:", len(variables))

###############################################################################
# Build the merit function
# ^^^^^^^^^^^^^^^^^^^^^^^^
#
# Create the merit function using the Sequential Optimization Wizard. PyZemax
# provides access to the underlying ZOS-API, which is used here to configure
# the wizard settings that are not currently exposed through PyZemax.

def build_merit_function_from_zosapi(zos, opsys):
    """Build the merit function using the Sequential Optimization Wizard."""

    ZOSAPI = zos.ZOSAPI
    mfe = opsys.TheSystem.MFE

    # Clear the existing Merit Function Editor
    mfe.DeleteAllRows()

    # Add an effective focal length target as the first merit function operand.
    effl = mfe.GetOperandAt(1)
    effl.ChangeType(ZOSAPI.Editors.MFE.MeritOperandType.EFFL)
    effl.GetCellAt(2).IntegerValue = 1
    effl.Target = 100.0
    effl.Weight = 1.0

    # Open the Sequential Optimization Wizard.
    wizard = mfe.SEQOptimizationWizard2

    # Configure the optimization criterion to minimize the RMS spot radius relative to the centroid.
    wizard.Type = ZOSAPI.Wizards.OptimizationTypes.RMS
    wizard.Criterion = ZOSAPI.Wizards.CriterionTypes.Spot
    wizard.Reference = ZOSAPI.Wizards.ReferenceTypes.Centroid

    # Sample the pupil using Gaussian quadrature with four rings and six arms.
    wizard.UseGaussianQuadrature = True
    wizard.Rings = 6
    wizard.Arms = ZOSAPI.Wizards.PupilArmsCount.Arms_6
    wizard.Obscuration = 0.0

    # Include all fields and configurations in the merit function and assume axial symmetry.
    wizard.UseAllFields = True
    wizard.UseAllConfigurations = True
    wizard.AssumeAxialSymmetry = True
    wizard.DeleteVignetted = False
    wizard.IgnoreLateralColor = False
    wizard.AddFavoriteOperands = False
    wizard.UseMaximumDistortion = False

    # Constrain the center and edge thicknesses of the glass elements.
    wizard.UseGlassBoundaryValues = True
    wizard.GlassMin = 3.5
    wizard.GlassMax = 6
    wizard.GlassEdgeThickness = 1

    # Constrain the center and edge thicknesses of the air spaces.
    wizard.UseAirBoundaryValues = True
    wizard.AirMin = 0.1
    wizard.AirMax = 1000
    wizard.AirEdgeThickness = 0.1

    # Use grouped boundary constraints rather than adding separate boundary
    # operands for each surface.
    wizard.UseSeparateBoundaryOperForEachSurface = False

    # Build the merit function for nominal optical performance with an overall
    # weight of 1, starting at the first row of the Merit Function Editor.
    wizard.OptimizeForBestNominalPerformance = True
    wizard.OptimizeForManufacturingYield = False
    wizard.OverallWeight = 1.0
    wizard.StartAt = 2

    wizard.OK()
    return mfe

mfe = build_merit_function_from_zosapi(zos, opsys)

# Report the number of operands and calculate the merit function value for the
# starting design.
print("Number of merit function operands:", int(mfe.NumberOfOperands))

merit_function_starting = mfe.CalculateMeritFunction()
print(f"[Starting] merit function = {merit_function_starting:.6g}")


opsys.save()
###############################################################################
# Run local optimization
# ^^^^^^^^^^^^^^^^^^^^^^
#
# Run a local optimization using the damped least squares algorithm. Set the
# number of cycles to Auto. Then visualize the locally optimized design to show the
# resulting changes to the optical system.

opsys.optimize(algorithm="damped least squares", cycles="auto")

###############################################################################
# Save the optimized design
# ^^^^^^^^^^^^^^^^^^^^^^^^^

opsys.title = "4-Glass F/4 10-degree Double Gauss\n[Optimized]"
opsys.save(OUT / "4glass_f4_double_gauss_optimized.zmx")

opsys.static_draw(
    "cross-section",
    num_rays=9,
    fletch_rays=True,
    surf_line_thickness="thick",
    save_path=OUT / "layout_after_local_optimization.png",
    title = False,
    show=False
)

###############################################################################
# Run Hammer optimization
# ^^^^^^^^^^^^^^^^^^^^^^^
#
# Continue the optimization using the Hammer optimizer for 30 seconds with.
# Then visualize the resulting optimized design for
# comparison with the starting and locally optimized designs.
#
# opsys.hammer(algorithm="damped least squares", duration="30 s")
#
# opsys.static_draw(
#     "cross-section",
#     num_rays=9,
#     fletch_rays=True,
#     surf_line_thickness="thick",
#     save_path=OUT / "layout_optimized.png",
#     show=False,
#     title="Optimized design",
# )

###############################################################################
# Analyze the optimized spot diagram
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run the Standard Spot Diagram analysis using the same hexapolar ray pattern
# and ray density as for the starting design. Plot and save the optimized spot
# diagram for comparison with the starting design.

with zmx.temp_log_level("WARNING"):
    spot_optimized = opsys.analyses.run_standard_spot(pattern="hexapolar", ray_density=20, refer_to = "chief")

spot_optimized.plot(show=False, cmap="cet_CET_R2", markersize=3)

plt.savefig(OUT / "spot_diagram_optimized.png", dpi=300, bbox_inches="tight")
# plt.show()

###############################################################################
# Visualize the optimized design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

plotter = opsys.draw(ray_color_by="field", show=False)

# Display the interactive model without blocking gallery execution.
plotter.show(interactive_update=True, auto_close=False)
plt.show()

###############################################################################
# Close OpticStudio
# -----------------

zos.close()
