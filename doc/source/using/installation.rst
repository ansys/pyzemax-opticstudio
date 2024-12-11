.. _installation:

Installation
============

Pre-requisites
--------------

In order to use PyZemax, you will need to have the following installed on your local machine:

- a minimum Python version of 3.10
- Ansys Zemax OpticStudio with a license that supports ZOS-API usage

Release version
---------------

.. warning::

    As PyZemax is in the early stages of development, there is no release version available to
    install yet. The details in this section indicate what the end-user will need to do once a release
    version is made available.

1. Create a suitable virtual environment, e.g.::

    python -m venv pyzemax-env

2. Activate this environment::

    pyzemax-env\Scripts\activate.bat

3. Install PyZemax::

    pip install ansys-zemax-opticstudio


From source (development version)
---------------------------------

1. Clone the repository:

    .. tab-set::

        .. tab-item:: SSH

            .. code:: bash

                git clone git@github.com:ansys-internal/pyzemax-opticstudio.git

        .. tab-item:: HTTPS

            .. code:: bash

                git clone https://github.com/ansys-internal/pyzemax-opticstudio.git

2. Install the dependency management package ``poetry``::

    pipx install poetry

3. Run the command::

    poetry install

   in the root of your local copy of the repository. This will use the ``poetry.lock``
   file to first install all the dependencies of PyZemax in a new virtual environment,
   then the package itself will be installed in editable mode (meaning if you make
   changes to your local source code, then these will automatically be used without
   needing to re-install the package).
