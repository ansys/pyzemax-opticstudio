.. _launching:

Launching PyZemax
=================

Importing and auto-configuring
------------------------------

The first step is to import the package in the standard Pythonic way. It is also recommended
to call :func:`.auto_configure` immediately after importing, as this will set-up some logging
defaults and other environment settings. See the function definition for details on how these
options can be overridden.

.. jupyter-execute::

    import ansys.zemax.opticstudio as zmx
    # Set-up logging (defaults to level: INFO) and other environment settings
    zmx.auto_configure()

Launching
---------

Standalone mode
~~~~~~~~~~~~~~~

To connect to the ZOS-API and launch a new AZOS application in standalone mode, simply call
the :func:`.launch_zos` function.

.. jupyter-execute::

    zos = zmx.launch_zos()

This will give you a :class:`.ZOS` instance, which acts as a wrapper around the underlying
application. To close the application, and disconnect from the API, you will need to call
:func:`.close_zos` once you are done with your tasks. Alternatively, the launch function
can be used as a context-manager:

.. code:: python

    with zmx.launch_zos() as zos:
        # Perform tasks...

    # application closed automatically here

.. note::

    You will be seeing extensive recommended use of context-managers throughout this documentation,
    as PyZemax provides many methods and functions which use this automatic resource management pattern.

Interactive mode
~~~~~~~~~~~~~~~~

To connect to the ZOS-API and link to an AZOS application which is already running, simply
call the :func:`.link_zos` function after putting the application in interactive mode.

.. code:: python

    zos = zmx.link_zos()

Again, you can use a context-manager here:

.. code:: python

    # Or, again, can use context-manager:
    with zmx.link_zos() as zos:
        # Perform tasks...

    # connection to application closed here

In any case, you will also get a :class:`.ZOS` instance from this function call - so the only difference
between the two modes is in the function used to launch / link the application.

Loading a lens system file
--------------------------

To load a file you can use the :meth:`.ZOS.load` method, or :meth:`.ZOS.load_sample` to load a file
from the Samples folder. By default, these will load the file into the primary optical system, as
given by :attr:`.ZOS.primary_system`, but you can load into any open optical system if you are working
with multiple system instances.

.. jupyter-execute::

    # Load the Cooke Triplet sample file
    zos.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

    opsys = zos.primary_system

We can get a simple text representation of all the surface data by simply printing the system:

.. jupyter-execute::

    opsys.print()

Or, a table of all the Standard surface data via:

.. jupyter-execute::

    opsys.tabulate();
