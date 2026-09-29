.. _visualize_seq_systems:

Draw sequential systems
-----------------------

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

The following examples use a wide-angle lens system with a 100-degree field of view.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        seq_sys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")

        # Convert any surfaces which do not have apertures already defined to Floating apertures so that
        # the batch ray traces required for visualization correctly take account of ray vignetting
        seq_sys.convert_semi_diameters("floating");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        seq_sys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")

        # Convert any surfaces which do not have apertures already defined to Floating apertures so that
        # the batch ray traces required for visualization correctly take account of ray vignetting
        seq_sys.convert_semi_diameters("floating");

Use default settings
~~~~~~~~~~~~~~~~~~~~

Use the :meth:`.SeqSystem.draw` method with its default settings to visualize the
system. PyZemax exports the shaded model triangles from Zemax and creates an
interactive PyVista plot of the system layout. PyZemax generates default rays
with a ``hexapolar`` pattern that has six rings and six rays per ring for each
field at the primary wavelength.

.. jupyter-execute::

    seq_sys.draw();

Color lens meshes by surface
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

By default, PyZemax draws all lens meshes with the same color. To distinguish
surfaces, set the ``color_by`` parameter to ``"surface"``. PyZemax assigns each
surface a color from the specified colormap or a default colormap. You can also
specify ``ray_cmap`` for the rays, which PyZemax colors according to the
``ray_color_by`` parameter. The default value is ``"segment"``.

.. jupyter-execute::

    seq_sys.draw(color_by="surface", cmap="cividis", ray_cmap="cividis_r");

Specify ray patterns
~~~~~~~~~~~~~~~~~~~~

The ``rays`` parameter of the :meth:`.SeqSystem.draw` method accepts an object
that subclasses the :class:`.SeqDrawRayTraceOptionsBase` class. This object
defines how PyZemax generates and traces rays for visualization. PyZemax uses
the :class:`.SeqDrawHexapolarRayTraceOptions` class for the default hexapolar
pattern. To use a different pattern, create an instance of the desired ray-trace
options class and pass the instance to ``rays``.

For example, use the :class:`.SeqDrawGridRayTraceOptions` class to generate a
square grid with 17 rays per side:

.. jupyter-execute::

    seq_sys.draw(rays=zmx.SeqDrawGridRayTraceOptions(num_rays_per_axis=17));

Use the :class:`.SeqDrawXYFanRayTraceOptions` class to create an XY-fan pattern
for only the widest-angle field:

.. jupyter-execute::

    seq_sys.draw(rays=zmx.SeqDrawXYFanRayTraceOptions(field=seq_sys.fields.maximum_mag));

Use the :class:`.SeqDrawHexapolarRayTraceOptions` class to create a hexapolar
pattern with 10 rings and 8 rays per ring in paraxial ray-tracing mode for
only the on-axis field:

.. jupyter-execute::

    seq_sys.draw(
        rays=zmx.SeqDrawHexapolarRayTraceOptions(
            num_rings=10, rays_per_ring=8,
            field=seq_sys.fields[1],
            ray_trace_type="paraxial",
        )
    );

Use the :class:`.SeqDrawListRayTraceOptions` class to define implicit rays with
normalized pupil coordinates (``px`` and ``py``) for each field and color the
rays by field:

.. jupyter-execute::

    seq_sys.draw(
        rays=zmx.SeqDrawListRayTraceOptions(
            pupilxy=np.array([
                [0, 0],
                [0.5, 0],
                [0, 0.5],
                [-0.5, 0],
                [0, -0.5],
            ])
        ),
        ray_color_by="field",
        ray_cmap="cet_CET_CBTD1",
    );

Mark ray intercept points
~~~~~~~~~~~~~~~~~~~~~~~~~

By default, PyZemax draws ray paths as lines between ray start and end points.
To show ray intercept points on surfaces, set ``mark_ray_intercepts`` to ``True``
or ``"only"``. Set it to ``True`` to draw both ray paths and intercept points
or to ``"only"`` to draw only the intercept points.

.. jupyter-execute::

    seq_sys.draw(mark_ray_intercepts=True, rays=zmx.SeqDrawGridRayTraceOptions(field=seq_sys.fields[1]));

.. jupyter-execute::

    seq_sys.draw(
        mark_ray_intercepts="only",
        rays=zmx.SeqDrawHexapolarRayTraceOptions(num_rings=10),
        ray_color_by="field",
        ray_cmap="cet_isolum",
    );

Highlight mesh triangles
~~~~~~~~~~~~~~~~~~~~~~~~

To show the mesh triangles exported by the Shaded Model Triangle Export, set
``show_edges`` to ``True``. Set ``rays=None`` to show only the geometry without
ray paths.

.. jupyter-execute::

    seq_sys.draw(show_edges=True, rays=None);

Overlay custom rays
~~~~~~~~~~~~~~~~~~~

In addition to built-in ray-trace option classes, the ``rays`` parameter of the
:meth:`.SeqSystem.draw` method accepts precomputed ray paths in several formats.
The following example runs batch ray traces to the STOP surface for a random set
of rays and overlays those rays on the system layout:

.. jupyter-execute::

    seq_rand_ray_opt = zmx.SeqDrawRandomRayTraceOptions(num_rays=33, field=seq_sys.fields.maximum_y)
    px, py = seq_rand_ray_opt.generate_pupil_arrays()

    seq_rand_rays = seq_sys.tools.run_full_sequential_ray_path(
        end_surf=seq_sys.stop_surface,
        wave=seq_rand_ray_opt.wave, field=seq_rand_ray_opt.field,
        px=px, py=py, pupil=True,
    )

    seq_sys.draw(mark_ray_intercepts=True, rays=seq_rand_rays.data, surface_opacity=0.75);
