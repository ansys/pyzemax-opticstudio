.. _visualize_nsc_systems:

Drawing non-sequential systems
------------------------------

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure(
        theme="dark",
        pyvista_jupyter_backend="html"
    )

    import matplotlib.pyplot as plt
    import numpy as np

    zos = zmx.launch_zos()

The examples on this page use an extreme Wide Angle lens system, which is first converted to a non-sequential system as shown below.

.. jupyter-execute::

    with zmx.temp_log_level("WARNING"): # avoid noise in logs for sequential system loading and tracing
        seq_sys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")
        seq_sys.convert_semi_diameters("floating");

        # Before converting to a non-sequential system, we can run a random ray trace on the sequential system to generate some rays
        # to overlay on the non-sequential system later (see the "Overlaying custom rays" section below)

        seq_rand_ray_opt = zmx.SeqDrawRandomRayTraceOptions(num_rays=33, field=seq_sys.fields.maximum_y)
        px, py = seq_rand_ray_opt.generate_pupil_arrays()

        seq_rand_rays = seq_sys.tools.run_full_sequential_ray_path(
            end_surf=seq_sys.stop_surface,
            wave=seq_rand_ray_opt.wave, field=seq_rand_ray_opt.field,
            px=px, py=py, pupil=True,
        )

.. code:: python

    stop_mech_sdia = seq_sys.stop_surface.mech_sdia.value
    nsc_sys = seq_sys.convert_to_nsc(stop_mech_hwidth=stop_mech_sdia * 1.1)

.. jupyter-execute::
    :hide-code:

    with zmx.temp_log_level("INFO"):
        stop_mech_sdia = seq_sys.stop_surface.mech_sdia.value
        nsc_sys = seq_sys.convert_to_nsc(stop_mech_hwidth=stop_mech_sdia * 1.1)

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::
        :hide-code:

        nsc_sys.tabulate();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::
        :hide-code:

        nsc_sys.tabulate();

To better represent a realistic system, the individual detectors in the non-sequential system are now combined into a single large detector,
and the other detectors are removed.

.. jupyter-execute::

    detectors = list(nsc_sys.filter_type("DetectorRectangle"))
    furthest_detector = max(detectors, key=lambda d: max(d.x.value, d.y.value))
    det_extent = 1.1 * (furthest_detector.y.value + furthest_detector.y_half_width.value)
    for det in detectors:
        if det.y.value.m == 0.0: # keep just the on-axis detector
            det.name = "Sensor"
            det.x_half_width = det_extent
            det.y_half_width = det_extent
            det.material = "ABSORB"
        else:
            nsc_sys.remove(det)

The visualization process is similar to sequential systems, with a consistent API and near-identical parameters for customization.

With sensible defaults
~~~~~~~~~~~~~~~~~~~~~~

Again, the simplest way to visualize the system is to use the :meth:`.NscSystem.draw` method with default settings. This exports the shaded model
triangles from Zemax and creates an interactive PyVista plot of the system layout. The default rays are generated using a NSC Ray Trace
where each source emits a number of rays defined by its number of layout rays property.

Note that throughout this page, the ``show_ray_read_progress`` parameter is set to ``False`` to avoid cluttering the output with progress bars. In a normal workflow,
it is recommended to leave this parameter at its default value of ``True`` so that you can see the progress of ray reading in the output.

.. jupyter-execute::

    nsc_sys.draw(show_ray_read_progress=False);

Defining the ray trace
~~~~~~~~~~~~~~~~~~~~~~

The ``rays`` argument of the :meth:`.NscSystem.draw` accepts the same custom, pre-computed ray paths as for sequential systems, but the built-in ray trace options
are different since non-sequential systems do not have fields or a well-defined pupil. The ray trace options for non-sequential systems are defined by the
:class:`.NscDrawRayTraceOptions` class, which allows you to specify the number of rays to be traced from each source in the system, as well enabling splitting,
scattering, polarization, and ray filtering.

For example, the following traces 20 rays from each source with splitting enabled, and filters only for the rays which hit the mechanical edge of the STOP object.
Rays are colored by source, and ray intercepts are marked on the surfaces.

.. jupyter-execute::

    stop_obj = nsc_sys.find_type("StopElliptical")
    assert stop_obj is not None, "No STOP object found in the system"

.. jupyter-execute::

    nsc_sys.draw(
        rays=zmx.NscDrawRayTraceOptions(
            num_rays_per_source=20,
            enable_splitting=True,
            ray_filter=f"H{stop_obj.number}.1",
        ),
        ray_color_by="source",
        ray_cmap="cet_isolum",
        mark_ray_intercepts=True,
        show_ray_read_progress=False,
    );

The :class:`.NscDrawExplicitRayTraceOptions` class (which subclasses :class:`.NscDrawRayTraceOptions`) allows you to explicitly specify the exact rays to be traced in
terms of starting positions and directions, as well as the wavelength number and power. Internally, this will result in temporary SourceRay objects being added to the
system for the duration of the ray trace. An example of this is shown below:

.. jupyter-execute::

    # Visualize an explicitly defined ray starting at the origin and pointing in the (0, 0.25, 1) direction
    nsc_sys.draw(
        rays=zmx.NscDrawExplicitRayTraceOptions(zmx.ExplicitNscRays(x0=0, y0=0, z0=0, l0=0, m0=0.25, n0=1.0)),
        show_ray_read_progress=False,
    );

A more complex non-sequential system drawing example is shown below, performing an initial ray trace and using the Sequence Selector tool to generate
sequences and sequence groups, then using those groups to filter rays for visualization:

.. jupyter-execute::

    # Run a ray trace with 100 rays per source and splitting enabled, and automatically
    # generate sequences and groups based on the resulting ray paths
    nsc_sys.tools.run_nsc_ray_trace(num_rays_per_source=100, split_rays=True, generate_sequences="auto-grouped")

    # Visualize third order ghosts as a full system "footprint" diagram using the GhostOrder3
    # sequence group which was automatically generated by the Sequence Selector
    nsc_sys.draw(
        rays=zmx.NscDrawRayTraceOptions(
            num_rays_per_source=8000,
            enable_splitting=True,
            ray_filter="GhostOrder3",
        ),
        mark_ray_intercepts="only",
        ray_color_by="source",
        show_ray_read_progress=False,
    );

Overlaying custom rays
~~~~~~~~~~~~~~~~~~~~~~

Just like for sequential systems, the ``rays`` parameter of the :meth:`.NscSystem.draw` method can also accept pre-computed ray paths in
a number of formats. Most ray data objects returned by PyZemax ray tracing tools are "system-agnostic" and so can be visualized on either
sequential or non-sequential system layouts. For example, the random set of rays traced for the sequential system earlier in this page can
be visualized on the non-sequential system layout:

.. jupyter-execute::

    nsc_sys.draw(mark_ray_intercepts=True, rays=seq_rand_rays.data, surface_opacity=0.75);

Another example is shown below, where a new ray trace is performed and the resulting rays are filtered to only include "marginal ray rings" (measured,
in this case, as rays which pass through the STOP object but are outside of 99% of the clear aperture). These rays are then visualized on the
non-sequential system layout:

.. jupyter-execute::

    stop_clear_extent = max(stop_obj.clear_sdia_x.value, stop_obj.clear_sdia_y.value)

    # Execute a ray trace with 4000 rays per source, producing a default ZRD file
    trace_out = nsc_sys.tools.run_nsc_ray_trace(num_rays_per_source=4000, rayfile=True)

    # Read the rays from the ZRD file...
    all_rays = trace_out.read_all_rays()

    # ... and filter as follows:
    marginal_rays = all_rays.rays_where(
        [
            # 1. Only rays which hit the STOP object on its "clear" face (passing through)
            lambda d: (d.hit_obj == stop_obj.number) & (d.hit_face == 0),
            # 2. And, of those rays, only the ones which are outside of 99% of the clear aperture (i.e. "marginal rays")
            lambda d: np.sqrt(d.x.m**2 + d.y.m**2) > 0.99 * stop_clear_extent.m
        ]
    )

    # Finally, visualize the filtered rays on the non-sequential system layout
    nsc_sys.draw(rays=marginal_rays, mark_ray_intercepts=True, ray_color_by="source", ray_opacity=0.75);

.. jupyter-execute::
    :hide-code:
    :hide-output:

    trace_out.delete_zrd()
