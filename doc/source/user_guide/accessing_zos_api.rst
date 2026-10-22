.. _accessing_zos_api:

Access the ZOS-API
==================

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure()

    import matplotlib.pyplot as plt
    from rich import print

    zos = zmx.launch_zos()

You usually do not need to access the raw .NET objects and interfaces that the
ZOS-API exposes. PyZemax provides a Pythonic interface to OpticStudio and
abstracts the complexity of using the ZOS-API directly. However, PyZemax might
not yet wrap every ZOS-API feature. In that case, you can access the raw
ZOS-API objects and interfaces from PyZemax as described in this section.

.. hint::

    Look for properties, attributes, or methods with names such as ``The<Thing>``
    to identify objects or namespaces from the raw ZOS-API. Other PyZemax members
    generally use Python naming conventions. This guideline is a heuristic, not
    a strict rule.

.. warning::

    When you access raw ZOS-API objects and interfaces, PyZemax does not
    guarantee their stability or support. You might encounter unexpected
    behavior, especially if you modify the system or app through the ZOS-API.
    Such modifications can conflict with PyZemax state management and cause
    errors or crashes.

Access ZOS-API symbols
----------------------

The ``zmx`` module provides two helper functions for accessing ZOS-API symbols:

.. vale off

* :func:`.get_zosapi_module`: Get a reference to the ZOS-API module or one of its subnamespaces. Call this function without arguments to get the module itself.
* :func:`.get_zosapi_symbol`: Get a reference to a ZOS-API interface or class by providing its full name as a string.

.. vale on

.. hint::

    Some ZOS-API enums use ``None`` as a member name. Because ``None`` is a
    Python reserved keyword, access these members with the
    :func:`.get_zosapi_symbol` function. For example:

    .. jupyter-execute::

        # Specify the full name of the symbol. The leading "ZOSAPI." is implied.
        zmx.get_zosapi_symbol("Editors.SolveType.None")

Access the ZOS object
--------------------

.. jupyter-execute::

    zos.ZOSAPI

is equivalent to the following call:

.. jupyter-execute::

    zmx.get_zosapi_module()

Get a reference to the ``IZOSAPI_Application`` object:

.. jupyter-execute::

    zos.TheApplication

Get a reference to the ``IOpticalSystem`` object for the primary system:

.. jupyter-execute::

    zos.TheSystem
    # Note that this is the same as:
    zos.primary_system.TheSystem

After you obtain these attributes, access other raw ZOS-API interfaces as usual.
See the `ZOS-API documentation <https://developer.ansys.com/docs/zemax>`_ for
more information and examples. See the :doc:`PyZemax API reference
<../api/index>` for documentation of the ZOS-API attributes and interfaces that
PyZemax exposes.

Work with proxy surfaces and objects
------------------------------------

OpticStudio provides many sequential surface types and non-sequential object
types. PyZemax does not wrap all of them yet. When you load a file containing an
unwrapped type or add one with the :meth:`.OpticalSystem.append` or
:meth:`.OpticalSystem.insert` method, PyZemax creates a proxy object. Use the
:class:`.ProxySurface` class for unwrapped surfaces and the
:class:`.ProxyNscObject` class for unwrapped non-sequential objects.

These classes provide methods that let you access raw ZOS-API property values
even when PyZemax does not wrap those properties. For example, PyZemax
represents an unwrapped Q-Type Freeform surface with a :class:`.ProxySurface`
object when you load it, add it to a system, or change an existing surface type:

.. jupyter-execute::

    opsys = zos.primary_system

    qtff = opsys.insert(1, zmx.SurfaceType.QTypeFreeform)  # qtff will be a ProxySurface

    # The base Surface properties are accessible as usual because ProxySurface inherits from Surface:
    qtff.radius.print()
    qtff.thickness.print()

    # However, the Q-Type Freeform specific properties are not wrapped by PyZemax, so are
    # not accessible as Parameter objects like normal. Instead, access them by using
    # the raw ZOS-API property names...
    print(f"{qtff.name} Decenter X :", qtff.DecenterX)
    print(f"{qtff.name} Norm Radius :", qtff.NormRadius)

    # ... and can be set in the same way:
    qtff.MaxPolynomialPower = 4
    print(f"{qtff.name} Max Polynomial Power :", qtff.MaxPolynomialPower)
    print(f"{qtff.name} A10 :", qtff.GetAmn(1, 0))

    # All of the additional properties can be accessed too as a dictionary of property names and values via:
    print(f"{qtff.name} Proxy Data :", qtff.getdata().proxy_data)

    # The ProxySurface object can be printed too as usual for Surface objects, with any additional
    # properties of the raw surface included in the string in a Proxy Data entry:
    qtff.print()

The same approach applies to :class:`.ProxyNscObject` instances, which provide
access to the raw ZOS-API properties of the non-sequential objects they represent.

.. vale off

Use .NET helper functions
-------------------------

.. vale on

Some ZOS-API methods that PyZemax does not yet wrap require .NET objects or
interfaces as arguments. These arguments are often ``IEnumerable`` collections,
which can be difficult to create in Python. The :mod:`zmx.utilities.net`
submodule provides helper functions for creating them. In most cases, use the
:func:`.make_dotnet_list` function to create a .NET list from any number of
arguments and pass it to the ZOS-API method. For example:

.. jupyter-execute::

    # Create a System.Collections.Generic.List[System.Int32] containing the integers 1, 2 and 3:
    zmx.utilities.net.make_dotnet_list(1, 2, 3)

.. jupyter-execute::

    # If not specified, like above, the inner type of the list is inferred from the
    # types of the items passed in. However, dtype can be given explicitly if needed:
    zmx.utilities.net.make_dotnet_list(1, 2, 3, dtype=float)  # now a System.Collections.Generic.List[System.Double]

Run sequential tolerancing
--------------------------

The following example shows how to use raw ZOS-API interfaces within a PyZemax
workflow. It translates an improved version of the Example 14 ZOS-API script
that ships with OpticStudio:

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
