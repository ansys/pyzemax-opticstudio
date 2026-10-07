.. _visualizing_optical_systems:

Visualize optical systems
=========================

Use PyZemax and the PyVista library to visualize sequential and non-sequential
optical systems. This section shows how to visualize system layouts,
ray paths, and surface shapes with methods that export the required data from
Ansys Zemax OpticStudio.

.. grid:: 3

    .. grid-item-card:: Sequential systems
        :padding: 2 2 2 2
        :link: visualize_seq_systems
        :link-type: doc

        Visualize sequential optical systems with the :meth:`.SeqSystem.draw` method.

    .. grid-item-card:: Non-sequential systems
        :padding: 2 2 2 2
        :link: visualize_nsc_systems
        :link-type: doc

        Visualize non-sequential optical systems with the :meth:`.NscSystem.draw` method.

    .. grid-item-card:: Compare designs
        :padding: 2 2 2 2
        :link: visualize_multi_designs
        :link-type: doc

        Compare multiple designs in a grid layout.

.. toctree::
    :maxdepth: 1
    :hidden:

    visualize_seq_systems
    visualize_nsc_systems
    visualize_multi_designs
