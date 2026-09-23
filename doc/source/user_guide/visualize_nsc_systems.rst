.. _visualize_nsc_systems:

Draw non-sequential systems
---------------------------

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

The following examples use an extreme wide-angle lens system that PyZemax
converts to a non-sequential system.

.. jupyter-execute::

    with zmx.temp_log_level("WARNING"): # avoid noise in logs for sequential system loading and tracing
        seq_sys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")
        seq_sys.convert_semi_diameters("floating");

        # Before converting to a non-sequential system, you can run a random ray trace on the sequential system to generate rays
        # to overlay on the non-sequential system later. (See the following "Overlay custom rays" section.)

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

To represent a more realistic system, the following code combines the individual
detectors into one large detector and removes the others.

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

This workflow follows the sequential workflow, with a consistent API and nearly
identical customization parameters.

Use default settings
~~~~~~~~~~~~~~~~~~~~

Use the :meth:`.NscSystem.draw` method with its default settings to visualize the
system. PyZemax exports the shaded model triangles from Zemax and creates an
interactive PyVista plot of the system layout. The default ray tracing uses an
NSC ray trace, in which each source emits the number of rays configured for its
layout rays.

For these examples, set the ``show_ray_read_progress`` parameter to ``False`` to
keep progress bars out of the output. In a normal workflow, leave this parameter
at its default value of ``True`` to see ray-reading progress.

.. jupyter-execute::

    nsc_sys.draw(show_ray_read_progress=False);

Specify ray patterns
~~~~~~~~~~~~~~~~~~~~

The ``rays`` parameter of the :meth:`.NscSystem.draw` method accepts the same custom,
precomputed ray paths as the sequential workflow. The built-in ray-trace options
differ because non-sequential systems do not have fields or a defined pupil. Use
the :class:`.NscDrawRayTraceOptions` class to specify the number of rays from
each source and configure splitting, scattering, polarization, and ray filtering.

For example, the following code traces 20 rays from each source with splitting
enabled, filters for rays that hit the mechanical edge of the STOP object, colors
the rays by source, and marks their surface intercepts.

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

Use the :class:`.NscDrawExplicitRayTraceOptions` class, which subclasses the
:class:`.NscDrawRayTraceOptions` class, to specify exact ray start positions,
directions, wavelength numbers, and power. PyZemax adds temporary SourceRay
objects to the system for the duration of the ray trace. For example:

.. jupyter-execute::

    # Visualize an explicitly defined ray starting at the origin and pointing in the (0, 0.25, 1) direction
    nsc_sys.draw(
        rays=zmx.NscDrawExplicitRayTraceOptions(zmx.ExplicitNscRays(x0=0, y0=0, z0=0, l0=0, m0=0.25, n0=1.0)),
        show_ray_read_progress=False,
    );

The following example performs an initial ray trace, uses the Sequence Selector
tool to generate sequences and sequence groups, and uses those groups to filter
rays for visualization:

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

Overlay custom rays
~~~~~~~~~~~~~~~~~~~

As in the sequential workflow, the ``rays`` parameter of the
:meth:`.NscSystem.draw` method accepts precomputed ray paths in several formats.
PyZemax ray-tracing tools return most ray data objects in a system-agnostic
format, so you can visualize them on either sequential or non-sequential layouts.
For example, you can visualize the random rays traced earlier on the
non-sequential system layout:

.. jupyter-execute::

    nsc_sys.draw(mark_ray_intercepts=True, rays=seq_rand_rays.data, surface_opacity=0.75);

The following example runs another ray trace and filters the results to include
only "marginal ray rings." In this example, these rays pass through the STOP
object but fall outside 99% of the clear aperture. The code then visualizes the
filtered rays on the non-sequential layout:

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
