.. pyzemax documentation master file

.. title:: PyZemax documentation

.. image:: _static/pyzos_logo_light.svg
   :align: center
   :class: only-dark

.. image:: _static/pyzos_logo_dark.svg
   :align: center
   :class: only-light

**Quick links**:
`Installation <getting_started/installation.html>`_ |
`Quick reference <quickref.html>`_ |
`Source code <https://github.com/ansys/pyzemax-opticstudio>`_ |
`Issues <https://github.com/ansys/pyzemax-opticstudio/issues>`_

PyZemax wraps the Ansys Zemax OpticStudio (AZOS) API (ZOS-API) so that you can
use more Pythonic workflows and integrate with popular Python libraries.

Key features:

* **Easy to use:** Connect to AZOS with one-line function calls, follow Pythonic
   patterns, and avoid boilerplate code.
* **Compact:** Reduce code duplication, use well-tested features, and reduce bugs
   in your code.
* **Intuitive:** Use autocomplete, documentation, IPython integration for
   Jupyter Notebooks, and typing support for static analysis.
* **Interoperable:** Store results with `NumPy <https://numpy.org/>`_, create
   automated plots with `Matplotlib <https://matplotlib.org/>`_ and `PyVista
   <https://docs.pyvista.org/>`_, add unit support with `Pint
   <https://pint.readthedocs.io/en/stable/index.html>`_, and expand your analyses
   with `SciPy <https://scipy.org/>`_.
* **Automated resource management:** Use context managers to close objects and
   reset values automatically.
* **Smart references:** Insert and remove editor rows while PyZemax maintains
   object references for you.
* **Informative error handling:** Get complete error messages and built-in logging
   support.
* **Lightweight:** Use simple, self-contained examples to launch AZOS, run an
   analysis, and plot the results in three lines of code.
* **Scalable:** Expand your scripts and programs as your workflows become
   more complex, with minimal code changes.
* **Open source:** Share workflows and scripts with the community and identify,
   report, and fix issues.

.. grid:: 2

   .. grid-item-card:: Getting started
      :padding: 2 2 2 2
      :link: getting_started/index
      :link-type: doc

      Install PyZemax and launch an Ansys Zemax OpticStudio instance.

      :bdg-primary-line:`Install` :bdg-primary-line:`Launch`

   .. grid-item-card:: User guide
      :padding: 2 2 2 2
      :link: user_guide/index
      :link-type: doc

      Run analyses, work with sequential and non-sequential optical systems,
      visualize ray paths, and access ZOS-API functionality.

      :bdg-primary-line:`Analyses` :bdg-primary-line:`Optical systems` :bdg-primary-line:`ZOS-API`

   .. grid-item-card:: Example workflows
      :padding: 2 2 2 2
      :link: examples/index
      :link-type: doc

      Explore example workflows and scripts that show you how to use PyZemax for
      a variety of tasks.

      :bdg-primary-line:`Workflows` :bdg-primary-line:`Example gallery`

   .. grid-item-card:: Quick reference
      :padding: 2 2 2 2
      :link: quickref
      :link-type: doc

      Browse first-class analysis and tool wrappers with dedicated ``run_*`` executors.

      :bdg-primary-line:`Analyses` :bdg-primary-line:`Tools` :bdg-primary-line:`Executors`

   .. grid-item-card:: API reference
      :padding: 2 2 2 2
      :link: api/index
      :link-type: doc

      Use the API reference to find detailed descriptions of the modules, objects,
      and functions that PyZemax provides.

      :bdg-primary-line:`Classes` :bdg-primary-line:`Functions` :bdg-primary-line:`Type hints`

   .. grid-item-card:: Contribute
      :padding: 2 2 2 2
      :link: contributing/index
      :link-type: doc

      Learn how to report bugs and contribute to PyZemax development.

      :bdg-primary-line:`Bug reporting` :bdg-primary-line:`Tests` :bdg-primary-line:`Development`


.. toctree::
   :maxdepth: 1
   :hidden:

   getting_started/index
   user_guide/index
   examples/index
   quickref
   api/index
   contributing/index
   changelog
