.. _visualize_multi_designs:

Visualizing multiple designs
----------------------------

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

PyZemax also provides functions for visualizing multiple designs in a grid layout. This is useful for comparing different design iterations or
configurations side by side. The :func:`.visualize.static_draw_design_files` and :func:`.visualize.draw_design_files` functions allow you to specify
<<<<<<< HEAD
a directory containing design files and automatically load and visualize each design in a grid layout. The ``static_draw_design_files`` function
creates a static image plot, while the ``draw_design_files`` function creates an interactive plot. Both functions let you specify a file pattern
=======
a directory containing design files - automatically loading and visualizing each design in a grid layout. The ``static_draw_design_files`` function
creates a static image plot, while the ``draw_design_files`` function creates an interactive plot. Both functions allow you to specify a file pattern
>>>>>>> main
to match lens files within the given directory, the maximum number of designs to draw, the number of rows in the grid layout, and callback functions for
customizing titles and actions after each design loads.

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
            show_progress=False,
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
            show_progress=False,
        );

Via global search optimization
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The preceding functions are leveraged in the :meth:`.GlobalSearchDesignCandidatesViewer.compare_design_models` and
:meth:`.GlobalSearchDesignCandidatesViewer.compare_design_images` methods of the :class:`.GlobalSearchDesignCandidatesViewer` class,
which is returned by both :meth:`.OpticalSystem.global_search` and :func:`.view_global_search_design_candidates`. These provide
a convenient way to visualize and compare multiple designs generated during a global search optimization.

The following example demonstrates this for a phone camera lens design, starting from a parallel plates design form. First,
a global search is executed with the default settings, and then the top 4 generated candidates are visualized and compared using
the :meth:`.GlobalSearchDesignCandidatesViewer.compare_design_models` method. By default, the ``link_views`` argument is set to ``True``,
<<<<<<< HEAD
which links the camera views of all the design models together so they move in sync. Setting this to
``False`` allows for independent camera views for each design model.
=======
which links the camera views of all the design models together, allowing for synchronized rotation and zooming. Setting this to
``False`` enables independent camera views for each design model.
>>>>>>> main

.. jupyter-execute::
    :hide-code:
    :hide-output:

    zmx.env.use_dark_theme()

.. code:: python

    # Load the cell phone camera lens design form
    opsys = zos.load("CellPhoneStart.zmx")

    # Run a global search optimization for 10 minutes (note: in a real workflow you would
    # typically want to run for a much longer duration to generate better candidates)
    out_global = opsys.global_search(duration="10 min")

.. jupyter-execute::
    :hide-code:
    :hide-output:

    opsys = zos.load("source/_static/lenses/CellPhoneStart.zmx")
    opsys.convert_semi_diameters("floating")

.. jupyter-execute::
    :hide-code:

    out_global = opsys.global_search(duration="10 min", show_progress=False, show_designs_summary=False)
    designs_data = out_global.process(show_progress=False)

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::
        :hide-code:

        designs_data.tabulate();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::
        :hide-code:

        designs_data.tabulate();

.. jupyter-execute::

    # Visualize and compare the design models of the top 4 generated candidates
    out_global.compare_design_models(
        max_designs=4,
        # Note that keyword arguments are forwarded to the NscSystem.draw or SeqSystem.draw methods
        rays=zmx.SeqDrawXYFanRayTraceOptions(),
        ray_color_by="field",
        show_progress=False,
    );

Note that, by default, :meth:`.OpticalSystem.global_search` also produces a table summarizing the generated candidate designs.

The code below also demonstrates the use of the :meth:`.GlobalSearchDesignCandidatesViewer.compare_design_images` method,
which compares the static design images of the top 6 generated candidates.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        out_global.compare_design_images("cross-section", max_designs=6, show_progress=False);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        out_global.compare_design_images("cross-section", max_designs=6, show_progress=False);

.. jupyter-execute::
    :hide-code:
    :hide-output:

    for design_file in out_global.design_paths:
        if design_file.exists():
            design_file.unlink()
