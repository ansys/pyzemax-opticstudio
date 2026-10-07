.. _installation:

Install PyZemax
===============

Install prerequisites
---------------------

Before you install PyZemax, install the following prerequisites:

- Python 3.10 through 3.14.
- Ansys Zemax OpticStudio with a license that supports the ZOS-API.

Install PyZemax in user mode
----------------------------

.. warning::

    PyZemax is in the early stages of development, so a release is not yet
    available. Follow these instructions when a release becomes available.

To install PyZemax in user mode, open a terminal (such as PowerShell or Command Prompt
on Windows) and perform the following steps.

1. Create a virtual environment. For example:

   .. code-block:: console

      python -m venv pyzemax-env

2. Activate the virtual environment:

   .. code-block:: console

      pyzemax-env\Scripts\activate.bat

.. vale off

3. Install PyZemax with all optional dependency groups:

   .. code-block:: console

      pip install ansys-zemax-opticstudio[all]

   This command installs the core dependencies and the graphics, Jupyter, and
   scientific optional dependency groups.

   To install only the core dependencies, for example in a limited environment, run:

   .. code-block:: console

      pip install ansys-zemax-opticstudio

.. vale on

Install PyZemax in developer mode
---------------------------------

1. Clone the repository:

    .. tab-set::

        .. tab-item:: SSH

            .. code:: bash

                git clone git@github.com:ansys/pyzemax-opticstudio.git

        .. tab-item:: HTTPS

            .. code:: bash

                git clone https://github.com/ansys/pyzemax-opticstudio.git

2. Create a virtual environment in the project root:

    .. code-block:: console

        python -m venv .venv

3. Activate the virtual environment:

    .. code-block:: console

        .venv\Scripts\activate.bat

4. Install PyZemax in editable mode:

    .. code-block:: console

        pip install -e .

    This command installs PyZemax and its core dependencies in editable mode.
    When you change the local source code, you can use the changes without
    reinstalling the package.

    To also install the testing, documentation, and development dependency groups,
    run:

    .. code-block:: console

        pip install -e ".[all-dev]"
