.. _visualize_multi_designs:

Visualize multiple designs
--------------------------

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

Use the :func:`.visualize.static_draw_design_files` and
:func:`.visualize.draw_design_files` functions to visualize multiple designs in
a grid. Specify a directory containing design files, a file pattern, the maximum
number of designs, the number of grid rows, and callback functions for customizing
titles and actions after PyZemax loads each design. The
``static_draw_design_files`` function creates a static image, and the
``draw_design_files`` function creates an interactive plot.

Compare design files
~~~~~~~~~~~~~~~~~~~~

The following example displays static images for designs whose filenames start
with ``Wide angle`` in the ``Samples/Sequential/Objectives`` directory:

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

Compare global search designs
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Use the :meth:`.GlobalSearchDesignCandidatesViewer.compare_design_models` and
:meth:`.GlobalSearchDesignCandidatesViewer.compare_design_images` methods of the
:class:`.GlobalSearchDesignCandidatesViewer` class to compare designs from a
global search. The :meth:`.OpticalSystem.global_search` method and the
:func:`.view_global_search_design_candidates` function both return this viewer.

The following example starts with a design for a phone camera lens from a parallel
plates design form. It runs a global search and then uses the
:meth:`.GlobalSearchDesignCandidatesViewer.compare_design_models` method to
compare the top four candidates. By default, the ``link_views`` parameter is
``True``, which synchronizes rotation and zooming across all design model views.
Set the ``link_views`` parameter to ``False`` to use independent camera views.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    zmx.env.use_dark_theme()

.. code:: python

    # Load the cell phone camera lens design form
    opsys = zos.load("CellPhoneStart.zmx")

    # Run a global search optimization for 10 minutes (A real workflow typically
    # uses a longer duration to generate better candidates.)
    out_global = opsys.global_search(duration="10 min")

.. jupyter-execute::
    :hide-code:
    :hide-output:

    opsys = zos.load("source/_static/lenses/CellPhoneStart.zmx")
    opsys.convert_semi_diameters("floating")

.. jupyter-execute::
    :hide-code:

    out_global = opsys.global_search(duration="0.1 min", show_progress=False, show_designs_summary=False)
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

By default, the :meth:`.OpticalSystem.global_search` method also produces a table
that summarizes the generated candidate designs.

The following example uses the
:meth:`.GlobalSearchDesignCandidatesViewer.compare_design_images` method to
compare static images of the top six candidates.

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
