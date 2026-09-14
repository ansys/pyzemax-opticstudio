.. _working_with_seq_sys:

Working with sequential optical systems
=======================================

This page introduces useful patterns for working with a :class:`.SeqSystem` in a Pythonic way.

Like any :class:`.OpticalSystem`, a sequential system behaves like a native Python
container: it supports indexing, iteration, filtering, context managers, and rich
helper methods for safely editing and exploring model data.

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

Drawing the system layout
-------------------------

Static layout diagrams
~~~~~~~~~~~~~~~~~~~~~~

See the :ref:`visualizing_optical_systems` page for in-depth examples and tips on visualizing both
sequential and non-sequential systems with built-in PyZemax tools via PyVista.

The :meth:`.SeqSystem.static_draw` method provides a quick way to generate a fixed layout diagram of the system. It accepts one of three modes:

* ``"cross-section"`` draws a side-on view of the system, showing surface Y profiles and ray paths, using the Cross-Section exporter
* ``"3d layout"`` draws a 3D layout of the system, showing surface shapes and ray paths, using the 3D Layout exporter
* ``"shaded model"`` draws a 3D layout of the system, showing surface shapes and ray paths, using the Shaded Model exporter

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

Container-style access and iteration
------------------------------------

Sequential systems support native container protocols directly:

* ``len(opsys)`` returns number of surfaces
* ``opsys[i]`` gets a surface by index
* ``opsys["alias"]`` gets a surface by alias (or comment)
* ``for surf in opsys`` iterates in LDE order
* ``reversed(opsys)`` iterates from IMAGE backwards
* ``max(opsys, key=func)`` finds surface with max value of ``func(surf)``
* ``sorted(opsys, key=func)`` sorts surfaces by value of ``func(surf)``

Some simple examples of these patterns are shown below. Note that the surfaces returned by indexing and iteration are full-featured :class:`.Surface` objects, with
all their properties and methods available.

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

Finding and filtering surfaces
------------------------------

Alongside native Python filtering, :class:`.SeqSystem` provides convenience helpers for common lookups.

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

Temporary parameter edits with automatic rollback
-------------------------------------------------

The :meth:`.OpticalSystem.temp_params` context manager is one of the most useful
tools for exploratory work. Any changed parameter values are restored on scope exit.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Use temp_log_level to temporarily change the log level within a scope. Here we change it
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

        # Use temp_log_level to temporarily change the log level within a scope. Here we change it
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

Working with surface types
--------------------------

Surfaces can be converted between types with :meth:`.Surface.change_type`, and can
also be changed temporarily with :meth:`.Surface.temp_change_type`.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        pv_plotter = opsys.front_surface.plot_sag(cmap="Blues_r",show=False)

        # Enter a temporary scope in which the front surface is changed to an Even Aspheric. The original
        # surface type and parameters will be automatically restored on scope exit.
        with opsys.front_surface.temp_change_type("EvenAspheric") as asph:
            # Aspheric-specific coefficients become available in this scope (i.e., when using an
            # editor / IDE which supports type inference, you will get autocompletion for these
            # properties within this block)
            asph.a2 = 2e-4
            asph.a3 = 1e-6
            asph.a4 = -4e-9

            opsys.tabulate(strip_zero_columns=True)

            opsys.front_surface.plot_sag(plotter=pv_plotter, cmap="Reds_r")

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
            # Aspheric-specific coefficients become available in this scope (i.e., when using an
            # editor / IDE which supports type inference, you will get autocompletion for these
            # properties within this block)
            asph.a2 = 2e-4
            asph.a3 = 1e-6
            asph.a4 = -4e-9

            opsys.tabulate(strip_zero_columns=True)

            opsys.front_surface.plot_sag(plotter=pv_plotter, cmap="Reds_r")

Editing system structure
------------------------

For structural edits (append/insert/remove), using a temporary system copy keeps your
original system unchanged while you prototype changes.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.make_copy("sandbox") as sandbox:
            # Insert a new surface modelling an offset obscuration placed
            # halfway between the STOP and last surface.
            sandbox.stop_surface.thickness.value *= 0.5
            sandbox.insert(
                sandbox.stop_surface.number + 1,
                key="obscuration",
                thickness=sandbox.stop_surface.thickness.value,
                clear_sdia=sandbox.stop_surface.clear_sdia.value,
            ).change_aperture_type("CircularObscuration", max_radius=0.5, decenter_y=2)

            sandbox.static_draw(
                "3d layout",
                num_rays=65,
                camera_azim=0, camera_elev=0, camera_roll=0,
                title="Sandbox system with obscuration defect",
            )

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.make_copy("sandbox") as sandbox:
            # Insert a new surface modelling an offset obscuration placed
            # halfway between the STOP and last surface.
            sandbox.stop_surface.thickness.value *= 0.5
            sandbox.insert(
                sandbox.stop_surface.number + 1,
                key="obscuration",
                thickness=sandbox.stop_surface.thickness.value,
                clear_sdia=sandbox.stop_surface.clear_sdia.value,
            ).change_aperture_type("CircularObscuration", max_radius=0.5, decenter_y=2)

            sandbox.static_draw(
                "3d layout",
                num_rays=65,
                camera_azim=0, camera_elev=0, camera_roll=0,
                title="Sandbox system with obscuration defect",
            )

Building systems declaratively with construction specs
------------------------------------------------------

The :meth:`.SeqSystem.construct` method provides a high-level, declarative way to build optical systems
from named specifications. Instead of manually inserting surfaces one-by-one and tracking indices,
you describe the system structure as a sequence of lens elements, gaps, and surfaces.

This approach has several advantages over sequential ``insert`` calls:

* **Readability**: the system topology is evident from the code, resembling an optical prescription
* **Element reuse**: multi-surface elements like :class:`.SingletLensElement` and :class:`.DoubletLensElement`
  can be parameterized and reused across systems
* **Automatic bookkeeping**: gap semantics are explicit and local; STOP and global reference surfaces are
  placed automatically
* **AI-friendly**: declarative specs are easier for automated code generation tools to reason about than index-based operations

Building a simple telephoto system
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Here is a complete example building a simple telephoto system from scratch using construction specs:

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

Adding cemented doublet elements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The :class:`.DoubletLensElement` spec lets you construct multi-surface cemented groups as single named units:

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

Appending and inserting without clearing
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you don't want to clear the existing system, use :meth:`.SeqSystem.append_many` to add elements before
<<<<<<< HEAD
the Image surface, or :meth:`.SeqSystem.insert_many` to insert at a specific location. This example also uses
the :class:`.FlatStopElement` spec to embed a STOP surface in the system.
=======
the Image surface, or :meth:`.SeqSystem.insert_many` to insert at a specific location. In the example below,
the :class:`.FlatStopElement` spec is also used to embed a STOP surface in the system.
>>>>>>> main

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
