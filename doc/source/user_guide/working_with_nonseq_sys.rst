.. _working_with_nonseq_sys:

Work with non-sequential optical systems
========================================

This page explains patterns for working with the :class:`.NscSystem` class in Python.

Like any :class:`.OpticalSystem` class, a non-sequential system behaves like a native Python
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
Choose one of the following modes:

.. vale off

* ``"3d layout"``: Draws a 3D layout that shows objects and ray paths.
* ``"shaded model"``: Draws a shaded 3D layout that shows objects and ray paths.

.. vale on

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
