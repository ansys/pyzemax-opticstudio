.. _accessing_zos_api:

Accessing the underlying ZOS-API
================================

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure()

    import matplotlib.pyplot as plt
    from rich import print

    zos = zmx.launch_zos()

In most cases, accessing the raw .NET objects and interfaces exposed by the ZOS-API should not be necessary when using PyZemax - indeed, one
of the whole points of PyZemax is to provide a more "Pythonic" interface to OpticStudio which abstracts away the complexities of using the
underlying ZOS-API directly via Python. However, in the early stages of this project, there may be some feature which is available in
the ZOS-API but has not yet been wrapped by PyZemax. In these cases, it is still possible to access the underlying ZOS-API objects and interfaces
directly from PyZemax - this section provides some guidance on how to do that.

.. hint::

    In general, any property, attribute, or method (of any object in PyZemax) which is in ``PascalCase`` formatting, and is named in the style
    ``The<Thing>``, is likely to refer to an object or namespace from the underlying ZOS-API. All other members stick to the typical Python
    naming conventions (``snake_case`` formatting, and names which are more "Pythonic" and less like the ZOS-API). This is not a hard-and-fast
    rule, but it is a good heuristic to determine whether something is a "raw" ZOS-API object or a more "Pythonic" wrapper provided by PyZemax.

.. warning::

    When accessing the underlying ZOS-API objects and interfaces directly, you are on your own - there are no guarantees of stability or support for
    these interfaces when accessed in this way, and you may encounter unexpected behavior if you are not careful. This is especially the case if you
    are modifying the state of the system, or the app itself, via the ZOS-API - doing so is likely to cause issues with the internal state
    management of PyZemax, which could lead to errors or crashes.

Helper functions for accessing ZOS-API symbols
----------------------------------------------

Two helper functions are exposed in the ``zmx`` module namespace to help with accessing ZOS-API symbols directly:

* :func:`.get_zosapi_module` - get a reference to the ZOS-API module (when called with no arguments), or any sub-namespace within it.
* :func:`.get_zosapi_symbol` - get a reference to any interface or class exposed by the ZOS-API, by providing its full name as a string.

.. hint::

    Some Enums defined in the ZOS-API use "None" as a member name. This conflicts with the Python reserved keyword ``None``, making it tricky to
    work with these Enums sometimes when using the ZOS-API directly. The :func:`.get_zosapi_symbol` function can serve as a convenient way to access
    these Enum members, for example:

    .. jupyter-execute::

        # simply specify the full name of the symbol (excluding leading "ZOSAPI." which is implied):
        zmx.get_zosapi_symbol("Editors.SolveType.None")

Via the ZOS object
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

Working with proxy surfaces and objects
---------------------------------------

OpticStudio provides a large number of sequential surfaces and non-sequential objects for a variety of different use cases. Wrapping all of these in a Pythonic way is a large task,
and so not all of these are implemented in the first versions of PyZemax. However, when loading a file containing such surfaces / objects (or when adding them to the system via
a :meth:`.OpticalSystem.append` or :meth:`.OpticalSystem.insert` method), PyZemax creates "proxy" objects for these surfaces / objects which are designed to make it easier to
work with these types. For surfaces the relevant class is :class:`.ProxySurface`, and for non-sequential objects the relevant class is :class:`.ProxyNscObject`.

These classes have special methods defined which allow you to access the values of the underlying ZOS-API properties for these surfaces / objects, even if those properties have not
yet been wrapped by PyZemax. For example, the Q-Type Freeform surface is one such surface which has not yet been wrapped by PyZemax, so is represented by a :class:`.ProxySurface`
object when loaded from a file / adding to a system / changing an existing surface type:

.. jupyter-execute::

    opsys = zos.primary_system

    qtff = opsys.insert(1, zmx.SurfaceType.QTypeFreeform)  # qtff will be a ProxySurface

    # The base Surface properties can be accessed as normal, as ProxySurface inherits from Surface:
    qtff.radius.print()
    qtff.thickness.print()

    # However, the Q-Type Freeform specific properties are not wrapped by PyZemax, so are
    # not accessible as Parameter objects like normal. Instead, these can be accessed using
    # the underlying ZOS-API property names...
    print(f"{qtff.name} Decenter X :", qtff.DecenterX)
    print(f"{qtff.name} Norm Radius :", qtff.NormRadius)

    # ... and can be set in the same way:
    qtff.MaxPolynomialPower = 4
    print(f"{qtff.name} Max Polynomial Power :", qtff.MaxPolynomialPower)
    print(f"{qtff.name} A10 :", qtff.GetAmn(1, 0))

    # All of the additional properties can be accessed too as a dictionary of property names and values via:
    print(f"{qtff.name} Proxy Data :", qtff.getdata().proxy_data)

    # The ProxySurface object can be printed too as usual for Surface objects, with any additional
    # properties of the underlying surface included in the string in a Proxy Data entry:
    qtff.print()

The preceding example applies equally to :class:`.ProxyNscObject` instances too, which have the same methods for accessing
the underlying ZOS-API properties of the non-sequential objects they represent.

.. vale off

.NET helper functions
---------------------

.. vale on

For parts of the ZOS-API which have not yet been wrapped by PyZemax, there may occasionally be methods which require passing in .NET objects or interfaces
as arguments. These are typically ``IEnumerable`` collections of some kind, which can be a bit tricky to construct from Python. The :mod:`zmx.utilities.net`
sub-module provides some helper functions to make this easier. Primarily, the :func:`.make_dotnet_list` function should cover most of these cases - it can take
in a variable number of arguments, and return a .NET List containing those items, which can then be passed into the ZOS-API method as needed. For example:

.. jupyter-execute::

    # Create a System.Collections.Generic.List[System.Int32] containing the integers 1, 2 and 3:
    zmx.utilities.net.make_dotnet_list(1, 2, 3)

.. jupyter-execute::

    # If not specified, like above, the inner type of the list is inferred from the
    # types of the items passed in. However, dtype can be given explicitly if needed:
    zmx.utilities.net.make_dotnet_list(1, 2, 3, dtype=float)  # now a System.Collections.Generic.List[System.Double]

.. vale off

Example: sequential tolerancing
-------------------------------

.. vale on

As a more concrete example of how to use the underlying ZOS-API interfaces directly, whilst still working within a PyZemax workflow, here is a translation of
(an improved version of) the Example 14 ZOS-API script shipped with OpticStudio:

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")

.. jupyter-execute::

    # Set up Tolerance Wizard and run it
    tWiz = opsys.TheSystem.TDE.SEQToleranceWizard

    # Specify surface tolerances
    tWiz.SurfaceRadius = 0.1
    tWiz.SurfaceThickness = 0.1
    tWiz.SurfaceDecenterX = 0.1
    tWiz.SurfaceDecenterY = 0.1
    tWiz.SurfaceTiltX = 0.2
    tWiz.SurfaceTiltY = 0.2
    # Specify element tolerances
    tWiz.ElementDecenterX = 0.1
    tWiz.ElementDecenterY = 0.1
    tWiz.ElementTiltXDegrees = 0.2
    tWiz.ElementTiltYDegrees = 0.2
    # Specify tolerances not to be used
    tWiz.IsSurfaceSandAIrregularityUsed = False
    tWiz.IsIndexUsed = False
    tWiz.IsIndexAbbePercentageUsed = False
    tWiz.OK()

    tolerance_dir = zos.samples_dir / "API" / "Python" / "e14_seq_tolerance"
    opsys.save(tolerance_dir / "Double Gauss.zmx")

    # Set up Tolerancing analysis and run it
    tol = opsys.tools.run(
        zmx.ToolType.Tolerancing,
        # Select Sensitivity mode
        SetupMode=zmx.get_zosapi_symbol("Tools.Tolerancing.SetupModes.Sensitivity"),
        # Select Criterion and related settings
        Criterion=zmx.get_zosapi_symbol("Tools.Tolerancing.Criterions.RMSSpotRadius"),
        CriterionSampling=3,
        CriterionComp=zmx.get_zosapi_symbol("Tools.Tolerancing.CriterionComps.OptimizeAll_DLS"),
        CriterionCycle=2,
        CriterionField=zmx.get_zosapi_symbol("Tools.Tolerancing.CriterionFields.UserDefined"),
        # Select number of MC runs and files to save
        NumberOfRuns=20,
        NumberToSave=20,
    )

.. code:: python

    # Load one of the generated Monte Carlo files as a new system
    with zos.load_new_system(tolerance_dir / "MC_T0001.zmx", name="MC1") as opsys_tol:
        # Plot the MTF of the nominal and toleranced systems side-by-side for comparison
        fig, (ax_nominal, ax_tol) = plt.subplots(1, 2, figsize=(10, 5), constrained_layout=True)

        fig.sca(ax_nominal)
        opsys.analyses.run_fft_mtf(max_freq=300).plot(
            fig=fig, cmap="cet_isolum", title="Nominal System", show=False
        )

        fig.sca(ax_tol)
        opsys_tol.analyses.run_fft_mtf(max_freq=300).plot(
            fig=fig, cmap="cet_isolum", title="Toleranced System - MC Run 1"
        )

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::
        :hide-code:

        # Load one of the generated Monte Carlo files as a new system
        with zos.load_new_system(tolerance_dir / "MC_T0001.zmx", name="MC1a") as opsys_tol:
            # Plot the MTF of the nominal and toleranced systems side-by-side for comparison
            fig, (ax_nominal, ax_tol) = plt.subplots(1, 2, figsize=(10, 5), constrained_layout=True)

            fig.sca(ax_nominal)
            opsys.analyses.run_fft_mtf(max_freq=300).plot(
                fig=fig, cmap="cet_isolum", title="Nominal System", show=False
            )

            fig.sca(ax_tol)
            opsys_tol.analyses.run_fft_mtf(max_freq=300).plot(
                fig=fig, cmap="cet_isolum", title="Toleranced System - MC Run 1"
            )

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::
        :hide-code:

        # Load one of the generated Monte Carlo files as a new system
        with zos.load_new_system(tolerance_dir / "MC_T0001.zmx", name="MC1b") as opsys_tol:
            # Plot the MTF of the nominal and toleranced systems side-by-side for comparison
            fig, (ax_nominal, ax_tol) = plt.subplots(1, 2, figsize=(10, 5), constrained_layout=True)

            fig.sca(ax_nominal)
            opsys.analyses.run_fft_mtf(max_freq=300).plot(
                fig=fig, cmap="cet_isolum", title="Nominal System", show=False
            )

            fig.sca(ax_tol)
            opsys_tol.analyses.run_fft_mtf(max_freq=300).plot(
                fig=fig, cmap="cet_isolum", title="Toleranced System - MC Run 1"
            )
