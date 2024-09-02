.. _installation:

Installation
============

Pre-requisites
--------------

In order to use PyZOS, you will need to have the following installed on your local machine:

- a minimum Python version of 3.10
- Ansys Zemax OpticStudio with a license that supports ZOS-API usage

Release version
---------------

.. warning::

    As PyZOS is in the early stages of development, there is no release version available to
    install yet. The details in this section indicate what the end-user will need to do once a release
    version is made available.

1. Create a suitable virtual environment, e.g.::

    python -m venv pyzos-env

2. Activate this environment::

    pyzos-env\Scripts\activate.bat

3. Install PyZOS::

    pip install ansys-zos-com


From source (development version)
---------------------------------

1. Clone the repository:

    .. tab-set::

        .. tab-item:: SSH

            .. code:: bash

                git clone git@github.com:ansys-internal/pyzos-com.git

        .. tab-item:: HTTPS

            .. code:: bash

                git clone https://github.com/ansys-internal/pyzos-com.git

2. Install the dependency management package ``poetry``::

    pipx install poetry

3. Run the command::

    poetry install

   in the root of your local copy of the repository. This will use the ``poetry.lock``
   file to first install all the dependencies of PyZOS in a new virtual environment,
   then the package itself will be installed in editable mode (meaning if you make
   changes to your local source code, then these will automatically be used without
   needing to re-install the package).
