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
.. _ref_visualize_ghosts:

Visualize second order ghosts
=============================

In this tutorial, a wide angle lens sequential system is converted to a non-sequential system. This is
followed by a ray trace to visualize second order ghosts using the non-sequential drawing capabilities
of PyZemax. The Sequence Selector feature, with its automatic grouping functionality, is leveraged to
automatically organize the ray paths into sequences and groups.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

# sphinx_gallery_thumbnail_number = 2

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio and load a sample sequential system
# ------------------------------------------------------
#
# Next, start OpticStudio and load the Wide Angle Lens 210 Degree Field sample file.

zos = zmx.launch_zos()
seq_sys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")

###############################################################################
# Convert to a non-sequential system
# ----------------------------------
#
# The conversion to a non-sequential system allows for more advanced ray tracing and visualization capabilities,
# such as handling multiple reflections and ghost images.

stop_extent = 1.1 * seq_sys.stop_surface.mech_sdia.value  # specify a sensible mechanical stop extent
nsc_sys = seq_sys.convert_to_nsc(stop_mech_hwidth=stop_extent)

###############################################################################
# To better represent a more realistic sensor, combine all on-axis detectors into a single large detector. This
# is achieved programmatically here by identifying the furthest on-axis detector and resizing it to cover all
# off-axis detectors.

detectors = list(nsc_sys.filter_type("DetectorRectangle"))
furthest_detector = max(detectors, key=lambda d: max(d.x.value, d.y.value))
det_extent = 3 * (furthest_detector.y.value + furthest_detector.y_half_width.value)  # type: ignore
for det in detectors:
    if det.y.value.m == 0.0:  # keep just the on-axis detector
        det.name = "Sensor"
        det.x_half_width = det_extent
        det.y_half_width = det_extent
        det.material = "ABSORB"
    else:
        nsc_sys.remove(det)

###############################################################################
# Execute a ray trace with automatic grouping of sequences
# --------------------------------------------------------
#
# Now run a ray trace with 250 rays per source and splitting enabled, and automatically
# generate sequences and groups based on the resulting ray paths. Internally, this will
# automatically use the Sequence Selector tool after the ray trace is completed.

nsc_sys.tools.run_nsc_ray_trace(num_rays_per_source=250, split_rays=True, generate_sequences="auto-grouped")

second_order_ghost_seqs = nsc_sys.sequences.get_group("GhostOrder2")
if second_order_ghost_seqs is None:
    raise RuntimeError("Expected second order ghost sequences to be present, but none were generated!")

###############################################################################
# Visualize second order ghosts
# -----------------------------
#
# Draw the system using a ray trace with only second order ghosts filtered, and mark
# the ray intercepts at each surface with a dot colored by source.

model = nsc_sys.draw(
    title="Wide Angle 210 Degree Field Lens - Second Order Ghosts",
    rays=zmx.NscDrawRayTraceOptions(
        num_rays_per_source=5000,
        enable_splitting=True,
        ray_filter=second_order_ghost_seqs.name,
    ),
    ray_color_by="source",
    mark_ray_intercepts="only",
)

###############################################################################
# Now the radiant intensity profile for the second order ghosts is computed and visualized on the detector. Here
# the :meth:`~OpticalModelDependentBase.temp_params` context manager is used to temporarily increase the detector
# resolution to 513x513 pixels for the duration of the ray trace and detector analysis.

sensor = nsc_sys["Sensor"].infer_as("DetectorRectangle")
with sensor.temp_params():
    sensor.num_x_pixels = 513
    sensor.num_y_pixels = 513
    out = nsc_sys.tools.run_nsc_ray_trace(
        rayfile=zmx.ZRDFileOption("WideAngle_210_GhostOrder2"),
        num_rays_per_source=10000,
        split_rays=True,
        ray_filter=second_order_ghost_seqs.name,
    )
    det_out = nsc_sys.analyses.run_detector_viewer(detector=sensor, data_type="intensity", zrd_file=out.zrd_file)
    det_out.plot(log=True, cmap="cet_fire")
    out.delete_zrd()


###############################################################################
# To analyze the true color profile of the second order ghosts, the sensor is temporarily changed to a color detector
# and another ray trace is performed. The ``show_as`` parameter is set to ``"true color"`` to visualize the results
# accordingly.

with sensor.temp_change_type("DetectorColor") as color_sensor:
    color_sensor.x_half_width = color_sensor.y_half_width = det_extent
    color_sensor.num_x_pixels = 800
    color_sensor.num_y_pixels = 800
    out = nsc_sys.tools.run_nsc_ray_trace(
        rayfile=zmx.ZRDFileOption("WideAngle_210_GhostOrder2_Color"),
        num_rays_per_source=10000,
        split_rays=True,
        ray_filter=second_order_ghost_seqs.name,
    )
    det_out = nsc_sys.analyses.run_detector_viewer(detector=color_sensor, show_as="true color", zrd_file=out.zrd_file)
    det_out.plot()
    out.delete_zrd()

###############################################################################
# Spot diagram for top second order ghosts
# ----------------------------------------
#
# Select the top 6 sequences with the highest flux (default ordering of sequences) among second order ghosts
# and create a new group for them. This allows for focused analysis on the most significant second order ghost
# sequences, in this case via a spot diagram.
#
# Before performing this analysis, first ensure that sequences with negligible flux are removed as the spot
# analysis is slow to open when there are thousands of sequences defined in the system. Here this is done by
# removing sequences with flux below 0.001% of the mean flux of the direct field sequences.

direct_group = nsc_sys.sequences.get_sequence_group(
    "DirectFields" if "DirectFields" in nsc_sys.sequences.group_names else "Direct"
)
direct_mean_flux = sum(seq.flux for seq in direct_group) / len(direct_group)

threshold = 1e-5 * direct_mean_flux
num_deleted = nsc_sys.sequences.delete_sequences_below_flux(threshold)
zmx.LOGGER.info(f"Deleted {num_deleted} sequences below flux threshold ({threshold:~P})")

nsc_sys.sequences.make_new_group("GhostOrder2_Top6")
for i, seq in enumerate(second_order_ghost_seqs):
    if i >= 6:
        break
    nsc_sys.sequences.add_sequence_to_group("GhostOrder2_Top6", seq)

nsc_sys.analyses.run_nsc_spot(group="GhostOrder2_Top6").plot(cmap="cet_isolum")

###############################################################################
# Close OpticStudio
# -----------------

zos.close()
