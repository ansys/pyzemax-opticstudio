.. _example_workflows:

Example workflows
=================

The examples collected on these pages are intended to demonstrate complete end-to-end workflows for accomplishing a variety of tasks with PyZemax. They are designed to
be as simple and self-contained as possible, while still demonstrating the key steps and features needed to accomplish the task at hand. They are not intended to be
comprehensive or exhaustive examples of everything that can be done with PyZemax - rather, they are meant to serve as starting points and inspiration for users to build
upon and modify as needed for their own specific use cases.

If you are new to PyZemax, or just want to get a quick overview of how to use it, the best place to start is the :doc:`Getting Started Guide <../using/index>` - it contains
step-by-step installation instructions, as well as tutorials for beginners. Once you have a good understanding of the basics, you can then explore the examples collected on
these pages to see how to accomplish specific tasks and workflows with PyZemax.

Unless otherwise specified, where code snippets are included in the pages below, the following import aliases are used:

.. code:: python

    import ansys.zemax.opticstudio as zmx
    import matplotlib.pyplot as plt
    import numpy as np

    # Each page will also typically need to launch an OpticStudio application instance, so
    # to avoid repetition this is the default pattern used in the examples:
    zos = zmx.launch_zos()

The scripts below are the primary example workflows collected in the repository. Each card links to the
source script so you can open the full example directly.

.. grid:: 3

    .. grid-item-card:: Cell phone global search
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/cell_phone_global_search.py
        :link-type: url

        Run a global search over a cell-phone lens form and inspect the generated design candidates.

    .. grid-item-card:: Cooke MTF
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/cooke_mtf.py
        :link-type: url

        Compute and plot the MTF of a Cooke triplet with a compact, end-to-end workflow.

    .. grid-item-card:: Diffractive grating
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/diffr_grating.py
        :link-type: url

        Model a diffractive grating and inspect the resulting optical behavior.

    .. grid-item-card:: Double Gauss parameter scan
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/double_gauss_param_scan.py
        :link-type: url

        Sweep system parameters for a Double Gauss lens and visualize the resulting trends.

    .. grid-item-card:: Houghton-Huygens PSF
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/houghton_huygens_psf.py
        :link-type: url

        Evaluate a Houghton-Huygens PSF calculation for a lens system.

    .. grid-item-card:: Single ray trace
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/single_ray_trace.py
        :link-type: url

        Trace a single ray through the optical layout and inspect the results.

    .. grid-item-card:: Simple NSC trace
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/simple_nsc_trace.py
        :link-type: url

        Run a non-sequential ray trace and inspect the propagated ray distribution.

    .. grid-item-card:: Surface sag visualization
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/surface_sag_pyvista.py
        :link-type: url

        Plot a surface sag map with a 3D interactive viewer.

    .. grid-item-card:: Tabulate system
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/tabulate_system.py
        :link-type: url

        Build a tabulated optical prescription for a sequential system.

    .. grid-item-card:: Visualize ghosts
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/visualize_ghosts.py
        :link-type: url

        Visualize ghost-image paths and inspect their geometry in a lens system.

    .. grid-item-card:: Wide-angle wavefronts
        :padding: 2 2 2 2
        :link: https://github.com/ansys/pyzemax-opticstudio/blob/main/examples/wide_angle_wavefronts.py
        :link-type: url

        Evaluate wavefront behavior for a wide-angle optical system.
