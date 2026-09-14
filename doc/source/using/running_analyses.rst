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

Once you have an app running and a system loaded, you can start running analyses and
extracting results. The simplest way to execute analyses in PyZemax is to use the "one-shot"
run methods provided by the ``opsys.analyses`` interface. These methods, in a single call,
open the analysis, set the settings you provide as arguments (leaving any unspecified settings
at their defaults), run the analysis, extract the results, and return them in a Pythonic object
allowing easy access to the data and automatic plotting where applicable.

For the examples on this page, the following Double Gauss sample system is loaded:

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

One-liner execution and plotting
--------------------------------

Once an analysis has been executed, with its corresponding run method, a results object (deriving from the
base :class:`.AnalysisOutput` class) is returned. Where applicable, these objects have a built-in plotting
method, which can be called to quickly visualize the results.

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

    To see the exact settings which are being used for an analysis execution, you can set the log level to "DEBUG" - this
    automatically logs the settings used for each analysis execution. For example:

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

The colors of traces in automated plots are typically sampled from the colormap applied to the plot (via the optional
`cmap` argument, which defaults to the configured matplotlib ``mpl.rcParams["image.cmap"]`` if not specified), and are
assigned according to the order of the data series in the results. A different colormap can be specified easily via this argument,
for example using the "isolum" colormap from the `Colorcet colormap collection <https://colorcet.holoviz.org/user_guide/Continuous.html>`_:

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

The plot methods of some analyses have extra, optional configuration via arguments which allow you to customize
the type of plot generated. For example, the single ray trace analysis has a `plot_type` argument which allows
you to specify which ray trace attributes to plot on the x and y axes; the z and y coordinates
are specified here, resulting in a plot of the ray height over the optical axis.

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

Where appropriate, PyZemax objects can be used as arguments to some analysis settings. For example,
a :class:`.Field` object can be used to specify the field for a wavefront map analysis; in this case
the convenience property :attr:`.SystemFields.maximum_mag` specifies the field with the
maximum magnitude in the system.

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

Analysis output classes which store 2D data, such as the wavefront map, also typically have a
built-in method for visualizing these data as an interactive 3D surface plot using PyVista. These
methods return the underlying PyVista plotter object, allowing you to further customize the
plot as needed with the full capability of PyVista.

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

The automated plot methods accept an optional `fig` argument which represents an existing matplotlib Figure onto
which the results are plotted. This allows you to easily plot multiple analyses onto the same figure; add any
other arbitrary data; customize the figure layout and formatting as needed. For example, the following loops over all
fields in the system and plots the results of a Huygens PSF analysis for each field onto a shared figure with multiple
subplots.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        # Create a figure with a subplot for each field in the system. Note that we can use len(opsys.fields) here
        # as the underlying SystemFields class supports __len__ and __getitem__ for native iteration and indexing
        fig, axes = plt.subplots(nrows=1, ncols=len(opsys.fields), figsize=(18, 8))

        with zmx.temp_log_level("INFO"):  # avoid DETAIL level noise from multiple analysis executions
            for ax, field in zip(axes, opsys.fields):
                # Run the analysis for each field. Again, note that the field object is directly
                # accepted as an argument to this method.
                out = opsys.analyses.run_huygens_psf(field=field)

                fig.sca(ax)  # set the current axis to the subplot we want to plot on
                out.plot(fig=fig, cmap="cet_fire", show=False)
        fig.tight_layout()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # Create a figure with a subplot for each field in the system. Note that we can use len(opsys.fields) here
        # as the underlying SystemFields class supports __len__ and __getitem__ for native iteration and indexing
        fig, axes = plt.subplots(nrows=1, ncols=len(opsys.fields), figsize=(18, 8))

        with zmx.temp_log_level("INFO"):  # avoid DETAIL level noise from multiple analysis executions
            for ax, field in zip(axes, opsys.fields):
                # Run the analysis for each field. Again, note that the field object is directly
                # accepted as an argument to this method.
                out = opsys.analyses.run_huygens_psf(field=field)

                fig.sca(ax)  # set the current axis to the subplot we want to plot on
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

Some analyses, in the underlying ZOS-API, do not serialize the results data and so these data cannot be directly accessed. However, where possible,
PyZemax supplements these analyses with additional tool executions to extract the relevant data and make it available in the results objects. For
example, the spot diagram analysis does not serialize the ray data in the ZOS-API, but PyZemax automatically runs batch ray traces to extract
these data and make them available as attributes on the results object. This allows you to easily plot the spot diagram data with the built-in plot method,
or to access the underlying ray data directly for custom plotting or analysis; just like any other PyZemax analysis which does serialize its results data.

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

One can also easily obtain a "matrix" spot diagram, for each field and wavelength combination, by setting the `split` argument of the :meth:`.StandardSpotOutput.plot`
method to "field + wave" or "wave + field." This automatically creates a subplot for each field/wavelength combination and plots the corresponding spot diagram in
each subplot. The default value for `split` is "field," which creates a subplot for each field and plots the spot diagrams for all wavelengths for that field in the
same subplot (with different colors for each wavelength). The "wave + field" option creates the same subplots as "field + wave," but with the order of the subplots
swapped such that wavelength varies along rows and fields vary along columns, rather than vice versa.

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

Accessing results data
----------------------

In addition to the built-in plotting methods, the results objects returned by the analysis run methods also provide direct
access to the underlying data through their attributes. The specific attributes available depend on the type of analysis
and the settings used when running it, however all numeric results are typically stored as :class:`numpy.ndarray` objects
for easy access and fast manipulation. For many analyses outputs, in particular those which store multiple distinct data series,
the exact form of the results is a `Structured NumPy Array <https://numpy.org/doc/stable/user/basics.rec.html>`_, which allows
for more intuitive access to the different data series via named fields.

.. vale off

For detailed information on the nature of the results data for a specific analysis, including the available attributes and their
structure, please refer to the corresponding page in the API reference (:mod:`ansys.zemax.opticstudio.results.outputs.analyses`).

.. vale on

.. note::

    In accordance with a key tenet of PyZemax design philosophy, all results data is stored with appropriate units using the
    `Pint <https://pint.readthedocs.io/en/stable/index.html>`_ library, and thus all numeric data which represent physical quantities
    are returned as `pint Quantity <https://pint.readthedocs.io/en/stable/api/base.html#pint.Quantity>`_ objects. These objects have a
    magnitude attribute (accessible via the ``.m``, or ``.magnitude``, property) which returns the raw numeric data as a NumPy array,
    and a units attribute which specifies the physical units of the data.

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

        # Any output class which stores structured array data will expose
        # a keys method for accessing the different data series by name
        print("Available entries in structured results data:", out.keys())

        # We can use the Field alias assigned earlier as a key to the output
        # class, such that the tangential and sagittal data arrays for this
        # field are returned, respectively
        onax_mtf_tan, onax_mtf_sag = out["on-axis"]

        # Or we can just as easily use Field objects themselves as keys,
        # resulting in the same data as above in this case
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields[1]]
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields.minimum_mag]

        # Now we can easily create our own plots with the retrieved data if desired. Here
        # we plot the on-axis MTF averaged over tangential and sagittal against the spatial
        # frequency on a log-log scale. Note the use of .m on the data here, as these data are
        # stored as Pint Quantity array with units, and we just need the magnitude for plotting.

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

        # Any output class which stores structured array data will expose
        # a keys method for accessing the different data series by name
        print("Available entries in structured results data:", out.keys())

        # We can use the Field alias assigned earlier as a key to the output
        # class, such that the tangential and sagittal data arrays for this
        # field are returned, respectively
        onax_mtf_tan, onax_mtf_sag = out["on-axis"]

        # Or we can just as easily use Field objects themselves as keys,
        # resulting in the same data as above in this case
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields[1]]
        onax_mtf_tan, onax_mtf_sag = out[opsys.fields.minimum_mag]

        # Now we can easily create our own plots with the retrieved data if desired. Here
        # we plot the on-axis MTF averaged over tangential and sagittal against the spatial
        # frequency on a log-log scale. Note the use of .m on the data here, as these data are
        # stored as Pint Quantity array with units, and we just need the magnitude for plotting.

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

For many analyses which return 2D data, there is typically only a single distinct data grid and so
results are not stored in a structured NumPy array, but rather a single NumPy array with appropriate units.
For example, the surface sag analysis returns a single 2D grid of sag values over the surface, which is stored
as a single attribute on the results object. Such analysis output classes also typically have ``grid``, or
``mesh`` properties, allowing access to the underlying x, y coordinates / points over which the 2D Z data was calculated.

.. jupyter-execute::

    out = opsys.analyses.run_surface_sag(surf=opsys.front_surface)

    # Access the sag data as a pint.Quantity around the 2D NumPy array. Note that .z gives us the
    # array (wrapped as a Quantity as usual), while .z_masked gives us the same data but with any
    # NaN values masked as a NumPy MaskedArray, which can be more convenient for some operations.
    Z = out.z_masked

    # We can do any usual NumPy operations on these data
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

Sometimes the structured array data stored by an output class is not a plain :class:`numpy.ndarray` but
instead a custom PyZemax class deriving from the structured NumPy array. This enables more capability for
accessing and operating on the results data, while still retaining the intuitive access to the different data
series via named fields. For example, the single ray trace analysis returns a structured array of ray trace data,
but this is stored as a :class:`.StructuredSingleRayTraceRayData` object, which has extra methods for accessing
the ray trace data in different ways, and tabulating these data.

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
        # along the ray path and columns representing different attributes of the ray at each intersection. We
        # can produce a richly formatted table of these data with a simple tabulate method call.
        out.real_ray_data.tabulate();

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        # The ray trace data is stored as a structured array, with each row representing a surface intersection
        # along the ray path and columns representing different attributes of the ray at each intersection. We
        # can produce a richly formatted table of these data with a simple tabulate method call.
        out.real_ray_data.tabulate();

.. vale off

RMS wavefront spline construction
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Where appropriate, the results objects returned by analysis run methods have built-in methods for constructing B-splines
or grid interpolators from the results data. This allows you to easily construct a spline from the results data and evaluate
it at any point within the range of the original data, or even compute derivatives of the spline. For example, the RMS vs. Field
analysis returns a structured array of RMS values for each field angle, and we can construct a B-spline (via SciPy, returning a
:class:`scipy.interpolate.BSpline` object) from these data and evaluate it at a finer grid of field angles to obtain a smooth curve.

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
        y_new = y_spl(x_new.m)  # again using .m as x_new will also be a Quantity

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
        y_new = y_spl(x_new.m)  # again using .m as x_new will also be a Quantity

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

Managing analysis lifetimes with context managers
-------------------------------------------------

The one-shot run methods described in the preceding section are ideal for quickly running an analysis and visualizing the results in a single step,
however they do not provide the user with access to the underlying analysis object itself, which may be desirable for more advanced
use cases. For example, you may want to have deeper access to the settings of the analysis, or you may want to run the same analysis
multiple times without having to repeatedly open and close the analysis.

Analysis classes in PyZemax are designed to be used as context managers, which means that you can open an analysis with a ``with``
statement, and the analysis is automatically closed when you exit the block of code under the ``with`` statement. This allows you to
keep the analysis open and run it multiple times with different settings, without having to worry about manually closing the analysis or
accidentally leaving it open.

An example of this in action is shown below, where an FFT-MTF analysis is opened, some settings are configured on the analysis object, it is run, and then
some settings are changed and it is run again, all without having to manually manage the analysis lifetime.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        with opsys.analyses.open_fft_mtf() as an:
            # The analysis is now open, and we have access to the analysis object via the variable `an`

            # We can set any settings we want on the analysis object before running it; here we set
            # the wavelength to be the primary wavelength, and the sampling to be 256x256. These settings
            # will be used when we run the analysis below, and will remain set until we change them (either
            # by setting them again, or by passing different settings as arguments to the run method, which will
            # temporarily override the settings on the analysis object for that run).
            an.settings(wave=opsys.primary_wavelength, sampling="256x256")

            # (Aside: we can also set the settings directly via the analysis object itself, as these are implemented
            #         as properties which proxy to the underlying settings, so the following lines would have the same
            #         effect as the an.settings call above)
            # an.wave = opsys.primary_wavelength
            # an.sampling = "256x256"

            # Now we can run the analysis with these settings, and extract the results as usual
            out = an.run()
            out.plot(cmap="cet_bky");

            # We can also change some settings and run it again without having to reopen the
            # analysis; here we change response type to be "square" and run it again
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
            # The analysis is now open, and we have access to the analysis object via the variable `an`

            # We can set any settings we want on the analysis object before running it; here we set
            # the wavelength to be the primary wavelength, and the sampling to be 256x256. These settings
            # will be used when we run the analysis below, and will remain set until we change them (either
            # by setting them again, or by passing different settings as arguments to the run method, which will
            # temporarily override the settings on the analysis object for that run).
            an.settings(wave=opsys.primary_wavelength, sampling="256x256")

            # (Aside: we can also set the settings directly via the analysis object itself, as these are implemented
            #         as properties which proxy to the underlying settings, so the following lines would have the same
            #         effect as the an.settings call above)
            # an.wave = opsys.primary_wavelength
            # an.sampling = "256x256"

            # Now we can run the analysis with these settings, and extract the results as usual
            out = an.run()
            out.plot(cmap="cet_bwy");

            # We can also change some settings and run it again without having to reopen the
            # analysis; here we change response type to be "square" and run it again
            out2 = an.run(mtf_type="square")
            out2.plot(cmap="cet_bwy");

        # After exiting the with block, the analysis is automatically closed

Analysis results over parameter scans
-------------------------------------

A particularly useful feature of PyZemax is the ability to scan any arbitrary parameter of the system whilst
executing a given analysis. This results in an :class:`.AnalysisParamScanSolution` object which stores the
results of the analysis for each value of the scanned parameter, and provides convenient methods for visualizing
the evolution of the results over the scan. On exit from the scan functions, the parameter being scanned is always
reset back to its original value.

Several examples of this in action are shown below.

<<<<<<< HEAD
RMS spot size for a scan of surface thickness
=======
.. vale off

RMS spot size over a scan of surface thickness
>>>>>>> main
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
            # Here we scan the r^4 aspheric coefficient of the front surface over a range of values,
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
            # Here we scan the r^4 aspheric coefficient of the front surface over a range of values,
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
        # We can use pvgif to automatically generate an animated gif of the evolving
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

Cycling through discrete parameter values
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Non-numeric parameters can also be scanned via the cycle param action functions, which cycle through an
iterable of discrete values for a given parameter. For example, the following cycles through different glass materials
for the front surface and analyzes the resulting changes in the OPD fan.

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
