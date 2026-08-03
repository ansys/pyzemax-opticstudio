.. _launching:

Launching PyZemax
=================

Importing and auto-configuring
------------------------------

The first step is to import the package in the standard Pythonic way. It is also recommended
to call :func:`.auto_configure` immediately after importing, as this sets up some logging
defaults and other environment settings. See the function definition for details on how these
options can be overridden.

.. code:: python

    import ansys.zemax.opticstudio as zmx
    # Set-up logging (defaults to level: DETAIL) and other environment settings
    zmx.auto_configure()

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure(
        theme=None,
        pyvista_jupyter_backend="html"
    )

Launching
---------

Standalone mode
~~~~~~~~~~~~~~~

To connect to the ZOS-API and launch a new AZOS app in standalone mode, simply call
the :func:`.launch_zos` function.

.. jupyter-execute::

    zos = zmx.launch_zos()

This gives you a :class:`.ZOS` instance, which acts as a wrapper around the underlying
app. To close the app, and disconnect from the API, you need to call
:func:`.close_zos` once you are done with your tasks. Alternatively, the launch function
can be used as a context-manager:

.. code:: python

    with zmx.launch_zos() as zos:
        # Perform tasks...

    # app closed automatically here

.. note::

    There is extensive recommended use of context-managers throughout this documentation,
    as PyZemax provides many methods and functions which use this automatic resource management pattern.

Interactive mode
~~~~~~~~~~~~~~~~

To connect to the ZOS-API and link to an AZOS app which is already running, simply
call the :func:`.link_zos` function after putting the app in interactive mode.

.. code:: python

    zos = zmx.link_zos()

Again, you can use a context-manager here:

.. code:: python

    # Or, again, can use context-manager:
    with zmx.link_zos() as zos:
        # Perform tasks...

    # connection to app closed here

In any case, there is also a :class:`.ZOS` instance from this function call - so the only difference
between the two modes is in the function used to launch / link the app.

Loading a lens system file
--------------------------

To load a file you can use the :meth:`.ZOS.load` method, or :meth:`.ZOS.load_sample` to load a file
from the Samples folder. By default, these load the file into the primary optical system, as
given by :attr:`.ZOS.primary_system`, but you can load into any open optical system if you are working
with multiple system instances.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Load the Cooke Triplet sample file
        zos.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

        # Note: both Posix and Windows style paths can be used
        # zos.load_sample("Sequential\\Objectives\\Cooke 40 degree field.zmx")

        opsys = zos.primary_system

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # Load the Cooke Triplet sample file
        zos.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

        # Note: both Posix and Windows style paths can be used
        # zos.load_sample("Sequential\\Objectives\\Cooke 40 degree field.zmx")

        opsys = zos.primary_system

When using the :meth:`.ZOS.load` method, if an absolute path is not given, the path is treated as
relative to the current working directory (that is, where the Python kernel was launched from). If you are
interfacing with PyZemax using Jupyter Notebooks, the current working directory is the folder in which
the notebook file itself is located. This makes it easy to work with lens files which are stored in the same
folder as the notebook, or in sub-folders of that directory, as you can simply give a relative path to the file
when loading without needing to worry about the absolute paths.

By default, and if the logging level is set to DETAIL or lower, you see tables of the surface
data logged to the console when loading a file. In the preceding example, the Cooke Triplet system only
contains :class:`.Standard` surfaces, so only a single table is shown. If the system contained a mix
of surface types, then a separate table would be shown for each surface type. Tabulation of surface
data can also be performed manually by calling :meth:`.SeqSystem.tabulate` (or :meth:`.NscSystem.tabulate`
for non-sequential systems) on the system instance at any time.

.. hint::

    When using :meth:`.ZOS.load`, :meth:`.ZOS.load_sample`, or accessing the :attr:`.ZOS.primary_system`,
    the type-hint is a union of both :class:`.SeqSystem` and :class:`.NscSystem`, as the API does not know
    ahead of time what type of system is loaded. However, the actual returned type is one or the
    other.

    If you know a-priori what type of system you are working with, you can use either :meth:`.OpticalSystem.infer_as`,
    or one of the specific load methods: :meth:`.ZOS.load_seq_sample` or :meth:`.ZOS.load_nsc_sample`, to get a more
    specific type-hint. In the preceding case, it is known the Cooke Triplet system is a sequential system, so can use:

    .. jupyter-execute::

        opsys = zos.primary_system.infer_as("seq")

    to automatically inform the type-hint system that ``opsys`` is a :class:`.SeqSystem` instance.

A static image of the system layout can be generated by calling :meth:`.SeqSystem.static_draw` (or :meth:`.NscSystem.static_draw`
for non-sequential systems) on the system instance.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.static_draw(mode="cross-section", surf_line_thickness="thick", fletch_rays=True);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.static_draw(mode="cross-section", surf_line_thickness="thick", fletch_rays=True);

Or an interactive 3D visualization, via PyVista meshes, can be produced with :meth:`.SeqSystem.draw` (or :meth:`.NscSystem.draw`
for non-sequential systems):

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.draw();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.draw();

A simple text representation of all the surface data is available by printing the system. The built-in
:func:`print` function works for this purpose, but the print method of the system itself should generally be preferred as it uses rich
text formatting for easier readability. Most PyZemax objects, including optical systems, derive from a common base class,
:class:`.PrintableBase`, which provides a default implementation of the :meth:`.PrintableBase.print` method that is used for
this purpose. That method has an optional ``style`` argument, defaulting to ``rich``, which can be used to specify the print
style.

.. jupyter-execute::

    opsys.print()

Similarly, a simple report of the system explorer data / settings can be obtained via:

.. jupyter-execute::

    opsys.system_data.print()

Closing the connection
----------------------

To close the connection to the ZOS-API, and to close the app if it was launched in standalone mode,
simply call :meth:`.ZOS.close`, or :func:`.close_zos`:

.. jupyter-execute::

    zos.close()
