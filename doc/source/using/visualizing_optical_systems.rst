.. _visualizing_optical_systems:

Visualizing optical systems
===========================

PyZemax provides easy-to-use tools for visualizing both sequential and non-sequential optical systems, leveraging
the powerful PyVista library for interactive 3D visualization. Here you can find tips and examples for visualizing
system layouts, ray paths, and surface shapes using built-in methods that automatically export the necessary data
from Ansys Zemax OpticStudio.

.. grid:: 3

    .. grid-item-card:: Sequential Systems
        :padding: 2 2 2 2
        :link: visualize_seq_systems
        :link-type: doc

        Visualizing sequential optical systems with :meth:`.SeqSystem.draw`.

    .. grid-item-card:: Non-Sequential Systems
        :padding: 2 2 2 2
        :link: visualize_nsc_systems
        :link-type: doc

        Visualizing non-sequential optical systems with :meth:`.NscSystem.draw`.

    .. grid-item-card:: Comparing Designs
        :padding: 2 2 2 2
        :link: visualize_multi_designs
        :link-type: doc

        Draw multiple designs in a grid layout for easy comparison.

.. toctree::
    :maxdepth: 1
    :hidden:

    visualize_seq_systems
    visualize_nsc_systems
    visualize_multi_designs
