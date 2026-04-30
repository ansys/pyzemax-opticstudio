.. _using_pyzos:

Getting Started
===============

On the pages below you will find details on how to get started with PyZemax.

Unless otherwise specified, where code snippets are included in the pages below, the following
import aliases are used:

.. code:: python

    import ansys.zemax.opticstudio as zmx
    import matplotlib.pyplot as plt
    import numpy as np

    # Each page will also typically need to launch an OpticStudio application instance, so
    # to avoid repetition this is the default pattern used in the examples:
    zos = zmx.launch_zos()

.. grid:: 3

    .. grid-item-card:: Installation
        :padding: 2 2 2 2
        :link: installation
        :link-type: doc

        Instructions to install PyZemax.

    .. grid-item-card:: Launching PyZemax
        :padding: 2 2 2 2
        :link: launching
        :link-type: doc

        Steps to launch PyZemax.

    .. grid-item-card:: Running Analyses
        :padding: 2 2 2 2
        :link: running_analyses
        :link-type: doc

        How to run analyses and extract results with PyZemax.

    .. grid-item-card:: Working with Sequential Systems
        :padding: 2 2 2 2
        :link: working_with_seq_sys
        :link-type: doc

        Tips and tricks for working effectively with sequential optical systems in PyZemax.

    .. grid-item-card:: Working with Non-Sequential Systems
        :padding: 2 2 2 2
        :link: working_with_nonseq_sys
        :link-type: doc

        Tips and tricks for working effectively with non-sequential optical systems in PyZemax.

    .. grid-item-card:: Visualizing Optical Systems
        :padding: 2 2 2 2
        :link: visualizing_optical_systems
        :link-type: doc

        How to visualize optical systems and ray paths using built-in PyZemax tools.

    .. grid-item-card:: Accessing the Underlying ZOS-API
        :padding: 2 2 2 2
        :link: accessing_zos_api
        :link-type: doc

        How to access the underlying ZOS-API when you need to use something that isn't yet wrapped by PyZemax.

.. toctree::
    :maxdepth: 1
    :hidden:

    installation
    launching
    running_analyses
    working_with_seq_sys
    working_with_nonseq_sys
    visualizing_optical_systems
    accessing_zos_api
