.. _using_pyzos:

User guide
==========

This section explains how to analyze and visualize optical systems with PyZemax.

Unless a page specifies otherwise, its code snippets use the following import
aliases:

.. code:: python

    import ansys.zemax.opticstudio as zmx
    import matplotlib.pyplot as plt
    import numpy as np

    # Launch an OpticStudio application instance once and reuse it in the examples
    # on each page.
    zos = zmx.launch_zos()

.. grid:: 3

    .. grid-item-card:: Run analyses
        :padding: 2 2 2 2
        :link: running_analyses
        :link-type: doc

        Run analyses and extract results.

    .. grid-item-card:: Work with sequential systems
        :padding: 2 2 2 2
        :link: working_with_seq_sys
        :link-type: doc

        Work with sequential optical systems.

    .. grid-item-card:: Work with non-sequential systems
        :padding: 2 2 2 2
        :link: working_with_nonseq_sys
        :link-type: doc

        Work with non-sequential optical systems.

    .. grid-item-card:: Visualize optical systems
        :padding: 2 2 2 2
        :link: visualizing_optical_systems
        :link-type: doc

        Visualize optical systems and trace ray paths.

    .. grid-item-card:: Tracing rays
        :padding: 2 2 2 2
        :link: tracing_rays
        :link-type: doc

        Trace rays and filter structured ray data with NumPy.

    .. grid-item-card:: Physical optics propagation
        :padding: 2 2 2 2
        :link: physical_optics_propagation
        :link-type: doc

        Perform physical optics propagation analyses.

    .. grid-item-card:: Access the ZOS-API
        :padding: 2 2 2 2
        :link: accessing_zos_api
        :link-type: doc

        Use ZOS-API functionality that PyZemax does not yet wrap.

.. toctree::
    :maxdepth: 1
    :hidden:

    running_analyses
    working_with_seq_sys
    working_with_nonseq_sys
    visualizing_optical_systems
    tracing_rays
    physical_optics_propagation
    accessing_zos_api
