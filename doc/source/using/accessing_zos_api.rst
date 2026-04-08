.. _accessing_zos_api:

Accessing the Underlying ZOS-API
================================

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure()

    zos = zmx.launch_zos()

In most cases, accessing the raw .NET objects and interfaces exposed by the ZOS-API should not be necessary when using PyZemax - indeed, one
of the whole points of PyZemax is to provide a more "Pythonic" interface to OpticStudio which abstracts away the complexities of using the
underlying ZOS-API directly via Python. However, in the early stages of this project, there may be some functionality which is available in
the ZOS-API but has not yet been wrapped by PyZemax. In these cases, it is still possible to access the underlying ZOS-API objects and interfaces
directly from PyZemax - this section provides some guidance on how to do that.

.. hint::

    In general, any property, attribute or method (of any object in PyZemax) which is in ``PascalCase`` formatting, and is named in the style
    ``The<Thing>``, is likely to refer to an object / namespace from the underlying ZOS-API. All other members will stick to the typical Python
    naming conventions (``snake_case`` formatting, and names which are more "Pythonic" and less like the ZOS-API). This is not a hard-and-fast
    rule, but it is a good heuristic to determine whether something is a "raw" ZOS-API object or a more "Pythonic" wrapper provided by PyZemax.

.. warning::

    When accessing the underlying ZOS-API objects and interfaces directly, you are on your own - there are no guarantees of stability or support for
    these interfaces when accessed in this way, and you may encounter unexpected behavior if you are not careful. This is especially the case if you
    are modifying the state of the system, or the application itself, via the ZOS-API - doing so is likely to cause issues with the internal state
    management of PyZemax, which could lead to errors or crashes.

Helper Functions for Accessing ZOS-API Symbols
----------------------------------------------

Two helper functions are exposed in the ``zmx`` module namespace to help with accessing ZOS-API symbols directly:

* :func:`.get_zosapi_module` - get a reference to the ZOS-API module (when called with no arguments), or any sub-namespace within it.
* :func:`.get_zosapi_symbol` - get a reference to any interface or class exposed by the ZOS-API, by providing its full name as a string.

.. hint::

    Some Enums defined in the ZOS-API use "None" as a member name. This conflicts with the Python reserved keyword ``None``, making it tricky to
    work with these Enums sometimes when using the ZOS-API directly. The :func:`.get_zosapi_symbol` function can serve as a convenient way to access
    these Enum members, e.g.:

    .. jupyter-execute::

        # simply specify the full name of the symbol (excluding leading "ZOSAPI." which is implied):
        zmx.get_zosapi_symbol("Editors.SolveType.None")

Via the ZOS Object
------------------

.. jupyter-execute::

    zos.ZOSAPI

is equivalent to:

.. jupyter-execute::

    zmx.get_zosapi_module()

Get a reference to the ``IZOSAPI_Application`` object:

.. jupyter-execute::

    zos.TheApplication

Get a reference to the underlying ``IOpticalSystem`` object for primary system:

.. jupyter-execute::

    zos.TheSystem
    # Note that this is the same as:
    zos.primary_system.TheSystem

With access to those attributes, you can then access any other raw ZOS-API interface as normal. Please refer to the `ZOS-API documentation <https://developer.ansys.com/docs/zemax>`_ for
more details and examples of how to use the ZOS-API directly. See the :doc:`PyZemax API Reference <../api/index>` for full documentation of exposed ZOS-API attributes and interfaces.

.NET Helper Functions
---------------------

For parts of the ZOS-API which have not yet been wrapped by PyZemax, there may occasionally be methods which require passing in .NET objects or interfaces
as arguments. These will typically be ``IEnumerable`` collections of some kind, which can be a bit tricky to construct from Python. The :mod:`zmx.utilities.net`
sub-module provides some helper functions to make this easier. Primarily, the :func:`.make_dotnet_list` function should cover most of these cases - it can take
in a variable number of arguments, and will return a .NET List containing those items, which can then be passed into the ZOS-API method as needed. For example:

.. jupyter-execute::

    # Create a System.Collections.Generic.List[System.Int32] containing the integers 1, 2 and 3:
    zmx.utilities.net.make_dotnet_list(1, 2, 3)

.. jupyter-execute::

    # If not specified, like above, the inner type of the list will be inferred from the
    # types of the items passed in. However, dtype can be given explicitly if needed:
    zmx.utilities.net.make_dotnet_list(1, 2, 3, dtype=float)  # now a System.Collections.Generic.List[System.Double]
