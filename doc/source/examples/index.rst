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

The scripts below are the primary example workflows collected in the repository:

.. toctree::
   :maxdepth: 1
   :glob:
   :hidden:

   gallery_examples/*

.. include:: gallery_examples/index.rst
