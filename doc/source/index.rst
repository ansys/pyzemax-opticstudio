.. pyzemax documentation master file

.. title:: PyZemax Documentation

.. image:: _static/pyzos_logo_light.svg
   :align: center
   :class: only-dark

.. image:: _static/pyzos_logo_dark.svg
   :align: center
   :class: only-light


**Quick Links**:
`Installation <using/installation.html>`_ |
`Quick Reference <quickref.html>`_ |
`Source Code <https://github.com/ansys-internal/pyzemax-opticstudio>`_ |
`Issue Tracker <https://github.com/ansys-internal/pyzemax-opticstudio/issues>`_

PyZemax is an open source package wrapping the Ansys Zemax OpticStudio (AZOS) API (ZOS-API), enhancing
the API experience via more Pythonic workflows and interoperability with popular Python libraries.

Key features:

.. vale off

* **Easy to use**: Simple one-liner function calls to connect to AZOS. No more boilerplate. Intuitive design reflecting underlying API with Pythonic patterns.
* **Compact**: Minimize code duplication. Use well-tested features. Fewer user-code bugs.
* **Intuitive to code**: Extensive auto-complete and documentation. Integration with IPython for enhanced usage in, for example, Jupyter Notebooks. Typing support for static analysis.
* **Interoperability**: Results stored via `NumPy <https://numpy.org/>`_. Automated plots with `matplotlib <https://matplotlib.org/>`_ and `PyVista <https://docs.pyvista.org/>`_. Units support through `Pint <https://pint.readthedocs.io/en/stable/index.html>`_. Expand analysis via `SciPy <https://scipy.org/>`_.
* **Automated resource management**: Extensive context-manager methods. No need to worry about manually closing objects / resetting values.
* **Smart references**: Automatic maintenance of object references when inserting and removing editor rows. Enables more complicated workflows with no added user complexity.
* **Informative error handling**: Complete error messages. Built-in logging support.
* **Start off small**: Incredibly simple, self-contained examples. Launching AZOS, executing, then plotting an analysis requires only 3 lines of code.
* **then add complexity**: Expand scripts and user-programs as far as you need. Reliable features provided to facilitate greater workflow complexity, with minimal code changes.
* **Contribute via open source model**: Share useful workflows and scripts with the community. Identify, report, and fix issues freely.

.. vale on

.. grid:: 2

   .. grid-item-card:: Getting Started
      :padding: 2 2 2 2
      :link: using/index
      :link-type: doc

      Here is where you can learn how to use PyZemax. It contains an installation guide, tutorials
      for beginners, and an overview of the core features and design patterns used in PyZemax.

      :bdg-primary-line:`Install` :bdg-primary-line:`Tutorials` :bdg-primary-line:`Examples`

   .. grid-item-card:: Example Workflows
      :padding: 2 2 2 2
      :link: examples/index
      :link-type: doc

      A collection of example workflows and scripts which demonstrate how to use PyZemax to accomplish a variety of tasks.

      :bdg-primary-line:`Workflows` :bdg-primary-line:`Example Gallery`

   .. grid-item-card:: API Reference
      :padding: 2 2 2 2
      :link: api/index
      :link-type: doc

      The API reference contains detailed descriptions of the modules, objects, and functions
      defined in PyZemax.

      :bdg-primary-line:`Classes` :bdg-primary-line:`Functions` :bdg-primary-line:`Type Hints`

   .. grid-item-card:: Contribution Guide
      :padding: 2 2 2 2
      :link: contributing/index
      :link-type: doc

      Pages outlining guidelines for reporting bugs, and rules for contributing to PyZemax development.

      :bdg-primary-line:`Bug Reporting` :bdg-primary-line:`Tests` :bdg-primary-line:`Development`


.. toctree::
   :maxdepth: 1
   :hidden:

   using/index
   examples/index
   quickref
   api/index
   contributing/index
   changelog
