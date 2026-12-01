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

Build and optimize a sequential optical system
==============================================

This example uses PyZemax to build and optimize a four-element, F/4
Double Gauss objective with a maximum field angle of 10 degrees.

The optical system is created directly in the Lens Data Editor (LDE) without
loading an existing .zmx file. The starting prescription is based on the
OpticStudio 4-Glass F/4 10-degree Double Gauss sample. Its radii and
thicknesses are rounded to the nearest 0.5 mm to provide an intentionally
non-optimized starting design.

The example demonstrates how to:

#. Build a sequential optical system and define its system settings.
#. Apply solves and assess the starting design.
#. Define optimization variables and build a merit function.
#. Run local and Hammer optimization.
#. Assess and save the optimized design.

PyZemax is used for the main operations. Native ZOS-API access is used
to configure the Sequential Optimization Wizard.

All generated files are saved in an ``output`` folder next to this script.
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
# Create a sequential optical system, enter the lens prescription, and
# configure the aperture, fields, and wavelengths. Thickness pickup solves
# are used to preserve the approximate symmetry of the Double Gauss design.

###############################################################################
# Create a sequential optical system
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Reset the current system to create a new sequential optical system before
# entering the lens prescription.

opsys = zos.reset_system(mode="seq")
opsys.title = "4-Glass F/4 10-degree Double Gauss"

###############################################################################
# Configure System Explorer
# ^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Define a 25 mm entrance pupil diameter.

opsys.aperture_type = "EntrancePupilDiameter"
opsys.aperture_value = "25 mm"

# Define four field points as angles, with a maximum field angle of 10 degrees.
opsys.fields.field_type = "Angle"
opsys.fields[1].y = 0
opsys.fields.append(x=0, y="5 deg", weight=1.0)
opsys.fields.append(x=0, y="7.07 deg", weight=1.0)
opsys.fields.append(x=0, y="10 deg", weight=1.0)

# Use the visible F, d, and C spectral lines with equal weights.
opsys.wavelengths.select_preset("FdC_Visible")
for wavelength in opsys.wavelengths:
    wavelength.weight = 1.0


###############################################################################
# Enter the lens prescription
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Define surface 1 and insert the remaining surfaces before the IMAGE
# surface. Radius and thickness values are specified in millimetres.
# A surface without a material assignment represents an air space.

opsys[1].setdata(name="L1 front", radius=26.5, thickness=4.5, material="N-LAK21")
opsys.append("Standard", name="L1 back", radius=54.5, thickness=3.0)

opsys.append("Standard", name="L2 front", radius=24.0, thickness=4.5, material="SF6")
opsys.append("Standard", name="L2 back", radius=16.5, thickness=9.5)

opsys.append("Standard", name="Aperture", thickness=9.5).set_as_stop()

opsys.append("Standard", name="L3 front", radius=-19.0, thickness=4.5, material="SF6")
opsys.append("Standard", name="L3 back", radius=-28.5, thickness=3.0)

opsys.append("Standard", name="L4 front", radius=-140.5, thickness=4.5, material="N-LAK21")
opsys.append("Standard", name="L4 back", radius=-30.5,thickness=79.0)

###############################################################################
# Step 2: Focus and assess the starting design
# --------------------------------------------
#
# Apply an F-number solve, run Quick Focus, and check the current system
# status. The starting layout, spot diagram, and ZMX file are then saved for
# comparison with the optimized design.

###############################################################################
# Apply an F-number solve
# ^^^^^^^^^^^^^^^^^^^^^^^
#
# Adjust the radius of the surface before IMAGE to maintain an F-number of 4.

opsys[9].radius.solver.f_number(4.0)

###############################################################################
# Run Quick Focus
# ^^^^^^^^^^^^^^^
#
# Adjust the image distance to minimize the spot size relative to the centroid.

# With an effective focal length of approximately 100 mm, this corresponds to an F-number near F/4.
opsys.tools.run_quick_focus(criterion="spot", use_centroid=True)

###############################################################################
# Check the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run the current-system status check before generating the starting layout
# and spot diagram.

opsys.check_current_status()

###############################################################################
# Draw the starting layout
# ^^^^^^^^^^^^^^^^^^^^^^^^
#
# Generate a cross-section of the starting optical system and save it as a .png file.

opsys.static_draw(
    "cross-section",
    num_rays=9,
    fletch_rays=True,
    surf_line_thickness="thick",
    save_path=OUT / "layout_starting.png",
    show=False,
    title="Starting design",
)

###############################################################################
# Plot the starting spot diagram
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run the Standard Spot Diagram analysis and save the resulting figure.

with zmx.temp_log_level("WARNING"):
    spot_starting = opsys.analyses.run_standard_spot(
        pattern="hexapolar",
        ray_density=32,
    )

spot_starting.plot(cmap="cet_CET_R2", markersize=3, show=False)
plt.savefig(OUT / "spot_diagram_starting.png", dpi=300, bbox_inches="tight")
# plt.show()

###############################################################################
# Save the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^

opsys.save(OUT / "4glass_f4_double_gauss_starting.zmx")

###############################################################################
# Step 3: Prepare the system for optimization
# -------------------------------------------
#
# Define the independent radii and thicknesses as optimization variables.
# Then use the native ZOS-API Sequential Optimization Wizard to build a
# merit function based on RMS spot radius.

###############################################################################
# Define the optimization variables
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Make the selected surface radii variable. Surface 9 is excluded because
# its radius is controlled by the F-number solve.

for surface_number in (1, 2, 3, 4, 6, 7, 8):
    opsys[surface_number].radius.solver.make_variable()

# Make the independent thicknesses variable. The thicknesses of surfaces
# 5 to 8 remain controlled by their pickup solves.
for surface_number in (1, 2, 3, 4, 9):
    opsys[surface_number].thickness.solver.make_variable()

variables = opsys.get_variable_params()
print("Number of variables:", len(variables))

###############################################################################
# Close OpticStudio
# -----------------

zos.close()
