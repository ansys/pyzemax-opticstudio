.. _working_with_seq_sys:

Working with Sequential Optical Systems
=======================================

This page introduces the most useful day-to-day patterns for working with a
:class:`.SeqSystem` in a Pythonic way.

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

Container-style access and iteration
------------------------------------

Sequential systems support native container protocols directly:

* ``len(opsys)`` returns number of surfaces
* ``opsys[i]`` gets a surface by index
* ``opsys["alias"]`` gets a surface by alias (or comment)
* ``for surf in opsys`` iterates in LDE order
* ``reversed(opsys)`` iterates from IMAGE backwards
* ``max(opsys, key=func)`` finds surface with max value of ``func(surf)``

.. jupyter-execute::

    print("Number of surfaces:", len(opsys))

    opsys.front_surface.print()  # first surface after OBJECT
    opsys.stop_surface.print()
    opsys.last_surface.print()  # last surface before IMAGE

.. jupyter-execute::

    # Assign a user alias and access by that alias
    opsys[1].name = "front"
    print("Surface via alias:", opsys["front"].description)

    # Simple Pythonic iteration patterns
    with_material = [surf for surf in opsys if surf.has_material]
    print("Number of material surfaces:", len(with_material))
    print("Material data:")
    for surf in with_material:
        surf.material.get_data().print()

    print("First 3 surfaces in reverse order:")
    for surf in list(reversed(opsys))[:3]:
        print("  ", surf.description)

.. jupyter-execute::

    # Find surface with max thickness
    thickest = max(opsys, key=lambda s: s.thickness.value)
    print("Thickest surface:")
    thickest.print()

    # Find surface with max abs curvature
    most_curved = max(opsys, key=lambda s: abs(s.curv.value))
    print("Most curved surface:")
    most_curved.print()

    # Sort the surfaces by clear semi-diameter
    sorted_by_diameter = sorted(opsys, key=lambda s: s.clear_sdia.value)
    print(
        "Surface numbers in order of increasing clear semi-diameter:",
        [s.number for s in sorted_by_diameter],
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

    # Air-glass boundaries are often useful for coatings, etc.
    print("\nBoundary surface numbers:", [s.number for s in opsys.get_boundary_surfaces()])

Temporary parameter edits with automatic rollback
-------------------------------------------------

The :meth:`.OpticalSystem.temp_params` context manager is one of the most useful
tools for exploratory work. Any changed parameter values are restored on scope exit.

.. jupyter-execute::

    opsys.analyses.run_standard_spot()

    with opsys.temp_params():
        opsys.front_surface.radius = "80 mm"
        opsys.last_surface.thickness.value *= 1.2

        opsys.analyses.run_standard_spot()

Working with surface types
--------------------------

Surfaces can be converted between types with :meth:`.Surface.change_type`, and can
also be changed temporarily with :meth:`.Surface.temp_change_type`.

.. jupyter-execute::

    pv_plotter = opsys.front_surface.plot_sag(cmap="Blues_r",show=False)
    with opsys.front_surface.temp_change_type("EvenAspheric") as asph:
        # Aspheric-specific coefficients become available in this scope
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

Editing surface data and system structure
-----------------------------------------

For structural edits (append/insert/remove), using a temporary system copy keeps your
original system unchanged while you prototype changes.

.. jupyter-execute::

    with opsys.make_copy("Seq edit sandbox") as sandbox:
        n0 = len(sandbox)

        # Append a surface using kwargs
        new_surf = sandbox.append(radius="50 mm", thickness="2 mm", key="new_std")

        # Insert a surface at a specific index
        sandbox.insert(2, "CoordinateBreak", key="cb")

        # Remove by alias
        sandbox.remove("cb")

        print("Surface count before:", n0)
        print("Surface count after:", len(sandbox))
        print("New surface alias lookup:")
        sandbox["new_std"].print()
