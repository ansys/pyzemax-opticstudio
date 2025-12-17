"""Execute a non-sequential ray trace and process the resulting ZRD file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sequential wide angle lens sample file
- Convert this to a non-sequential system
- Execute a NSC Ray Trace, generating a default ZRD file
- Read all the ray data from this file
- Plot the rays as line-segments, and intercepts of rays with each detector.
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()  # Set up logging and other run-time environment settings

import matplotlib.pyplot as plt

# Launch the most recent release version of Ansys ZemaxOpticStudio as a Standalone Application
with zmx.launch_zos() as zos:
    # Load a sequential wide angle lens sample file...
    zos.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    # ... then convert this to a non-sequential system
    opsys = zos.primary_system.tools.run_convert_to_nsc().opsys

    # Set each Source object to emit 1000 rays
    for source in opsys.filter_sources():
        source.num_analysis_rays = 1000

    detectors = list(opsys.filter_detectors())
    # Set each Detector object to "ABSORB" material, so rays hitting the detector are terminated
    for detector in detectors:
        detector.material = "ABSORB"

    # Execute a NSC Ray Trace, with a filter for rays hitting any detector, generating
    # a default ZRD file...
    with zmx.temp_log_level("DEBUG"):
        out = opsys.tools.run_nsc_ray_trace_zrd(
            ray_filter=f"|".join(f"H{d.number}" for d in detectors)
        )
    # ... then read all the rays from this file into structured data.
    rays = out.read_all_rays()

    fig_rays = plt.figure(constrained_layout=True)
    num_to_plot = 50  # the number of randomly selected rays to plot per detector
    for detector, cmap in zip(detectors, ("viridis", "plasma", "cividis")):
        # Select only the rays which hit this detector...
        sub_rays = rays.rays_where(lambda d: d.hit_obj == detector.number)
        # ... then plot a random subset of these rays as line segments
        _, ax_rays = sub_rays.plot(fig=fig_rays, num=num_to_plot, cmap=cmap, show=False)
    ax_rays.set_title(f"{num_to_plot} random traced rays from each source")

    # Now plot the intercepts of all rays at each detector as spot diagrams
    fig_spot, spot_axes = plt.subplots(ncols=len(detectors), constrained_layout=True)
    for detector, ax_spot in zip(detectors, spot_axes):
        # First select only the ray segments which hit this detector...
        segs = rays.data[rays.data.hit_obj == detector.number]

        # ... and get the wavelengths of these rays for color coding
        seg_ray_indices = rays.indices_where(lambda d: d.hit_obj == detector.number, unique=False)
        wavs = rays.wavelengths.m[seg_ray_indices]

        # Then plot the x, y coordinates of these segments at the detector surface
        scatter = ax_spot.scatter(segs.x.m, segs.y.m, s=0.5, c=wavs, cmap="viridis")
        zmx.utilities.plotting.make_scaled_colorbar(
            ax_spot, scatter, label=f"Wavelength [{rays.wavelengths.units:~P}]"
        )

        ax_spot.set_aspect("equal")
        ax_spot.grid(alpha=0.5)

        ax_spot.set_xlabel(f"X [{opsys.lens_units:~P}]")
        ax_spot.set_ylabel(f"Y [{opsys.lens_units:~P}]")
        ax_spot.set_title(f"Intercepts at Detector {detector.number}")

    # Adjust figure size based on number of detectors
    w, h = fig_spot.get_size_inches()
    fig_spot.set_size_inches(1.1 * w * len(detectors), h)

plt.show()
