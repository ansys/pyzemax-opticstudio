.. _working_with_seq_sys:

Work with sequential optical systems
====================================

This page explains patterns for working with the :class:`.SeqSystem` class in Python.

Like any :class:`.OpticalSystem` class, a sequential system behaves like a native Python
container. You can index, iterate, and filter it, use it as a context manager, and
use helper methods to edit and explore model data safely.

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

        opsys = zos.load_seq_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys = zos.load_seq_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

Draw the system layout
----------------------

See the :ref:`visualizing_optical_systems` page for examples and tips on
visualizing sequential and non-sequential systems with PyZemax tools and PyVista.

Static drawing
~~~~~~~~~~~~~~

Use the :meth:`.SeqSystem.static_draw` method to generate a fixed layout diagram.

.. tab-set::

    .. tab-item:: Cross-section

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="cross-section", surf_line_thickness="thick", fletch_rays=True);

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="cross-section", surf_line_thickness="thick", fletch_rays=True);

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

                opsys.static_draw(mode="shaded model", num_rays=5, ray_pattern="grid");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                opsys.static_draw(mode="shaded model", num_rays=5, ray_pattern="grid");

Interactive 3D model
~~~~~~~~~~~~~~~~~~~~

Use the :meth:`.SeqSystem.draw` method to generate an interactive 3D model of the sequential system.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.draw(ray_color_by="field");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.draw(ray_color_by="field");


Container-style access and iteration
------------------------------------

You can use the following native Python container operations with sequential systems:

.. vale off

* ``len(opsys)``: Returns the number of surfaces.
* ``opsys[i]``: Gets a surface by index.
* ``opsys["alias"]``: Gets a surface by alias or comment.
* ``for surf in opsys``: Iterates through surfaces in LDE order.
* ``reversed(opsys)``: Iterates backward from IMAGE.
* ``max(opsys, key=func)``: Finds the surface with the maximum ``func(surf)`` value.
* ``sorted(opsys, key=func)``: Sorts surfaces by their ``func(surf)`` values.

.. vale on

The following examples show these patterns. Indexing and iteration return full-featured
objects of the :class:`.Surface` class with all their properties and methods available.

.. jupyter-execute::

    print("Number of surfaces:", len(opsys))

    # Simple Pythonic iteration patterns

    with_material = [surf for surf in opsys if surf.has_material]
    print("Number of material surfaces:", len(with_material))

    print("Last 3 surfaces:")
    for surf in list(reversed(opsys))[:3]:
        print("  ", surf.description)

    # Assign a user alias ...
    opsys[1].name = "front"
    # ... and access by that alias
    opsys["front"].print()

    # Find surface with max thickness (excluding infinite thickness surfaces)
    thickest = max((s for s in opsys if not s.is_inf_thick), key=lambda s: s.thickness.value)
    print("\nThickest surface:", thickest.description)

    # Find surface with max abs curvature
    most_curved = max(opsys, key=lambda s: abs(s.curv.value))
    print("\nMost curved surface:", most_curved.description)

    # Sort the surfaces by clear semi-diameter
    sorted_by_diameter = sorted(opsys, key=lambda s: s.clear_sdia.value)
    print(
        "\nSurfaces in order of increasing clear semi-diameter:\n  - ",
        "\n  - ".join(s.description for s in sorted_by_diameter),
    )

Find and filter surfaces
------------------------

In addition to native Python filtering, the :class:`.SeqSystem` class provides convenience
helpers for common lookups.

.. jupyter-execute::

    # Get returns None rather than raising if key is invalid
    print("Get missing alias ->", opsys.get("does-not-exist"))

    # Find first matching surface using a predicate
    first_glass = opsys.find(lambda s: s.has_material)
    print("\nFirst surface with material:", first_glass.description)

    # Type-based helpers
    standard_surfs = list(opsys.filter_type("Standard"))
    print("\nNumber of Standard surfaces:", len(standard_surfs))

    first_standard = opsys.find_type("Standard")
    print("\nFirst Standard surface:", first_standard.description)

Edit parameters temporarily with automatic rollback
---------------------------------------------------

Use the :meth:`.OpticalSystem.temp_params` method as a context manager for exploratory work.
PyZemax restores changed parameter values when you exit the context.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Use temp_log_level to temporarily change the log level within a scope. Here you change it
        # to INFO (from the default DETAIL) to suppress some noise in the output.
        with zmx.temp_log_level("INFO"):
            opsys.analyses.run_standard_spot(field=1).plot();

        # Enter a scope for performing temporary parameter edits...
        with opsys.temp_params():
            opsys.front_surface.radius.value *= 0.99
            opsys.last_surface.thickness.value *= 1.005

            with zmx.temp_log_level("INFO"):
                opsys.analyses.run_standard_spot(field=1).plot();

        # ... which have been automatically rolled back on scope exit

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # Use temp_log_level to temporarily change the log level within a scope. Here you change it
        # to INFO (from the default DETAIL) to suppress some noise in the output.
        with zmx.temp_log_level("INFO"):
            opsys.analyses.run_standard_spot(field=1).plot();

        # Enter a scope for performing temporary parameter edits...
        with opsys.temp_params():
            opsys.front_surface.radius.value *= 0.99
            opsys.last_surface.thickness.value *= 1.005

            with zmx.temp_log_level("INFO"):
                opsys.analyses.run_standard_spot(field=1).plot();

        # ... which have been automatically rolled back on scope exit

Work with surface types
-----------------------

Use the :meth:`.Surface.change_type` method to convert a surface between types.
Use the :meth:`.Surface.temp_change_type` method to change a surface temporarily.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

.. vale off

    .. jupyter-execute::

        pv_plotter = opsys.front_surface.plot_sag(cmap="Blues_r",show=False)

        # Enter a temporary scope in which the front surface is changed to an Even Aspheric. The original
        # surface type and parameters will be automatically restored on scope exit.
        with opsys.front_surface.temp_change_type("EvenAspheric") as asph:
            # Aspheric-specific coefficients become available in this scope. (When using an
            # editor/IDE that supports type inference, you get autocompletion for these
            # properties within this block.)
            asph.a2 = 2e-4
            asph.a3 = 1e-6
            asph.a4 = -4e-9

            opsys.tabulate(strip_zero_columns=True)

            opsys.front_surface.plot_sag(plotter=pv_plotter, cmap="Reds_r")

.. vale on

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        pv_plotter = opsys.front_surface.plot_sag(cmap="Blues_r",show=False)

        # Enter a temporary scope in which the front surface is changed to an Even Aspheric. The original
        # surface type and parameters will be automatically restored on scope exit.
        with opsys.front_surface.temp_change_type("EvenAspheric") as asph:
            # Aspheric-specific coefficients become available in this scope. (When using an
            # editor/IDE that supports type inference, you get autocompletion for these
            # properties within this block.)
            asph.a2 = 2e-4
            asph.a3 = 1e-6
            asph.a4 = -4e-9

            opsys.tabulate(strip_zero_columns=True)

            opsys.front_surface.plot_sag(plotter=pv_plotter, cmap="Reds_r")

Edit system structure
---------------------

Use :meth:`.OpticalSystem.make_copy` to try structural changes without modifying
the original design. In a ``with`` block, the copy is an independent system that
you can edit, draw, and analyze. It closes automatically when the block ends,
including if an exception occurs.

For example, suppose you want to add a protective window in front of a camera
sensor. Model it as two flat surfaces enclosing 1 mm of N-BK7 glass, with a 2 mm
air gap between the rear face and IMAGE. Shorten the existing final air gap by
3 mm so that the original lenses and IMAGE stay at their original positions.

The :meth:`.SeqSystem.append` method adds a surface immediately before IMAGE by
default. Pass surface properties directly as keyword arguments; without an
explicit surface type, it creates a :class:`.Standard` surface. The ``key``
argument gives each surface an alias for later access.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.make_copy("Sensor cover glass trial") as trial:
            window_thickness = zmx.Quantity(1, "mm")
            sensor_gap = zmx.Quantity(2, "mm")
            trial.last_surface.thickness.value -= window_thickness + sensor_gap

            trial.append(
                key="window_front",
                comment="Cover glass front",
                material="N-BK7",
                thickness=window_thickness,
                clear_sdia="22 mm",
            )
            window_back = trial.append(
                key="window_back",
                comment="Cover glass back",
                thickness=sensor_gap,
                clear_sdia="22 mm",
            )

            # Optional: limit the clear opening to a 40 mm diameter.
            window_back.change_aperture_type("CircularAperture", max_radius="20 mm")

            trial.static_draw(
                "cross-section",
                surf_line_thickness="thick",
                title="Cooke objective with sensor cover glass",
            );

            with zmx.temp_log_level("INFO"):
                trial.analyses.run_standard_spot(field=1).plot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.make_copy("Sensor cover glass trial") as trial:
            window_thickness = zmx.Quantity(1, "mm")
            sensor_gap = zmx.Quantity(2, "mm")
            trial.last_surface.thickness.value -= window_thickness + sensor_gap

            trial.append(
                key="window_front",
                comment="Cover glass front",
                material="N-BK7",
                thickness=window_thickness,
                clear_sdia="22 mm",
            )
            window_back = trial.append(
                key="window_back",
                comment="Cover glass back",
                thickness=sensor_gap,
                clear_sdia="22 mm",
            )

            # Optional: limit the clear opening to a 40 mm diameter.
            window_back.change_aperture_type("CircularAperture", max_radius="20 mm")

            trial.static_draw(
                "cross-section",
                surf_line_thickness="thick",
                title="Cooke objective with sensor cover glass",
            );

            with zmx.temp_log_level("INFO"):
                trial.analyses.run_standard_spot(field=1).plot();

Each surface's ``thickness`` is the distance to the next surface, and its
``material`` fills that interval. Omitting ``material`` leaves air, so the first
new surface defines the glass thickness and the second defines the gap to IMAGE.
Both surfaces are flat because no curvature is specified.

Apertures are optional. The :meth:`.Surface.change_aperture_type` call adds a
circular opening to the rear face; omit it to leave that surface without an
explicit aperture.

The spot diagram shows the modified system at the original image plane. Adding
glass changes the optical path and shifts the focus, even though the mechanical
positions are unchanged; this example deliberately does not refocus. After the
block, ``opsys`` still contains the original Cooke objective without the window.

To add surfaces elsewhere, use :meth:`.SeqSystem.insert` with the surface number
to insert before, such as ``trial["window_front"].number``. Like ``append``, it
accepts surface properties as keyword arguments and returns the new surface.

Build systems declaratively with construction specifications
------------------------------------------------------------

Use the :meth:`.SeqSystem.construct` method to build optical systems from named
specifications. Instead of inserting surfaces one by one and tracking indices,
describe the system as a sequence of lens elements, gaps, and surfaces.

This approach has the following advantages over sequential ``insert`` calls:

.. vale off

* **Readability:** The code shows the system topology and resembles an optical
  prescription.
* **Element reuse:** You can parameterize and reuse multi-surface elements such as
  instances of the :class:`.SingletLensElement` class and the
  :class:`.DoubletLensElement` class across systems.
* **Automatic bookkeeping:** Gap semantics are explicit and local, and PyZemax
  places STOP and global reference surfaces automatically.
* **AI-friendly:** Automated code generation tools can reason about declarative
  specifications more easily than index-based operations.

.. vale on

Build a simple telephoto system
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The following example builds a telephoto system from scratch by using construction
specifications:

.. jupyter-execute::

    # Create a new empty sequential system
    tpsys = zos.make_new_system("seq", "Telephoto System")

    tpsys.aperture_type = "EntrancePupilDiameter"
    tpsys.aperture_value = "10 mm"

    # Build the system using declarative specs
    tpsys.construct(
        zmx.seqspecs.Gap("100 mm"),  # Object to front lens
        zmx.seqspecs.SingletLensElement(
            front=zmx.surfaces.StandardData(radius="50 mm", clear_sdia="12.5 mm"),
            back=zmx.surfaces.StandardData(radius="-50 mm", clear_sdia="12.5 mm"),
            material="N-BK7",
            center_thickness="5 mm",
            stop_surface="front",
        ),
        zmx.seqspecs.Gap("25 mm"),  # Gap between elements
        zmx.seqspecs.SingletLensElement(
            front=zmx.surfaces.StandardData(radius="100 mm", clear_sdia="8 mm"),
            back=zmx.surfaces.StandardData(radius="-100 mm", clear_sdia="8 mm"),
            material="N-SF11",
            center_thickness="8 mm",
        ),
        zmx.seqspecs.Gap("7.5 cm"),  # Back focal length
    );

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        tpsys.tabulate(strip_zero_columns=True)
        tpsys.draw();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        tpsys.tabulate(strip_zero_columns=True)
        tpsys.draw();

Add cemented doublet elements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Use the :class:`.DoubletLensElement` class to construct a multi-surface cemented
group as a single named unit:

.. jupyter-execute::

    # Create another system with a more complex lens group
    multi_element_sys = zos.make_new_system("seq", "multi_element_system")

    multi_element_sys.construct(
        zmx.seqspecs.Gap("50 mm"),  # Object distance
        zmx.seqspecs.DoubletLensElement(
            front=zmx.surfaces.StandardData(radius="100 mm", clear_sdia="10 mm", coating="AR"),
            middle=zmx.surfaces.StandardData(radius="50 mm", clear_sdia="10 mm"),
            back=zmx.surfaces.StandardData(radius="-100 mm", clear_sdia="10 mm", coating="AR"),
            materials="N-BK7",  # Can be a single material or a tuple for different materials
            thicknesses=("3 mm", "1.5 mm"),  # Front and middle thicknesses
            stop_surface="front",
        ),
        zmx.seqspecs.Gap("25 mm"),
        zmx.seqspecs.Gap("100 mm"),  # Image distance
    );

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        multi_element_sys.tabulate(strip_zero_columns=True);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        multi_element_sys.tabulate(strip_zero_columns=True);

Append and insert without clearing
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you want to preserve the existing system, use the :meth:`.SeqSystem.append_many`
method to add elements before the image surface, or the
:meth:`.SeqSystem.insert_many` method to insert elements at a specific location.
The following example uses the :class:`.FlatStopElement` class to add a STOP surface.

.. jupyter-execute::

    # Start with our telephoto system from earlier. Note that using construct() again will clear the system
    # and replace it with the new stack of elements.
    tpsys.construct(
        zmx.seqspecs.Gap("100 mm"),
        zmx.seqspecs.SingletLensElement(
            front=zmx.surfaces.StandardData(radius="50 mm", clear_sdia="12.5 mm"),
            back=zmx.surfaces.StandardData(radius="-50 mm", clear_sdia="12.5 mm"),
            material="N-BK7",
            center_thickness="5 mm",
        ),
        zmx.seqspecs.Gap("8 mm"),
        zmx.seqspecs.FlatStopElement(clear_sdia="12 mm", mech_sdia="12.5 mm"),
        zmx.seqspecs.Gap("100 mm"),
    )

    # Now append a corrective element before the image, this time using append_many() to add multiple elements
    # at once (similarly to construct(), but without clearing the system first - the new elements are appended
    # before the image surface).
    tpsys.append_many(
        zmx.seqspecs.Gap("25 mm"),
        zmx.seqspecs.SingletLensElement(
            front=zmx.surfaces.StandardData(radius="200 mm", clear_sdia="8 mm"),
            back=zmx.surfaces.StandardData(radius="-200 mm", clear_sdia="8 mm"),
            material="N-SK16",
            center_thickness="3 mm",
        ),
        zmx.seqspecs.Gap("75 mm"),
    )

    tpsys.fields.make_equal_area(3, "10 deg") # Make 3 fields with equal area over a 10 degree field of view
    tpsys.wavelengths.select_preset("FdC_Visible") # Select the FdC visible wavelength set

    tpsys.tools.run_quick_focus(); # Run a quick focus to set the image surface position

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        tpsys.tabulate(strip_zero_columns=True)
        tpsys.draw(ray_color_by="field", mark_ray_intercepts=True);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        tpsys.tabulate(strip_zero_columns=True)
        tpsys.draw(ray_color_by="field", mark_ray_intercepts=True);
