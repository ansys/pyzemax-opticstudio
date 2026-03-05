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
    # Set-up logging (defaults to level: DETAIL) and other environment settings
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

By default, and if the logging level is set to DETAIL or lower, you will see table(s) of the surface
data logged to the console when loading a file. In the above example, the Cooke Triplet system only
contains :class:`.Standard` surfaces, so only a single table is shown. If the system contained a mix
of surface types, then a separate table would be shown for each surface type. Tabulation of surface
data can also be performed manually by calling :meth:`.SeqSystem.tabulate` (or :meth:`.NscSystem.tabulate`
for non-sequential systems) on the system instance at any time.

.. hint::

    When using :meth:`.ZOS.load`, :meth:`.ZOS.load_sample`, or accessing the :attr:`.ZOS.primary_system`,
    the type-hint is a union of both :class:`.SeqSystem` and :class:`.NscSystem`, as the API does not know
    ahead of time what type of system will be loaded. However, the actual returned type will be one or the
    other.

    If you know a-priori what type of system you are working with, you can use either :meth:`.OpticalSystem.infer_as`,
    or one of the specific load methods: :meth:`.ZOS.load_seq_sample` or :meth:`.ZOS.load_nsc_sample`, to get a more
    specific type-hint. In the above case, we know the Cooke Triplet system is a sequential system, so can use:

    .. jupyter-execute::

        opsys = zos.primary_system.infer_as("seq")

    to automatically inform the type-hint system that ``opsys`` is a :class:`.SeqSystem` instance.

We can get a simple text representation of all the surface data by simply printing the system. Note that
one can use the built-in :func:`print` function to print the system, and it will use the system's custom
string representation, but the print method of the system itself should generally be preferred as it
uses rich text formatting for easier readability.

.. jupyter-execute::

    opsys.print()

Similarly, we can get a simple report of the system explorer data / settings via:

.. jupyter-execute::

    opsys.system_data.print()

Closing the connection
----------------------

To close the connection to the ZOS-API, and to close the application if it was launched in standalone mode,
simply call :meth:`.ZOS.close`, or :func:`.close_zos`:

.. jupyter-execute::

    zos.close()
