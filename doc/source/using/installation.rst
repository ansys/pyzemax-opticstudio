.. _installation:

Installation
============

Pre-requisites
--------------

In order to use PyZemax, install the following on your local machine:

- A Python version: ``>= 3.10``, ``< 3.15``
- Ansys Zemax OpticStudio with a license that supports ZOS-API usage

Release version
---------------

.. warning::

    As PyZemax is in the early stages of development, there is no release version available to
    install yet. The details in this section indicate what the end-user needs to do once a release
    version is made available.

First, open a terminal (for example, PowerShell or Command Prompt on Windows) and then run the following commands to
install the latest release version of PyZemax.

1. Create a suitable virtual environment, for example::

    python -m venv pyzemax-env

2. Activate this environment::

    pyzemax-env\Scripts\activate.bat

.. vale off

3. Install PyZemax, for the best experience include all optional dependencies via::

    pip install ansys-zemax-opticstudio[all]

   This will install the dependencies from the optional groups (graphics, jupyter, and scientific) in addition to the core
   dependencies of PyZemax, providing a complete installation with maximum functionality. In most cases this is recommended,
   however, if you want to install only the core dependencies (for example, in a limited environment), then run::

    pip install ansys-zemax-opticstudio

.. vale on

Development version
-------------------

1. Clone the repository:

    .. tab-set::

        .. tab-item:: SSH

            .. code:: bash

                git clone git@github.com:ansys-internal/pyzemax-opticstudio.git

        .. tab-item:: HTTPS

            .. code:: bash

                git clone https://github.com/ansys-internal/pyzemax-opticstudio.git

2. Create a virtual environment within the project root::

    python -m venv .venv

3. Activate this environment::

    .venv\Scripts\activate.bat

4. Install PyZemax in editable mode::

    pip install -e .

   This will install all the core dependencies of PyZemax and the package itself
   in editable mode (meaning if you make changes to your local source code,
   then these are automatically used without needing to re-install the package).

   To also install optional dependency groups including testing, documentation, and
   development, run::

    pip install -e ".[all-dev]"
