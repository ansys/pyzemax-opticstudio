.. _working_with_nonseq_sys:

Work with non-sequential optical systems
========================================

This page explains patterns for working with the :class:`.NscSystem` class in Python.

Like any :class:`.OpticalSystem` class, a non-sequential system behaves like a native Python
container. You can index, iterate, and filter it, use it as a context manager, and
use helper methods to edit and explore model data safely.

Unlike a sequential system, an NSC system has no prescribed surface encounter
order. Rays follow the geometry and can miss objects, revisit them, or split
into reflected and transmitted paths.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure(
        theme=None,
        pyvista_jupyter_backend="html"
    )

    import matplotlib.pyplot as plt
    import numpy as np

    zos = zmx.launch_zos()

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")

Draw the system layout
----------------------

See the :ref:`visualizing_optical_systems` page for examples and tips on
visualizing sequential and non-sequential systems with PyZemax tools and PyVista.

Use the :meth:`.NscSystem.static_draw` method to generate a fixed layout diagram.

Static drawing
~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: 3D layout

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="3d layout", surf_line_thickness="thickest");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="3d layout", surf_line_thickness="thickest");

    .. tab-item:: Shaded model

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="shaded model");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="shaded model");

Interactive 3D model
~~~~~~~~~~~~~~~~~~~~

Use the :meth:`.NscSystem.draw` method to inspect an interactive 3D model.
Color rays by source to distinguish the illumination paths. Layouts use the
sources' layout ray counts, not their analysis ray counts.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.draw(ray_color_by="source", show_ray_read_progress=False);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.draw(ray_color_by="source", show_ray_read_progress=False);

Access and classify objects
---------------------------

NSC object numbers are **1-based**: ``opsys[1]`` is the first object in the
Non-Sequential Component Editor. Iteration follows editor order, not ray
encounter order. Indexing and filtering return :class:`.NscObject` instances
with properties specific to their object type.

.. jupyter-execute::

    print("Objects:", len(opsys))
    print("Sources:", opsys.num_sources)
    print("Detectors:", opsys.num_detectors)

    for source in opsys.filter_sources():
        print(f"{source.description}: {source.power.value:~P}")

    lenses = list(opsys.filter_type("StandardLens"))
    print("Standard lenses:", len(lenses))

    sensor = opsys.find_type("DetectorRectangle")
    sensor.name = "image_sensor"
    print("Access by alias:", opsys["image_sensor"].description)
    print("Missing alias:", opsys.get("not_an_object"))

Use :meth:`.OpticalSystem.find` for a custom predicate, or native Python
filtering for a collection. The :meth:`.NscSystem.filter_sources` and
:meth:`.NscSystem.filter_detectors` methods work across source and detector
types, so you do not need to test individual object types.

.. jupyter-execute::

    first_material = opsys.find(lambda obj: obj.has_material)
    print("First object with material:", first_material.description if first_material else "None")

    detectors = list(opsys.filter_detectors())
    print("Detector aliases:", [detector.name for detector in detectors])

Build a small illumination bench
--------------------------------

The remaining examples use a simple model with a known power budget: a 1 W
point source illuminates a square detector 50 mm away. This makes changes in
beam shape and collected power easy to interpret.

Use :meth:`.ZOS.make_new_system` to create a separate system without replacing
the loaded sample. A new NSC system contains one :class:`.NullObject`; use it
as a coordinate frame. Add typed objects with :meth:`.NscSystem.append`,
passing positions, dimensions, and source settings directly.

.. jupyter-execute::

    bench = zos.make_new_system("nsc", "Illumination bench")
    frame = bench[1]
    frame.name = "bench_frame"
    frame.comment = "Bench coordinate frame"

    source = bench.append(
        "SourcePoint",
        key="source",
        power="1 W",
        cone_angle="20 deg",
        wave_number=1,
        num_layout_rays=25,
        num_analysis_rays=200000,
    )
    source.ref_object = frame

    screen = bench.append(
        "DetectorRectangle",
        key="screen",
        z="50 mm",
        x_half_width="20 mm",
        y_half_width="20 mm",
        num_x_pixels=64,
        num_y_pixels=64,
        material="ABSORB",
    )
    screen.ref_object = frame

The detector dimensions are **half-widths**, so this detector measures
40 mm by 40 mm. Its ``"ABSORB"`` material terminates rays at the screen rather
than allowing them to continue. ``wave_number=1`` selects the first system
wavelength; ``0`` samples the configured wavelength distribution.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        bench.tabulate(strip_zero_columns=True)
        bench.draw(
            ray_color_by="source",
            show_ray_read_progress=False,
            title="Point source and absorbing screen",
        );

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        bench.tabulate(strip_zero_columns=True)
        bench.draw(
            ray_color_by="source",
            show_ray_read_progress=False,
            title="Point source and absorbing screen",
        );

Work in local coordinate systems
--------------------------------

An object's ``x``, ``y``, ``z``, ``tx``, ``ty``, and ``tz`` parameters are local
to its :attr:`.NscObject.ref_object`. A reference of ``None`` uses the global
coordinate system. Reference objects must precede the objects that use them.

Both bench objects reference the same null object. Move or tilt that frame to
transform the whole assembly without changing its internal spacing. Use
:attr:`.Component.global_position` when you need coordinates in the global frame.

.. jupyter-execute::

    with bench.temp_params():
        frame.x = "5 mm"
        frame.ty = "5 deg"
        print("Screen local position:", screen.local_position)
        print("Screen global position:", screen.global_position)

    print("Restored frame position:", frame.local_position)

Assigning ``ref_object`` changes how the existing local coordinates are
interpreted; it does not automatically preserve the object's global position.
Here, the references were assigned while the frame was at the origin.

Trace rays and measure illumination
-----------------------------------

Layout rays show geometry. Analysis rays populate detectors. Use a small
``num_layout_rays`` for readable drawings and a larger ``num_analysis_rays``
for quantitative results.

The :meth:`.NscSystemTools.run_nsc_ray_trace` method clears detectors by default.
Keep this behavior for independent measurements; use ``clear_detectors=False``
only when you intend to accumulate results. Set ``ignore_err=False`` while
developing a model so tracing errors are not ignored.

.. jupyter-execute::

    trace = bench.tools.run_nsc_ray_trace(clear_detectors=True, ignore_err=False)
    pixel_flux = screen.extract_flux_data("flux")
    nominal_irradiance = screen.extract_flux_data("flux / area")
    nominal_power = pixel_flux.sum()
    captured_fraction = (nominal_power / source.power.value).to("").m

    print("Detector array shape:", pixel_flux.shape)
    print(f"Collected power: {nominal_power:.4f~P}")
    print(f"Fraction of source power: {captured_fraction:.1%}")

.. vale off

The :meth:`.DetectorObject.extract_flux_data` method returns a NumPy array
wrapped in a :class:`pint.Quantity`. Sum ``"flux"`` to obtain collected power;
``"flux / area"`` is irradiance, not power per pixel. Use ``.m`` to access
the numeric array and ``.units`` for its units.

.. vale on

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        screen.plot_flux_data(
            data_type="flux / area",
            title="Unobstructed illumination at the screen",
        );

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        screen.plot_flux_data(
            data_type="flux / area",
            title="Unobstructed illumination at the screen",
        );

The screen captures the entire source cone in this model, so collected power
should be close to 1 W. Pixel values remain noisy because the illumination is
sampled with random rays. Increase the analysis ray count, or reduce the pixel
count, when evaluating small changes.

You can override ray counts for one trace without editing the sources.
For example, ``num_rays_per_source={"source": 100000, "*": 0}`` traces only
the source with alias ``"source"``. For models with glass or scattering faces,
enable ``split_rays`` or ``scatter_rays`` as needed; splitting also enables
polarization calculations. These options require suitable material, coating,
and scattering settings on the model.

Scan source alignment with automatic rollback
---------------------------------------------

Use :meth:`.OpticalSystem.temp_params` for parameter-only experiments. The
following scan tilts the source relative to the fixed screen and measures the
fraction of emitted power that still lands on the detector.

.. jupyter-execute::

    tilts = np.linspace(-20, 20, 13)
    collected_percent = []

    with zmx.temp_log_level("WARNING"):
        with bench.temp_params():
            for tilt in tilts:
                source.ty = zmx.Quantity(tilt, "deg")
                bench.tools.run_nsc_ray_trace(
                    num_rays_per_source=100000,
                    clear_detectors=True,
                    ignore_err=False,
                )
                power = screen.extract_flux_data("flux").sum()
                collected_percent.append(100 * (power / source.power.value).to("").m)

    # Parameter rollback does not restore detector data. Re-trace the nominal model.
    bench.tools.run_nsc_ray_trace(clear_detectors=True, ignore_err=False);

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
        ax.plot(tilts, collected_percent, "o-")
        ax.set(
            xlabel="Source tilt about Y [deg]",
            ylabel="Collected source power [%]",
            title="Sensitivity to source pointing",
            ylim=(0, 105),
        )
        ax.grid(alpha=0.3)
        plt.show()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
        ax.plot(tilts, collected_percent, "o-")
        ax.set(
            xlabel="Source tilt about Y [deg]",
            ylabel="Collected source power [%]",
            title="Sensitivity to source pointing",
            ylim=(0, 105),
        )
        ax.grid(alpha=0.3)
        plt.show()

The source tilt and configured analysis ray count are unchanged after the scan.
Detector data, however, always describe the most recent trace, which is why the
example traces the restored model again.

Prototype a baffle on a temporary copy
--------------------------------------

For structural changes, use :meth:`.OpticalSystem.make_copy` rather than
parameter rollback. The copy has its own objects and detector data, and closes
automatically on leaving the ``with`` block.

Add an absorbing baffle halfway between the source and screen. A
:class:`.StopEllipticalObject` has an elliptical opening and a finite outer
extent. Equal X and Y semi-diameters make it circular. The outer radius here
exceeds the beam footprint, so rejected rays cannot pass around the edge.

.. jupyter-execute::

    with bench.make_copy("Baffle trial") as trial:
        baffle = trial.append(
            "StopElliptical",
            key="baffle",
            x="2 mm",
            z="25 mm",
            mech_sdia_x="25 mm",
            mech_sdia_y="25 mm",
            clear_sdia_x="5 mm",
            clear_sdia_y="5 mm",
            material="ABSORB",
        )
        baffle.ref_object = trial["bench_frame"]

        trial.tools.run_nsc_ray_trace(clear_detectors=True, ignore_err=False)
        trial_screen = trial["screen"].infer_as("DetectorRectangle")
        baffled_irradiance = trial_screen.extract_flux_data("flux / area")
        baffled_power = trial_screen.extract_flux_data("flux").sum()

    print(f"Unobstructed power: {nominal_power:.4f~P}")
    print(f"Power with baffle: {baffled_power:.4f~P}")

The baffle was appended **after** the detector in editor order, yet rays meet it
**before** the detector because its position is at ``z=25 mm``. Object order
still matters for references and overlapping geometry; it is not a ray path
specification.

Compare the two detector maps on the same color scale. The projected opening
is twice its physical size because the screen is twice as far from the source
as the baffle. Its 2 mm decenter therefore shifts the illuminated region by 4 mm.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        maps = (nominal_irradiance, baffled_irradiance)
        titles = ("Unobstructed", "Decentered baffle")
        fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
        vmax = max(data.m.max() for data in maps)
        for ax, data, title in zip(axes, maps, titles):
            image = ax.imshow(
                data.m, origin="lower", extent=(-20, 20, -20, 20),
                vmin=0, vmax=vmax, cmap="inferno",
            )
            ax.set(xlabel="X [mm]", ylabel="Y [mm]", title=title)
        fig.colorbar(image, ax=axes, label=f"Irradiance [{nominal_irradiance.units:~P}]")
        plt.show()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        maps = (nominal_irradiance, baffled_irradiance)
        titles = ("Unobstructed", "Decentered baffle")
        fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
        vmax = max(data.m.max() for data in maps)
        for ax, data, title in zip(axes, maps, titles):
            image = ax.imshow(
                data.m, origin="lower", extent=(-20, 20, -20, 20),
                vmin=0, vmax=vmax, cmap="inferno",
            )
            ax.set(xlabel="X [mm]", ylabel="Y [mm]", title=title)
        fig.colorbar(image, ax=axes, label=f"Irradiance [{nominal_irradiance.units:~P}]")
        plt.show()

The extracted arrays remain available after the trial closes. ``bench`` still
contains only the original frame, source, and screen.

Use :meth:`.NscSystem.insert` to place an object at a chosen editor number, or
:meth:`.OpticalSystem.remove` to remove one by alias, number, or object. Prefer
aliases and object references over hard-coded numbers when changing structure.

Inspect individual ray paths
----------------------------

Detector maps show where power arrives, not how it got there. Save a ray
database with ``run_nsc_ray_trace(rayfile=True)`` when you need to investigate
reflections, clipping, or unexpected illumination. The returned
:class:`.NscRayTraceZRDOutput` can read ray trees with
:meth:`.NscRayTraceZRDOutput.read_all_rays`.

A ``ray_filter`` such as ``f"H{screen.number}"`` selects saved ray trees that
hit that detector. It filters the saved rays, not the detector's accumulated
data. Derive object numbers from the current objects rather than keeping filter
strings across insertions or removals.

See :ref:`ref_simple_nsc_trace` for a complete ray-database workflow, and
:ref:`visualize_nsc_systems` for filtered ray overlays, explicit probe rays,
and ghost-path visualization.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    bench.close()
