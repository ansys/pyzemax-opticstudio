"""
Example of how to visualize second order ghosts in a wide angle lens system.

Steps:

- Load the 210 degree field wide angle lens sample system
- Convert the system to NSC, specifying a sensible mechanical stop extent
- Combine the detectors into a single large detector
- Run a ray trace with 100 rays per source and splitting enabled, and automatically
  generate sequences and groups based on the resulting ray paths
- Draw the system using a ray trace with only second order ghosts filtered, and mark
  the ray intercepts at each surface with a dot colored by source
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

with zmx.launch_zos() as zos:
    seq_sys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")

    # First convert the system to NSC, specifying a sensible mechanical stop extent
    stop_extent = 1.1 * seq_sys.stop_surface.mech_sdia.value
    nsc_sys = seq_sys.tools.run_convert_to_nsc(stop_mech_hwidth=stop_extent).opsys

    # Then combine the detectors into a single large detector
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

    # Now run a ray trace with 100 rays per source and splitting enabled, and automatically
    # generate sequences and groups based on the resulting ray paths
    with nsc_sys.temp_params():
        for source in nsc_sys.filter_sources():
            source.num_analysis_rays = 250

        nsc_sys.tools.run_nsc_ray_trace(split_rays=True, generate_sequences="auto-grouped")

    # Finally, draw the system using a ray trace with only second order ghosts filtered, and mark
    # the ray intercepts at each surface with a dot colored by source
    model = nsc_sys.draw(
        title="Wide Angle 210 Degree Field Lens - Second Order Ghosts",
        rays=zmx.NscDrawRayTraceOptions(
            num_rays_per_source=8000,
            enable_splitting=True,
            ray_filter="GhostOrder2",
        ),
        ray_color_by="source",
        mark_ray_intercepts="only",
    )
