.. _working_with_nonseq_sys:

Working with non-sequential optical systems
===========================================

This page introduces useful patterns for working with a :class:`.NscSystem` in a Pythonic way.

Like any :class:`.OpticalSystem`, a non-sequential system behaves like a native Python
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

        opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")

Drawing the system layout
-------------------------

Static layout diagrams
~~~~~~~~~~~~~~~~~~~~~~

See the :ref:`visualizing_optical_systems` page for in-depth examples and tips on visualizing both
sequential and non-sequential systems with built-in PyZemax tools via PyVista.

The :meth:`.NscSystem.static_draw` method provides a quick way to generate a fixed layout diagram of the system. It accepts one of two modes:

* ``"3d layout"`` draws a 3D layout of the system, showing objects and ray paths, using the 3D Layout exporter
* ``"shaded model"`` draws a 3D layout of the system, showing objects and ray paths, using the Shaded Model exporter

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.static_draw(mode="3d layout", fletch_rays=True);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.static_draw(mode="3d layout", fletch_rays=True);
