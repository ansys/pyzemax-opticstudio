.. _working_with_nonseq_sys:

Working with Non-Sequential Optical Systems
===========================================

This page introduces the most useful day-to-day patterns for working with a
:class:`.NscSystem` in a Pythonic way.

Like any :class:`.OpticalSystem`, a non-sequential system behaves like a native Python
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

    opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")

Drawing the system layout
-------------------------

Static Layout Diagrams
~~~~~~~~~~~~~~~~~~~~~~

The :meth:`.NscSystem.static_draw` method provides a quick way to generate a fixed layout diagram of the system. It accepts one of two modes:

* ``"3d layout"`` draws a 3D layout of the system, showing objects and ray paths, using the 3D Layout exporter
* ``"shaded model"`` draws a 3D layout of the system, showing objects and ray paths, using the Shaded Model exporter

.. jupyter-execute::

    opsys.static_draw(mode="3d layout");

.. jupyter-execute::

    opsys.static_draw(mode="shaded model", fletch_rays=True);

Interactive 3D Visualization
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The :meth:`.NscSystem.draw` method provides a more flexible and interactive way to visualize the system, by exporting the shaded model triangles
as PyVista meshes. This allows for interactive 3D visualization of the system layout, with options for ray tracing and coloring.

.. jupyter-execute::
    :hide-output:

    pl = opsys.draw(show=False)

.. jupyter-execute::
    :hide-code:

    from IPython.display import display, IFrame
    from pathlib import Path

    out_html = Path("source/_static/pyvista/nsc_sys_draw1.html")
    out_html.parent.mkdir(parents=True, exist_ok=True)
    pl.export_html(str(out_html))

    display(IFrame(src="../_static/pyvista/nsc_sys_draw1.html", width="100%", height=600))

By default this will run a ray trace automatically, using the number of layout rays defined for each source, and render these rays onto the
visualization. However, you can also specify custom ray trace options by creating an instance of :class:`.NscDrawRayTraceOptions` and passing
this to the ``rays`` argument of :meth:`.NscSystem.draw`. This allows you to specify a custom number of rays per source, as well as other ray
trace options such as polarization, splitting, scattering, and ray filters. One may also pass in a custom set of rays, via the ``rays`` argument,
by reading in data from a ZRD file using, for example, :meth:`.NscSystemTools.open_zrd_reader`. Finally, if you do not want to include any rays in
the visualization, simply set ``rays=False`` when calling :meth:`.NscSystem.draw`, and no ray trace will be performed or rendered.

.. jupyter-execute::
    :hide-output:

    pl = opsys.draw(
        rays=zmx.NscDrawRayTraceOptions(num_rays_per_source=5, enable_splitting=True),
        show_edges=True, # show the edges of the mesh triangles
        color_by="surface",
        cmap="Greys", # change the color map used for surface coloring
    )

.. jupyter-execute::
    :hide-code:

    from IPython.display import display, IFrame
    from pathlib import Path

    out_html = Path("source/_static/pyvista/nsc_sys_draw2.html")
    out_html.parent.mkdir(parents=True, exist_ok=True)
    pl.export_html(str(out_html))

    display(IFrame(src="../_static/pyvista/nsc_sys_draw2.html", width="100%", height=600))
