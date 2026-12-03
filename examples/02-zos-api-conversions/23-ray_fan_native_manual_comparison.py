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
.. _ref_translated_23_ray_fan_comparison:

Native and manual ray fans
==========================

This example demonstrates how to build ray aberration fans manually from batch ray traces, build the
same fans with the native Ray Aberration Fan analysis, and compare the results and execution times.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import time

import matplotlib.pyplot as plt
import numpy as np

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLE = "Sequential/Objectives/Double Gauss 28 degree field.zmx"
MAX_RAYS = 150

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the Double Gauss sample file. The maximum Y field is used to
# normalize the field heights, and the Y pupil fan runs from -1 to +1.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample(SAMPLE)
print(opsys.filepath)

fields = list(opsys.fields)
waves = list(opsys.wavelengths)
num_fields = len(fields)

max_field = max(field.y.value.m for field in fields)
py_ary = np.linspace(-1.0, 1.0, MAX_RAYS + 1)

plt.close("all")
plt.rcParams["figure.figsize"] = (15, 8)

###############################################################################
# Build manual ray fans
# ---------------------
#
# Evaluate the chief ray height at the image surface for each field with the REAY merit function
# operand. PyZemax has no executor for single operand evaluation, so the raw ZOS-API
# ``GetOperandValue`` is used. Then trace the Y pupil fan for all wavelengths with one batch ray trace
# per field, and reference each fan to the chief ray.

tic = time.time()

reay = zmx.get_zosapi_symbol("Editors.MFE.MeritOperandType.REAY")
image_surf_num = opsys.image_surface.number
primary_wave_num = opsys.primary_wavelength.number

chief_ary = np.zeros(num_fields)
for i, field in enumerate(fields):
    hy = 1.0 if max_field == 0 else field.y.value.m / max_field
    chief_ary[i] = opsys.TheSystem.MFE.GetOperandValue(reay, image_surf_num, primary_wave_num, 0, hy, 0, 0, 0, 0)

manual_axes = []
for i, field in enumerate(fields):
    ax = plt.subplot(2, num_fields, i + 1 + num_fields)
    manual_axes.append(ax)

    out_trace = opsys.tools.run_batch_ray_trace(
        pupil=True, polarization=False, field=field, px=np.zeros_like(py_ary), py=py_ary
    )

    for wave in waves:
        y = out_trace[wave].y
        ax.plot(py_ary, (y.m - chief_ary[i]) * 1000, "-", ms=4)

manual = round(time.time() - tic, 3)

###############################################################################
# Build native ray fans
# ---------------------
#
# Run the native Ray Aberration Fan analysis for all fields and wavelengths and plot the tangential
# fans.

tic = time.time()

out_fan = opsys.analyses.run_ray_fan(num_rays=MAX_RAYS // 2, field="all", wave="all")
print(f"{out_fan.description}, units: {out_fan.units_y:~P}")

native_axes = []
for i, (field, field_name) in enumerate(zip(fields, out_fan.metadata.fields)):
    ax = plt.subplot(2, num_fields, i + 1)
    native_axes.append(ax)

    for wave_name in out_fan.metadata.waves:
        tangential, _sagittal = out_fan[field_name, wave_name]
        ax.plot(out_fan.x, tangential.m)

    hy = 1.0 if max_field == 0 else field.y.value.m / max_field
    ax.set_title("Field: %4.3f" % hy)

native = round(time.time() - tic, 3)

###############################################################################
# Compare the timings
# -------------------
#
# Print the execution times of both approaches and label the plots with them.

print(f"Tracing {MAX_RAYS + 1} number of rays")
print(f"Elapsed time is {native} seconds with native code")
print(f"Elapsed time is {manual} seconds with manual code")
print(f"The native code is {round((manual - native) / native * 100, 2)}% faster")

manual_axes[0].set_ylabel("Manual Code (%.3fs)" % manual)
native_axes[0].set_ylabel("Native Code (%.3fs)" % native)

plt.subplots_adjust(wspace=0.5)

###############################################################################
# Close OpticStudio
# -----------------
#
# Close OpticStudio, then show the figure.

zos.close()
plt.show()
