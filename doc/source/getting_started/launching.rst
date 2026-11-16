.. _launching:

Launch PyZemax
==============

Import and auto-configure
-------------------------

Import the package and call the :func:`.auto_configure` function to set logging defaults and
other environment settings. See the function definition for information about
overriding these options.

.. code:: python

    import ansys.zemax.opticstudio as zmx
    # Set up logging (default level: DETAIL) and other environment settings
    zmx.auto_configure()

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure(
        theme=None,
        pyvista_jupyter_backend="html"
    )

Launch
------

Standalone mode
~~~~~~~~~~~~~~~

To connect to the ZOS-API and launch a new Ansys Zemax OpticStudio application in standalone mode,
call the :func:`.launch_zos` function.

.. jupyter-execute::

    zos = zmx.launch_zos()

The function returns an instance of the :class:`.ZOS` class that wraps the application.
When you finish your tasks, call the :func:`.close_zos` function to close the application
and disconnect from the ZOS-API.

You can also use the launch function as a context manager:

.. code:: python

    with zmx.launch_zos() as zos:
        # Perform tasks...

    # The application closes automatically here.

.. note::

    This documentation recommends context managers because PyZemax provides
    methods and functions that manage resources automatically.

Interactive mode
~~~~~~~~~~~~~~~~

To connect to the ZOS-API and link to an existing Ansys Zemax OpticStudio application instance, put the
application in interactive mode and call the :func:`.link_zos` function.

.. code:: python

    zos = zmx.link_zos()

You can also use a context manager:

.. code:: python

    # Use a context manager.
    with zmx.link_zos() as zos:
        # Perform tasks...

    # The connection closes here.

The function returns an instance of the :class:`.ZOS` class in both modes. The only difference
is whether you launch a new application or link to an existing one.

.. hint::

    If you are using Ansys Zemax OpticStudio 27R1 or later, you can take advantage of the :meth:`.ZOS.lock_ui`
    and :meth:`.ZOS.unlock_ui` methods to control the user interface lock state. Unlocking the UI allows the
    user (or an automated agent) to interact with the application while it is running. Locking the UI then
    blocks user interaction, preventing any changes outside of the API connection.

    Here is the general pattern of usage:

    .. code:: python

        zos = zmx.link_zos()

        zos.unlock_ui()

        # Perform tasks while the UI is unlocked

        zos.lock_ui()

    Context manager support is also provided, with the :meth:`.ZOS.ui_unlocked` method, which may be useful for
    leveraging Python-based agentic AI workflows that require temporary unlocking of the UI:

    .. code:: python

        with zos.ui_unlocked():
            # Perform tasks while the UI is unlocked
            ...

        # The UI is locked automatically here.

Find sample files
-----------------

.. vale off

Use :meth:`.ZOS.find_samples` to search recursively through
:attr:`.ZOS.samples_dir` with a case-insensitive glob pattern. It yields
:class:`pathlib.Path` objects for files only, ranked by descending filename
similarity to the pattern. Equal scores are ordered by case-folded path.
Directory components can restrict the search to part of the samples tree.
If the pattern does not end in ``".zmx"`` (ignoring case), the helpers append
``"*.zmx"``, reusing any trailing wildcard. For example, ``"*gauss"`` and
``"*gauss*"`` both search for ``"*gauss*.zmx"``. Patterns that already end in
``".zmx"``, including exact filenames, stay unchanged.

.. vale on

.. code-block:: python

    matches = list(zos.find_samples("*gauss"))
    closest = zos.find_sample("*gauss")
    opsys = zos.load(closest)

The :meth:`.ZOS.find_sample` method returns the first matching path and raises
:class:`FileNotFoundError` if no file matches. The :meth:`.ZOS.find_samples`
method yields no paths when there are no matches. These helpers find both
sequential and non-sequential ``.zmx`` samples.

Load an optical system file
---------------------------

Use the :meth:`.ZOS.load` method to load a file from a path, or the
:meth:`.ZOS.load_sample` method to load a file from the ``Samples`` directory.
By default, both methods load the file into the primary optical system, available
through the :attr:`.ZOS.primary_system` parameter. If you work with multiple
system instances, you can load the file into any open optical system.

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

        # Or you can use find_sample if you don't know the exact filename
        # zos.load(zos.find_sample("cooke 40"))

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

        # Or you can use find_sample if you don't know the exact filename
        # zos.load(zos.find_sample("cooke 40"))

        opsys = zos.primary_system

When you use the :meth:`.ZOS.load` method without an absolute path, PyZemax
resolves the path relative to the current working directory, where the Python
kernel was launched. In a Jupyter Notebook, the current working directory is the
directory that contains the notebook file. You can therefore load files from the
notebook directory or a child directory by using a relative path.

By default, when you set the logging level to DETAIL or lower, PyZemax logs
surface-data tables to the console when you load a file. The Cooke Triplet system
in the preceding example contains only surfaces of the :class:`.Standard` class,
so PyZemax shows one table. If a system contains multiple surface types, PyZemax
shows a separate table for each type. You can also call the
:meth:`.SeqSystem.tabulate` method or the :meth:`.NscSystem.tabulate` method to
tabulate surface data manually.

.. hint::

    When you use the :meth:`.ZOS.load` method, the :meth:`.ZOS.load_sample` method,
    or the :attr:`.ZOS.primary_system` attribute, the type hint is a union of the
    :class:`.SeqSystem` class and the :class:`.NscSystem` class. The API cannot
    know in advance which type of system you load, but the returned object is one
    type or the other.

    If you know the system type in advance, use the :meth:`.OpticalSystem.infer_as`
    method or a specific load method, such as the :meth:`.ZOS.load_seq_sample`
    method or the :meth:`.ZOS.load_nsc_sample` method, to get a more specific type
    hint. Because the Cooke Triplet system in the preceding example is sequential,
    you can use the following command to inform the type-checker that ``opsys`` is
    an instance of the :class:`.SeqSystem` class:

    .. jupyter-execute::

        opsys = zos.primary_system.infer_as("seq")

Call the :meth:`.SeqSystem.static_draw` method to generate a static image of a sequential
system layout. For a non-sequential system, call the :meth:`.NscSystem.static_draw` method.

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

Call the :meth:`.SeqSystem.draw` method to create an interactive 3D visualization with
PyVista meshes. For a non-sequential system, call the :meth:`.NscSystem.draw` method.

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

Print the system to display a text representation of its surface data. Although
you can use the built-in :func:`print` function, the system's ``print``
method uses rich text formatting. Most PyZemax objects, including
optical systems, derive from the :class:`.PrintableBase` class, which provides the
:meth:`.PrintableBase.print` method. Use its optional ``style`` argument to
specify the print style. The default is ``rich``.

.. jupyter-execute::

    opsys.print()

Print a report of the system explorer data and settings with the
:meth:`.SystemData.print` method:

.. jupyter-execute::

    opsys.system_data.print()

Close the connection
--------------------

To close the ZOS-API connection and the application when you launched it in
standalone mode, call the :meth:`.ZOS.close` method or the :func:`.close_zos` function:

.. jupyter-execute::

    zos.close()
