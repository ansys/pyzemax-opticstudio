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
.. _ref_translated_25_source_spectrum_grating:

Source spectrum and diffraction grating
=======================================

This example demonstrates how to give two source diodes blackbody spectra, disperse them with a
diffraction grating onto a color detector, switch between the sources with the Multi-Configuration
Editor, and display the resulting spectra.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import matplotlib.pyplot as plt
import numpy as np

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SOURCE_COLOR_MODE = "Editors.NCE.SourceColorMode.BlackBodySpectrum"
NPAR = "Editors.MCE.MultiConfigOperandType.NPAR"

X_HALF_WIDTH = 1.5
Y_HALF_WIDTH = 1.5
NUM_X_PIXELS = 500
NUM_Y_PIXELS = 500

# Linear sRGB primaries (IEC 61966-2-1), used to display the CIE 1931 tristimulus detector data
XYZ_TO_LINEAR_SRGB = np.array(
    [
        [3.2406, -1.5372, -0.4986],
        [-0.9689, 1.8758, 0.0415],
        [0.0557, -0.2040, 1.0570],
    ]
)

###############################################################################
# Define helper functions
# -----------------------
#
# Source spectra and the Multi-Configuration Editor have no PyZemax wrapper, so these helpers set them
# through the raw ZOS-API. A third helper converts CIE 1931 tristimulus data into an sRGB image.


def xyz_to_srgb(xyz_grid: np.ndarray) -> np.ndarray:
    """Convert a CIE 1931 tristimulus grid of shape (3, ny, nx) into an (ny, nx, 3) sRGB image."""
    peak = xyz_grid[1].max()
    if peak > 0:
        xyz_grid = xyz_grid / peak
    linear = np.clip(np.einsum("ij,jxy->xyi", XYZ_TO_LINEAR_SRGB, xyz_grid), 0.0, 1.0)
    return np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)


def set_blackbody_spectrum(source, temperature_k, wavelength_from, wavelength_to, spectrum_count=None):
    """Apply a blackbody spectrum to an NSC source through the raw ZOS-API source data."""
    sources_data = source.TheRow.SourcesData
    sources_data.SourceColor = zmx.get_zosapi_symbol(SOURCE_COLOR_MODE)
    blackbody = sources_data.SourceColorSettings._S_BlackBodySpectrum
    blackbody.TemperatureK = temperature_k
    blackbody.WavelengthFrom = wavelength_from
    blackbody.WavelengthTo = wavelength_to
    if spectrum_count is not None:
        blackbody.SpectrumCount = spectrum_count


def add_npar_operand(TheMCE, row, object_number, parameter_number, config_1_value, config_2_value):
    """Add an NPAR multi-configuration operand through the raw ZOS-API Multi-Configuration Editor."""
    operand = TheMCE.GetOperandAt(row)
    operand.ChangeType(zmx.get_zosapi_symbol(NPAR))
    operand.Param2 = object_number
    operand.Param3 = parameter_number
    operand.GetOperandCell(1).DoubleValue = config_1_value
    operand.GetOperandCell(2).DoubleValue = config_2_value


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
# Build the objects
# -----------------
#
# Build two source diodes, a null object carrying the tilt of the grating, a mirrored diffraction
# grating and a color detector. The diffraction grating has no dedicated PyZemax class, so its
# parameters are written through the raw ZOS-API object data.

source_1 = opsys[1].change_type(zmx.NscObjectType.SourceDiode)
source_2 = opsys.append(zmx.NscObjectType.SourceDiode)
null_obj = opsys.append("NullObject")
grating = opsys.append("DiffractionGrating")
detector = opsys.append("DetectorColor")

null_obj.z = 10
null_obj.tx = 10
grating.ref_object = null_obj
grating.material = "MIRROR"
detector.y = 8.45
detector.tx = 40

grating.LinesPerMicron = 0.6
grating.DiffOrder = 1

detector.x_half_width = X_HALF_WIDTH
detector.y_half_width = Y_HALF_WIDTH
detector.num_x_pixels = NUM_X_PIXELS
detector.num_y_pixels = NUM_Y_PIXELS

###############################################################################
# Setup the sources
# -----------------
#
# Set the divergence of both sources and give them a 6000 K blackbody spectrum. Source 1 uses the
# default spectrum sampling and source 2 a fine one.

source_1.x_divergence = 5
source_2.x_divergence = 5

set_blackbody_spectrum(source_1, temperature_k=6000, wavelength_from=0.45, wavelength_to=0.65)
set_blackbody_spectrum(source_2, temperature_k=6000, wavelength_from=0.4, wavelength_to=0.7, spectrum_count=100)

###############################################################################
# Setup the multi-configuration editor
# ------------------------------------
#
# Add a second configuration and four NPAR operands, so that each configuration activates exactly one
# of the two sources. Parameter 1 is the number of layout rays and parameter 2 the number of analysis
# rays.

TheMCE = opsys.TheSystem.MCE
TheMCE.AddConfiguration(False)
for _ in range(3):
    TheMCE.AddOperand()

add_npar_operand(TheMCE, 1, source_1.number, 1, 200, 0)
add_npar_operand(TheMCE, 2, source_1.number, 2, 1000000, 0)
add_npar_operand(TheMCE, 3, source_2.number, 1, 0, 200)
add_npar_operand(TheMCE, 4, source_2.number, 2, 0, 1000000)

###############################################################################
# Trace each configuration
# ------------------------
#
# Make each configuration current in turn, trace it, and read the CIE 1931 tristimulus grid of the
# color detector, stacked as X, Y and Z along the first axis.

num_configs = TheMCE.NumberOfConfigurations
images = []

for config in range(1, num_configs + 1):
    TheMCE.SetCurrentConfiguration(config)

    out = opsys.tools.run_nsc_ray_trace(
        clear_detectors=True,
        split_rays=False,
        scatter_rays=False,
        use_pol=False,
        ignore_err=True,
        rayfile=False,
        show_progress=True,
    )
    print(f"Configuration {config}: {out}")

    tristimulus = detector.extract_color_data("CIE 1931 tristimulus xyz")
    print(f"Configuration {config}: detector total Y tristimulus = {tristimulus[1].sum():~P}")
    images.append(xyz_to_srgb(tristimulus.m))

###############################################################################
# Save the system
# ---------------
#

saved = opsys.save(out_dir / "25_source_spectrum_diffraction_grating.zmx")
print(f"Saved system to: {saved}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()

###############################################################################
# Plot the spectra
# ----------------
#
# Show the two resulting spectra side by side. The detector data is already shaped (num_y_pixels,
# num_x_pixels), and ``origin="lower"`` keeps the image upright.

extent = [-X_HALF_WIDTH, X_HALF_WIDTH, -Y_HALF_WIDTH, Y_HALF_WIDTH]

fig, axes = plt.subplots(1, len(images), figsize=(10, 4))
for config, (ax, image) in enumerate(zip(np.atleast_1d(axes), images), start=1):
    ax.imshow(image, origin="lower", extent=extent)
    ax.set_title(f"Config = {config}")
    ax.set_xlabel("X [mm]")
    ax.set_ylabel("Y [mm]")
fig.tight_layout()
plt.show()
