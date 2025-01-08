"""Execute a non-sequential ray trace and process the resulting ZRD file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Set the number of rays to trace via the Source Ellipse object
- Execute a NSC Ray Trace, generating a default ZRD file
- Read all the ray data from this file
- Plot the rays as line-segments, and intercepts with detector as a spot diagram
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()  # Set up logging and other run-time environment settings

import matplotlib.pyplot as plt

# Launch the most recent release version of Ansys ZemaxOpticStudio as a Standalone Application,
# and immediately load a sample file
with zmx.launch_zos(load="Samples/NSC_Data1.zmx") as zos:
    opsys: zmx.typing.NscSystem = zos.primary_system

    # Get the Source Ellipse object...
    source: zmx.typing.SourceEllipseObject = opsys.find(lambda obj: obj.is_source)
    # ... and set the number of rays we want to trace
    source.num_analysis_rays = 5000

    # Get the Detector object
    detector = opsys.find(lambda obj: obj.is_detector)

    # Execute a NSC Ray Trace, with a filter for rays hitting the detector, generating
    # a default ZRD file...
    with zmx.temp_log_level("DEBUG"):
        out = opsys.tools.run_nsc_ray_trace_zrd(ray_filter=f"H{detector.number}")
    # ... then read all the rays from this file into structured data.
    rays = out.read_all_rays()

    # Make a figure with two axes: one for plotting some of the rays themselves,
    # and the other for producing a spot diagram at the detector.
    fig, (ax_rays, ax_spot) = plt.subplots(ncols=2)

    fig.sca(ax_rays)
    num_to_plot = 250  # the number of randomly selected rays to plot
    # Call the automated plot method on rays to generate a ray line segments plot
    _, ax_rays = rays.plot(fig=fig, num=num_to_plot, show=False)
    ax_rays.set_title(f"{num_to_plot} random traced rays")

    # Grab all of the segment data for all rays as a single structured array block...
    segs = rays.data
    # ... and apply a boolean mask to this to get only the segments which hit the detector
    segs_at_det = segs[segs.hit_obj == detector.number]

    # Then plot the x, y coordinates of these segments to get a spot diagram at the detector
    ax_spot.scatter(segs_at_det.x.m, segs_at_det.y.m, s=0.5)
    ax_spot.set_aspect("equal")
    ax_spot.grid(alpha=0.5)

    ax_spot.set_xlabel(f"X [{opsys.lens_units:~P}]")
    ax_spot.set_ylabel(f"Y [{opsys.lens_units:~P}]")
    ax_spot.set_title("Spot Diagram at Detector")

    w, h = fig.get_size_inches()
    fig.set_size_inches(2 * w, h)

plt.show()
