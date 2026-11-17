.. _contribute:

Contribute
==========

Overall guidance on contributing to a PyAnsys library appears in the
`Contributing <https://dev.docs.pyansys.com/how-to/contributing.html>`_ topic
in the *PyAnsys Developer's Guide*. Ensure that you are thoroughly familiar
with this guide before attempting to contribute to PyZemax.

The following contribution information is specific to PyZemax.

Clone the repository
--------------------

To clone and install the latest PyZemax release in development mode, run these commands:

.. code:: bash

   git clone https://github.com/ansys/pyzemax-opticstudio.git
   cd pyzemax-opticstudio
   python -m venv .venv
   .venv\Scripts\activate
   pip install -e ".[all-dev]"

Adhere to code style
--------------------

PyZemax follows the PEP8 standard as outlined in
`PEP 8 <https://dev.docs.pyansys.com/coding-style/pep8.html>`_ in
the *PyAnsys Developer's Guide* and implements style checking using
`pre-commit <https://pre-commit.com/>`_.

To ensure your code meets minimum code styling standards, run these commands::

    pip install pre-commit
    pre-commit run --all-files

You can also install this as a pre-commit hook by running this command::

    pre-commit install

Submit a bug report
-------------------

If you encounter a bug in the code or documentation, create an issue on
the repository's `Issues <https://github.com/ansys/pyzemax-opticstudio/issues>`_
page.

Build the documentation
-----------------------

.. note::

   To build the documentation you need to install the dependencies specified in the
   `doc` group. These are automatically installed when you run::

      pip install -e ".[all-dev]"

Run the following commands:

.. code:: bash

    cd doc
    ./make.bat html

The build takes time because Jupyter Sphinx executes the documentation's code blocks.

When the build succeeds, the generated documentation is in the ``doc/_build/html`` directory. Open
the ``index.html`` file in this directory to view the documentation in a browser.

You can clean the documentation build by running this command:

.. code:: bash

    ./make.bat clean

Run tests
---------

PyZemax uses `pytest <https://docs.pytest.org/en/stable/>`_ for testing.

.. note::

   To run the tests you need to install the dependencies specified in the
   `tests` group. These are automatically installed when you run::

      pip install -e ".[all-dev]"

Run the full test suite with ``tox``. A ``tox.ini`` file in the root of the repository defines the
available environments and configuration options.

Run the default environment:

.. code:: bash

    tox -e py

This command creates a temporary virtual environment, install the package and dependencies, and
then runs all tests.

If you want a coverage report, run:

.. code:: bash

    tox -e coverage

The command generates coverage reports in the terminal, XML format in ``.cov/xml`` and HTML
format in ``.cov/html``.

``tox`` creates a virtual environment each time it runs, which can be slow. For
quick local checks during development, run:

.. code:: bash

    pytest tests

To test against a specific OpticStudio version, use the ``--zos-version`` option with ``pytest``. For example:

.. code:: bash

    pytest tests --zos-version="26R1.01"

Test Jupyter rendering
~~~~~~~~~~~~~~~~~~~~~

The sequential drawing tests use ``nbclient`` to execute notebooks in real Jupyter
kernels, using the same Python executable as the test runner. Install the
``jupyter`` and ``tests`` extras (both included in ``all-dev``), then run:

.. code:: powershell

    .\.venv\Scripts\python.exe -m pytest tests\seq\test_draw_jupyter.py -v

These tests require a licensed OpticStudio installation and honor ``--zos-version``.
They load the Double Gauss sequential sample and call ``draw`` with every supported
``jupyter_backend``, including the default ``None``. They check notebook display
payloads and reject rendering ``UserWarning`` warnings, including interactive-to-static fallbacks.
The ``"none"`` backend intentionally produces no notebook display and is rendered
off-screen to avoid opening a blocking native window. Each test closes its
plotters, OpticStudio connection, and kernel.

This covers kernel-side rendering and output generation, not browser-side
JavaScript execution or interactive controls.
