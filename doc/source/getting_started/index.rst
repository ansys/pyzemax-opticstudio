.. _using_pyzos:

Getting started
===============

This section explains how to install and launch PyZemax.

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

    .. grid-item-card:: Install PyZemax
        :padding: 2 2 2 2
        :link: installation
        :link-type: doc

        Install PyZemax.

    .. grid-item-card:: Launch PyZemax
        :padding: 2 2 2 2
        :link: launching
        :link-type: doc

        Launch PyZemax.

.. toctree::
    :maxdepth: 1
    :hidden:

    installation
    launching
