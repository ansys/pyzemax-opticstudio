.. _working_with_seq_sys:

Working with Sequential Optical Systems
=======================================

This page introduces useful patterns for working with a :class:`.SeqSystem` in a Pythonic way.

Like any :class:`.OpticalSystem`, a sequential system behaves like a native Python
container: it supports indexing, iteration, filtering, context managers, and rich
helper methods for safely editing and exploring model data.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure()

    import numpy as np

    zos = zmx.launch_zos()

.. jupyter-execute::

    opsys = zos.load_seq_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

Drawing the system layout
-------------------------

See the :ref:`visualizing_optical_systems` page for in-depth examples and tips on visualizing both
sequential and non-sequential systems with built-in PyZemax tools via PyVista.

The :meth:`.SeqSystem.static_draw` method provides a quick way to generate a fixed layout diagram of the system. It accepts one of three modes:

* ``"cross-section"`` draws a side-on view of the system, showing surface Y profiles and ray paths, using the Cross-Section exporter
* ``"3d layout"`` draws a 3D layout of the system, showing surface shapes and ray paths, using the 3D Layout exporter
* ``"shaded model"`` draws a 3D layout of the system, showing surface shapes and ray paths, using the Shaded Model exporter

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

        opsys.front_surface.plot_sag(plotter=pv_plotter, cmap="Reds_r", show=False)

.. jupyter-execute::
    :hide-code:

    from IPython.display import display, IFrame
    from pathlib import Path

    out_html = Path("source/_static/pyvista/surf_sag_compare.html")
    out_html.parent.mkdir(parents=True, exist_ok=True)
    pv_plotter.export_html(str(out_html))

    display(IFrame(src="../_static/pyvista/surf_sag_compare.html", width="100%", height=600))

Editing system structure
------------------------

For structural edits (append/insert/remove), using a temporary system copy keeps your
original system unchanged while you prototype changes.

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

        sandbox.print()
        sandbox.static_draw(
            "3d layout",
            num_rays=65,
            camera_azim=0, camera_elev=0, camera_roll=0,
            title="Sandbox system with obscuration defect",
        )
