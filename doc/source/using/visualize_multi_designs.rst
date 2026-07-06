.. _visualize_multi_designs:

Visualizing multiple designs
----------------------------

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure(
        plot_style=None,
        pyvista_theme=None,
        pyvista_jupyter_backend="html"
    )

    import matplotlib.pyplot as plt
    import numpy as np

    zos = zmx.launch_zos()

PyZemax also provides functions for visualizing multiple designs in a grid layout. This can be useful for comparing different design iterations or
configurations side by side. The :func:`.visualize.static_draw_design_files` and :func:`.visualize.draw_design_files` functions allow you to specify
a directory containing design files, and they will automatically load and visualize each design in a grid layout. The ``static_draw_design_files`` function
creates a static image plot, while the ``draw_design_files`` function creates an interactive plot. Both functions allow you to specify a file pattern
to match lens files within the given directory, the maximum number of designs to draw, the number of rows in the grid layout, and callback functions for
customizing titles and actions after each design is loaded.

As an example, the following code displays the static images of all the "Wide angle" type designs within the Samples/Sequential/Objectives directory:

.. jupyter-execute::

    objectives_dir = zos.samples_dir / "Sequential" / "Objectives"

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        zmx.visualize.static_draw_design_files(
            objectives_dir,
            "cross-section", # type of layout export to generate for each design drawing
            file_pattern="Wide angle*.zmx", # file pattern to match lens files within the given directory
            nrows=1,
            # By default, titler is set to a function which returns the design number and associated merit function value. Here we just
            # set it to None to use the title string of each design instead.
            titler=None,
        );

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        zmx.visualize.static_draw_design_files(
            objectives_dir,
            "cross-section", # type of layout export to generate for each design drawing
            file_pattern="Wide angle*.zmx", # file pattern to match lens files within the given directory
            nrows=1,
            # By default, titler is set to a function which returns the design number and associated merit function value. Here we just
            # set it to None to use the title string of each design instead.
            titler=None,
        );

And the code below can be used to display the interactive plots. Note that keyword arguments are forwarded to the :meth:`.NscSystem.draw` or
:meth:`.SeqSystem.draw` methods, so you can customize the ray trace and visualization options. The output is not rendered here, to avoid
overwhelming the page resources with multiple interactive plots.

.. code:: python

    zmx.visualize.draw_design_files(
        objectives_dir,
        file_pattern="Wide angle*.zmx", # file pattern to match lens files within the given directory
        nrows=1,
        link_views=False,
        ray_color_by="field",
    );

The ``draw_design_files`` function also has a ``link_views`` parameter, which defaults to ``True``. When enabled, this links the camera views of all subplots, so
that rotating or zooming in one subplot will apply the same transformation to all other subplots. This can be useful for comparing designs from the same viewpoint.
In this case we set ``link_views`` to ``False`` so that each subplot can be transformed independently, as each design here represents a fundamentally different
system topology.
