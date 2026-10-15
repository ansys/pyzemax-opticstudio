.. _running_analyses:

Running analyses
================


.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure(
        theme=None,
        pyvista_jupyter_backend="html"
    )

    import matplotlib.pyplot as plt
    import numpy as np

    zos = zmx.launch_zos()

Once you have an app running and a system loaded, use the ``opsys.analyses``
interface to run analyses and extract results. The ``run_*`` methods open the
analysis, apply the settings you provide, run the analysis, extract the results,
and return a results object that provides access to the data and plotting
methods when available. Unspecified settings retain their default values.

The following examples use the Double Gauss sample system:

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 Degree Field.zmx")

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 Degree Field.zmx")

Run and plot analyses
---------------------

Each ``run_*`` method returns a results object derived from the
:class:`.AnalysisOutput` class. When available, call the object's plotting method
to visualize the results.

FFT-MTF
~~~~~~~

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.analyses.run_fft_mtf(sampling="256x256").plot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.analyses.run_fft_mtf(sampling="256x256").plot();

.. hint::

    To see the settings that PyZemax uses for an analysis, set the log level to
    ``DEBUG``. PyZemax then logs the settings for each analysis. For example:

    .. jupyter-execute::

        with zmx.temp_log_level("DEBUG"):  # set log level to DEBUG just for this block
            opsys.analyses.run_fft_mtf(sampling="128x128", field=opsys.fields.maximum_y, max_freq=300)

Lateral color
~~~~~~~~~~~~~

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.analyses.run_lateral_color(all_waves=True).plot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.analyses.run_lateral_color(all_waves=True).plot();

Field curvature and distortion
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

PyZemax samples trace colors from the colormap applied to the plot through the
optional ``cmap`` argument. If you omit this argument, PyZemax uses the configured
Matplotlib ``mpl.rcParams["image.cmap"]`` value. The colors follow the order of
the data series in the results. For example, you can use the ``isolum`` colormap
from the `Colorcet colormap collection <https://colorcet.holoviz.org/user_guide/Continuous.html>`_:

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.analyses.run_field_curvature_and_distortion().plot(cmap="cet_isolum");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.analyses.run_field_curvature_and_distortion().plot(cmap="cet_isolum");

Single ray trace
~~~~~~~~~~~~~~~~

Some analysis plotting methods accept optional arguments that customize the plot.
For example, the single ray trace analysis accepts a ``plot_type`` argument that
specifies the ray-trace attributes to plot on the x and y axes. This example uses
the z and y coordinates to plot the ray height over the optical axis.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.analyses.run_single_ray_trace(hx=0.4, hy=0.7, use_global=True).plot(plot_type=("z", "y"));

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.analyses.run_single_ray_trace(hx=0.4, hy=0.7, use_global=True).plot(plot_type=("z", "y"));

Wavefront map
~~~~~~~~~~~~~

You can pass PyZemax objects to some analysis settings. For example, pass a
:class:`.Field` object to specify the field for a wavefront map analysis. In this
example, the :attr:`.SystemFields.maximum_mag` property specifies the field with
the maximum magnitude in the system.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # The default wavelength is automatically set to the primary wavelength for this analysis
        opsys.analyses.run_wavefront_map(field=opsys.fields.maximum_mag).plot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # The default wavelength is automatically set to the primary wavelength for this analysis
        opsys.analyses.run_wavefront_map(field=opsys.fields.maximum_mag).plot();

Analysis output classes that store 2D data, such as wavefront maps, typically
provide a method for visualizing the data as an interactive 3D surface plot with
PyVista. These methods return the PyVista plotter object so that you can customize
the plot with PyVista.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.analyses.run_wavefront_map().pvplot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.analyses.run_wavefront_map().pvplot();

Huygens PSF
~~~~~~~~~~~

Automated plotting methods accept an optional ``fig`` argument that identifies an
existing Matplotlib figure. Use this argument to plot multiple analyses on
the same figure, add other data, and customize the figure layout and formatting.
The following example loops over all fields and plots the results of a Huygens PSF
analysis on a shared figure with multiple subplots.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Create a figure with a subplot for each field in the system. Note that you can use len(opsys.fields) here
        # as the underlying SystemFields class supports __len__ and __getitem__ for native iteration and indexing
        fig, axes = plt.subplots(nrows=1, ncols=len(opsys.fields), figsize=(18, 8))

        with zmx.temp_log_level("INFO"):  # avoid DETAIL level noise from multiple analysis executions
            for ax, field in zip(axes, opsys.fields):
                # Run the analysis for each field. Again, note that the field object is directly
                # accepted as an argument to this method.
                out = opsys.analyses.run_huygens_psf(field=field)

                fig.sca(ax)  # set the current axis to the subplot you want to plot on
                out.plot(fig=fig, cmap="cet_fire", show=False)
        fig.tight_layout()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # Create a figure with a subplot for each field in the system. Note that you can use len(opsys.fields) here
        # as the underlying SystemFields class supports __len__ and __getitem__ for native iteration and indexing
        fig, axes = plt.subplots(nrows=1, ncols=len(opsys.fields), figsize=(18, 8))

        with zmx.temp_log_level("INFO"):  # avoid DETAIL level noise from multiple analysis executions
            for ax, field in zip(axes, opsys.fields):
                # Run the analysis for each field. Again, note that the field object is directly
                # accepted as an argument to this method.
                out = opsys.analyses.run_huygens_psf(field=field)

                fig.sca(ax)  # set the current axis to the subplot you want to plot on
                out.plot(fig=fig, cmap="cet_fire", show=False)
        fig.tight_layout()

Seidel coefficients
~~~~~~~~~~~~~~~~~~~

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        out = opsys.analyses.run_seidel_coefficients()

        fig_s, _ = out.plot()  # default plot_type is "seidel"
        fig_s.set_size_inches(10, 8)

        fig_t, _ = out.plot(plot_type="transverse")
        fig_t.set_size_inches(10, 8)

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        out = opsys.analyses.run_seidel_coefficients()

        fig_s, _ = out.plot()  # default plot_type is "seidel"
        fig_s.set_size_inches(10, 8)

        fig_t, _ = out.plot(plot_type="transverse")
        fig_t.set_size_inches(10, 8)

Spot diagram
~~~~~~~~~~~~

Some analyses in the ZOS-API do not serialize their results, so you cannot
access the data directly. Where possible, PyZemax supplements these analyses
with additional tool executions and adds the extracted data to analysis output
objects. For example, the spot diagram analysis does not serialize ray data in
the ZOS-API, so PyZemax runs batch ray traces and exposes the data as attributes
on the results object. You can then plot the spot diagram or access the ray data
for custom plotting and analysis.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        out = opsys.analyses.run_standard_spot(pattern="hexapolar", ray_density=32)
        out.plot(cmap="cet_CET_R2", markersize=3);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        out = opsys.analyses.run_standard_spot(pattern="hexapolar", ray_density=32)
        out.plot(cmap="cet_CET_R2", markersize=3);

You can create a matrix spot diagram for each field and wavelength combination
by setting the ``split`` argument of the :meth:`.StandardSpotOutput.plot` method
to ``field + wave`` or ``wave + field``. This creates a subplot for each
combination. The default ``field`` value creates one subplot for each field and
plots all wavelengths for that field in the same subplot, using a different
color for each wavelength. The ``wave + field`` option uses the same subplots as
``field + wave`` but swaps their order: wavelength varies along rows and fields
vary along columns.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        out.plot(cmap="cet_CET_R2", markersize=3, split="field + wave");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        out.plot(cmap="cet_CET_R2", markersize=3, split="field + wave");

Image simulation
~~~~~~~~~~~~~~~~

.. jupyter-execute::
    :hide-code:
    :hide-output:

    zmx.env.use_dark_theme()

.. jupyter-execute::

    opsys.analyses.run_image_simulation(input_file="Chart_Speos.png").plot();

Access analysis results
-----------------------

In addition to built-in plotting methods, the results objects returned by
``run_*`` methods provide direct access to data through their attributes. The
available attributes depend on the analysis type and settings. PyZemax typically
stores numeric results as :class:`numpy.ndarray` objects for easy access and fast
manipulation. For analyses that store multiple data series, PyZemax uses a
`structured NumPy array <https://numpy.org/doc/stable/user/basics.rec.html>`_,
which provides access to each series through named fields.

.. vale off

For detailed information about the results for a specific analysis, including
available attributes and their structure, see the corresponding page in the API
reference (:mod:`ansys.zemax.opticstudio.results.outputs.analyses`).

.. vale on

.. note::

    PyZemax stores results with units through the `Pint
    <https://pint.readthedocs.io/en/stable/index.html>`_ library. PyZemax returns
    numeric values that represent physical quantities as `pint Quantity
    <https://pint.readthedocs.io/en/stable/api/base.html#pint.Quantity>`_ objects.
    The ``.m`` or ``.magnitude`` property returns the raw numeric data as a NumPy
    array, and the ``.units`` property specifies the physical units.

FFT-MTF
~~~~~~~

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Create an alias for the on-axis field for demonstration
        opsys.fields[1].name = "on-axis"

        out = opsys.analyses.run_fft_mtf(wave=opsys.primary_wavelength)

        # Any output class which stores structured array data exposes
        # a keys method for accessing the different data series by name
        print("Available entries in structured results data:", out.keys())

        # You can use the Field alias assigned earlier as a key to the output
        # class, such that the tangential and sagittal data arrays for this
        # field are returned, respectively
        onax_mtf_tan, onax_mtf_sag = out["on-axis"]

        # Or you can use Field objects themselves as keys,
        # resulting in the same data as above in this case
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields[1]]
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields.minimum_mag]

        # Now you can create plots with the retrieved data. Here
        # you plot the on-axis MTF averaged over tangential and sagittal against the spatial
        # frequency on a log-log scale. Note the use of .m on the data here, as these data are
        # stored as Pint Quantity array with units, and you use the magnitude for plotting.

        plt.loglog(out.x.m, 0.5 * (onax_mtf_tan.m + onax_mtf_sag.m))
        plt.xlabel(out.xlabel)
        plt.ylabel(out.ylabel)
        plt.title("On-axis MTF averaged over tangential and sagittal")
        plt.autoscale(tight=True)

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # Create an alias for the on-axis field for demonstration
        opsys.fields[1].name = "on-axis"

        out = opsys.analyses.run_fft_mtf(wave=opsys.primary_wavelength)

        # Any output class which stores structured array data exposes
        # a keys method for accessing the different data series by name
        print("Available entries in structured results data:", out.keys())

        # You can use the Field alias assigned earlier as a key to the output
        # class, such that the tangential and sagittal data arrays for this
        # field are returned, respectively
        onax_mtf_tan, onax_mtf_sag = out["on-axis"]

        # Or you can use Field objects themselves as keys,
        # resulting in the same data as above in this case
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields[1]]
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields.minimum_mag]

        # Now you can create plots with the retrieved data. Here
        # you plot the on-axis MTF averaged over tangential and sagittal against the spatial
        # frequency on a log-log scale. Note the use of .m on the data here, as these data are
        # stored as Pint Quantity array with units, and you use the magnitude for plotting.

        plt.loglog(out.x.m, 0.5 * (onax_mtf_tan.m + onax_mtf_sag.m))
        plt.xlabel(out.xlabel)
        plt.ylabel(out.ylabel)
        plt.title("On-axis MTF averaged over tangential and sagittal")
        plt.autoscale(tight=True)

.. jupyter-execute::

    # The full structured array data is also available as a single attribute here:
    out.y

Surface sag
~~~~~~~~~~~

Many analyses that return 2D data use a single NumPy array with appropriate units
instead of a structured NumPy array. For example, the surface sag analysis
returns a single 2D grid of sag values over the surface and stores it as an
attribute on the results object. These output classes also typically
provide ``grid`` or ``mesh`` properties that expose the x and y coordinates or
points used to calculate the 2D z data.

.. jupyter-execute::

    out = opsys.analyses.run_surface_sag(surf=opsys.front_surface)

    # Access the sag data as a pint.Quantity around the 2D NumPy array. Note that .z gives us the
    # array (wrapped as a Quantity as usual), while .z_masked gives us the same data but with any
    # NaN values masked as a NumPy MaskedArray, which can be more convenient for some operations.
    Z = out.z_masked

    # You can perform standard NumPy operations on this data.
    print(f"Average sag of {out.metadata.surf_info.name}:", Z.mean())

    # Access the mesh-grid of x, y coordinates over which the sag was calculated
    X, Y = out.grid

    # Use fast NumPy operations to easily find the minimum sag value and its location on the surface
    min_sag_index = np.unravel_index(np.argmin(Z.m), Z.shape)
    min_sag_value = Z[min_sag_index]
    print("Minimum sag value:", min_sag_value)
    print("Location of minimum sag (X, Y):", (X[min_sag_index], Y[min_sag_index]))

Single ray trace
~~~~~~~~~~~~~~~~

Sometimes an output class stores structured array data in a custom PyZemax class
instead of a plain :class:`numpy.ndarray`. This class derives from the structured
NumPy array and provides additional ways to access and manipulate the data while
retaining named-field access to each data series. For example, the single ray
trace analysis returns a :class:`.StructuredSingleRayTraceRayData` object with
additional methods for accessing and tabulating ray-trace data.

.. jupyter-execute::

    # Run a single ray trace on the maximum Y angle field
    out = opsys.analyses.run_single_ray_trace(field=opsys.fields.maximum_y)

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # The ray trace data is stored as a structured array, with each row representing a surface intersection
        # along the ray path and columns representing different ray attributes at each intersection. You
        # can produce a richly formatted table of this data with the tabulate method.
        out.real_ray_data.tabulate();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # The ray trace data is stored as a structured array, with each row representing a surface intersection
        # along the ray path and columns representing different ray attributes at each intersection. You
        # can produce a richly formatted table of this data with the tabulate method.
        out.real_ray_data.tabulate();

.. vale off

RMS wavefront spline construction
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Where appropriate, results objects provide methods for constructing
B-splines or grid interpolators. You can use these objects to evaluate results
within the original data range or compute derivatives. For example, the RMS vs.
Field analysis returns a structured array of RMS values for each field angle. You
can use SciPy to create a B-spline, represented by a
:class:`scipy.interpolate.BSpline` object, and evaluate it at a finer grid of
field angles to obtain a smooth curve.

.. vale on

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Run a RMS vs. Field analysis with default settings
        out = opsys.analyses.run_rms_field()

        x = out.x
        y = out[opsys.primary_wavelength]  # get RMS data for primary wavelength

        fig, (ax, ax_d) = plt.subplots(nrows=2, sharex=True, figsize=(8, 6))

        ax.plot(x.m, y.m, 'o', label="Data")  # using .m as x, y are Quantity objects

        # Define new x space (the field angles) with 10x as many points
        x_new = np.linspace(x.min(), x.max(), x.size * 10)

        # Construct the B-spline for data at the primary wavelength...
        y_spl = out.make_spline(opsys.primary_wavelength)

        # ... and evaluate the spline at these points
        y_new = y_spl(x_new.m)  # again using .m because x_new is also a Quantity

        ax.plot(x_new.m, y_new, '-', label="B-spline")
        ax.legend()
        ax.set_ylabel(out.ylabel)

        # Can also easily compute derivatives from spline
        dy_new = y_spl(x_new.m, nu=1)  # 1st derivative

        ax_d.plot(x_new.m, dy_new, '--', label="1st derivative")
        ax_d.legend()
        ax_d.set_ylabel(f"dRMS {out.metadata.data_type.capitalize()}/dField [Waves/deg]")
        ax_d.set_xlabel(out.xlabel)
        plt.autoscale(tight=True);

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # Run a RMS vs. Field analysis with default settings
        out = opsys.analyses.run_rms_field()

        x = out.x
        y = out[opsys.primary_wavelength]  # get RMS data for primary wavelength

        fig, (ax, ax_d) = plt.subplots(nrows=2, sharex=True, figsize=(8, 6))

        ax.plot(x.m, y.m, 'o', label="Data")  # using .m as x, y are Quantity objects

        # Define new x space (the field angles) with 10x as many points
        x_new = np.linspace(x.min(), x.max(), x.size * 10)

        # Construct the B-spline for data at the primary wavelength...
        y_spl = out.make_spline(opsys.primary_wavelength)

        # ... and evaluate the spline at these points
        y_new = y_spl(x_new.m)  # again using .m because x_new is also a Quantity

        ax.plot(x_new.m, y_new, '-', label="B-spline")
        ax.legend()
        ax.set_ylabel(out.ylabel)

        # Can also easily compute derivatives from spline
        dy_new = y_spl(x_new.m, nu=1)  # 1st derivative

        ax_d.plot(x_new.m, dy_new, '--', label="1st derivative")
        ax_d.legend()
        ax_d.set_ylabel(f"dRMS {out.metadata.data_type.capitalize()}/dField [Waves/deg]")
        ax_d.set_xlabel(out.xlabel)
        plt.autoscale(tight=True);

Manage analysis lifetimes with context managers
-----------------------------------------------

The ``run_*`` methods described in the preceding section let you run an analysis
and visualize its results in one step. To access the analysis object itself, use
the corresponding context manager. This approach is useful when you need deeper
access to analysis settings or want to run the same analysis multiple times
without reopening it.

PyZemax analysis classes support context managers. Open an analysis with a
``with`` statement, and PyZemax closes it when you exit the block. You can keep
the analysis open and run it multiple times with different settings without
manually closing it or leaving it open accidentally.

The following example opens an FFT-MTF analysis, configures its settings, runs it,
changes the settings, and runs it again without manual lifetime management.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_fft_mtf() as an:
            # The analysis is now open, and you can access it through the `an` variable.

            # You can set the analysis settings before running it. Here you set
            # the wavelength to be the primary wavelength, and the sampling to be 256x256.
            # The settings apply when you run the analysis and remain until you change them. Passing different
            # settings to the run method temporarily overrides the analysis object settings for that run.
            an.settings(wave=opsys.primary_wavelength, sampling="256x256")

            # (Aside: you can also set the settings directly on the analysis object because these are implemented
            #         as properties which proxy to the underlying settings, so the following lines have the same
            #         effect as the an.settings call above)
            # an.wave = opsys.primary_wavelength
            # an.sampling = "256x256"

            # Now you can run the analysis with these settings and extract the results.
            out = an.run()
            out.plot(cmap="cet_bky");

            # You can change settings and run the analysis again without reopening it.
            # Here you change the response type to "square" and run it again.
            out2 = an.run(mtf_type="square")
            out2.plot(cmap="cet_bky");

        # After exiting the with block, the analysis is automatically closed

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.analyses.open_fft_mtf() as an:
            # The analysis is now open, and you can access it through the `an` variable.

            # You can set the analysis settings before running it. Here you set
            # the wavelength to be the primary wavelength, and the sampling to be 256x256.
            # The settings apply when you run the analysis and remain until you change them. Passing different
            # settings to the run method temporarily overrides the analysis object settings for that run.
            an.settings(wave=opsys.primary_wavelength, sampling="256x256")

            # (Aside: you can also set the settings directly on the analysis object because these are implemented
            #         as properties which proxy to the underlying settings, so the following lines have the same
            #         effect as the an.settings call above)
            # an.wave = opsys.primary_wavelength
            # an.sampling = "256x256"

            # Now you can run the analysis with these settings and extract the results.
            out = an.run()
            out.plot(cmap="cet_bwy");

            # You can change settings and run the analysis again without reopening it.
            # Here you change the response type to "square" and run it again.
            out2 = an.run(mtf_type="square")
            out2.plot(cmap="cet_bwy");

        # After exiting the with block, the analysis is automatically closed

Analysis results over parameter scans
-------------------------------------

You can scan any system parameter while you run an analysis. The scan returns an
:class:`.AnalysisParamScanSolution` object that stores the analysis results for
each parameter value and provides methods to visualize how the results change
over the scan. The scan functions restore the parameter to its original value
when they finish.

The following examples show how to scan parameters.

.. vale off

RMS spot size over a scan of surface thickness
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. vale on

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_rms_field() as an:
            an.settings(wave=opsys.primary_wavelength, data_type="spot")

            # Find the surface with largest curvature magnitude
            largest_curv_surf = max(opsys, key=lambda s: abs(s.curv.value))

            # Scan the thickness of this surface, deviated from its current value by
            # +/- 100 microns, and analyze the resulting changes in the RMS spot size
            out = zmx.parameter.actions.scan_param_delta_analysis(
                an,
                largest_curv_surf.thickness,
                "100 um",
                num=51,
            )
            out.plot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.analyses.open_rms_field() as an:
            an.settings(wave=opsys.primary_wavelength, data_type="spot")

            # Find the surface with largest curvature magnitude
            largest_curv_surf = max(opsys, key=lambda s: abs(s.curv.value))

            # Scan the thickness of this surface, deviated from its current value by
            # +/- 100 microns, and analyze the resulting changes in the RMS spot size
            out = zmx.parameter.actions.scan_param_delta_analysis(
                an,
                largest_curv_surf.thickness,
                "100 um",
                num=51,
            )
            out.plot();

.. vale off

Through-focus MTF over a scan of :math:`r^4` aspheric coefficient
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. vale on

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_fft_tfm() as an:
            an.field = opsys.fields.maximum_y  # analyze the field with largest Y value

            asph = opsys.front_surface.change_type("EvenAspheric")
            # Here you scan the r^4 aspheric coefficient of the front surface over a range of values,
            # and analyze the resulting changes in the Through Focus MTF for the maximum Y field
            out = zmx.parameter.actions.scan_param_analysis(
                an,
                asph.a2,  # could also use asph.radial_power(4) here equivalently
                5e-9, 6e-8,
                num=21,
            )
            # As always, the colormap can be customized as desired
            out.plot(cmap="cet_gouldian");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.analyses.open_fft_tfm() as an:
            an.field = opsys.fields.maximum_y  # analyze the field with largest Y value

            asph = opsys.front_surface.change_type("EvenAspheric")
            # Here you scan the r^4 aspheric coefficient of the front surface over a range of values,
            # and analyze the resulting changes in the Through Focus MTF for the maximum Y field
            out = zmx.parameter.actions.scan_param_analysis(
                an,
                asph.a2,  # could also use asph.radial_power(4) here equivalently
                5e-9, 6e-8,
                num=21,
            )
            # As always, the colormap can be customized as desired
            out.plot(cmap="cet_CET_L19");

Field curvature and distortion over visible wavelength range
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_field_curvature_and_distortion() as an:
            an.wave = opsys.primary_wavelength

            # Scan the wavelength from 400 nm to 700 nm
            out = zmx.parameter.actions.scan_param_analysis(
                an,
                opsys.primary_wavelength.wavelength,
                "400 nm", "700 nm",
                num=50,
            )
            fig, _ = out.plot(cmap="cet_rainbow")
            width, height = fig.get_size_inches()
            fig.set_size_inches(width * 1.2, height)

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.analyses.open_field_curvature_and_distortion() as an:
            an.wave = opsys.primary_wavelength

            # Scan the wavelength from 400 nm to 700 nm
            out = zmx.parameter.actions.scan_param_analysis(
                an,
                opsys.primary_wavelength.wavelength,
                "400 nm", "700 nm",
                num=50,
            )
            fig, _ = out.plot(cmap="cet_rainbow")
            width, height = fig.get_size_inches()
            fig.set_size_inches(width * 1.2, height)

Chromatic focal shift over a scan of front surface radius of curvature
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_chromatic_focal_shift() as an:
            # Run the analysis whilst scanning over...
            out = zmx.parameter.actions.scan_param_delta_analysis(
                an,
                # ... the radius of curvature of the front surface...
                opsys.front_surface.radius,
                # ... deviated +/- 800 microns from its initial value...
                "800 um",
                num=199,
            )
            out.plot(cmap="cet_bkr");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.analyses.open_chromatic_focal_shift() as an:
            # Run the analysis whilst scanning over...
            out = zmx.parameter.actions.scan_param_delta_analysis(
                an,
                # ... the radius of curvature of the front surface...
                opsys.front_surface.radius,
                # ... deviated +/- 800 microns from its initial value...
                "800 um",
                num=199,
            )
            out.plot(cmap="cet_cwr");

Wavefront error map versus field angle
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: python

    with opsys.analyses.open_wavefront_map() as an:

        # Scan the wavefront map across the field of view from 0 to 10 degrees in Y
        out = zmx.parameter.actions.scan_param_analysis(
            an,
            opsys.fields[1].y,
            0, 10,
            num=25,
        )
        # You can use pvgif to automatically generate an animated gif of the evolving
        # wavefront map over the scan
        out.pvgif(show=True)

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::
        :hide-code:

        from IPython.display import display, IFrame
        from pathlib import Path

        out_gif = Path("source/_static/pyvista/wavefront_map_anim_light.gif")
        out_gif.parent.mkdir(parents=True, exist_ok=True)

        with opsys.analyses.open_wavefront_map() as an:
            out = zmx.parameter.actions.scan_param_analysis(
                an,
                opsys.fields[1].y,
                0, 10,
                num=25,
            )
            out.pvgif(out_gif)

        display(IFrame(src="../_static/pyvista/wavefront_map_anim_light.gif", width="100%", height=800))

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::
        :hide-code:

        from IPython.display import display, IFrame
        from pathlib import Path

        out_gif = Path("source/_static/pyvista/wavefront_map_anim_dark.gif")
        out_gif.parent.mkdir(parents=True, exist_ok=True)

        with opsys.analyses.open_wavefront_map() as an:
            out = zmx.parameter.actions.scan_param_analysis(
                an,
                opsys.fields[1].y,
                0, 10,
                num=25,
            )
            out.pvgif(out_gif)

        display(IFrame(src="../_static/pyvista/wavefront_map_anim_dark.gif", width="100%", height=800))

Cycle through discrete parameter values
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

You can also scan non-numeric parameters with the cycle-parameter action functions.
These functions cycle through an iterable of discrete values. For example, the
following example cycles through glass materials for the front surface and
analyzes the resulting changes in the OPD fan.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_opd_fan() as an:
            out = zmx.parameter.actions.cycle_param_analysis(
                an,
                opsys.front_surface.material,
                ["SK2", "F3", "F5", "FN11"],
            )
            out.plot();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        with opsys.analyses.open_opd_fan() as an:
            out = zmx.parameter.actions.cycle_param_analysis(
                an,
                opsys.front_surface.material,
                ["SK2", "F3", "F5", "FN11"],
            )
            out.plot();
