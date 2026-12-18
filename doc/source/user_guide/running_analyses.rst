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
    from rich import print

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
to visualize the results. Most plotting methods accept an optional ``cmap`` argument to
specify the colormap for the plot. Any colormap supported by `Matplotlib <https://matplotlib.org/stable/gallery/color/colormap_reference.html>`_
or `Colorcet <https://colorcet.holoviz.org/user_guide/index.html#complete-list>`_ can be used. If
no colormap is specified, the default colormap is used (Matplotlib's ``mpl.rcParams["image.cmap"]``).

.. hint::

    To see the settings that PyZemax uses for an analysis, set the log level to
    ``DEBUG``. PyZemax then logs the settings for each analysis. For example:

    .. jupyter-execute::

        with zmx.temp_log_level("DEBUG"):  # set log level to DEBUG just for this block
            opsys.analyses.run_fft_mtf(sampling="128x128", field=opsys.fields.maximum_y, max_freq=300)

Spot, rays, and aberrations
~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: Single ray trace

        Some analysis plotting methods accept optional arguments that customize the plot.
        For example, the single ray trace analysis accepts a ``plot_type`` argument that
        specifies the ray-trace attributes to plot on the x and y axes. This example uses
        the z and y coordinates to plot the ray height over the optical axis.

        .. code:: python

            opsys.analyses.run_single_ray_trace(hx=0.4, hy=0.7, use_global=True).plot(plot_type=("z", "y"))

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_single_ray_trace(hx=0.4, hy=0.7, use_global=True)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(plot_type=("z", "y"));

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(plot_type=("z", "y"));

    .. tab-item:: Spot diagram

        Some analyses in the ZOS-API do not serialize their results, so you cannot
        access the data directly. Where possible, PyZemax supplements these analyses
        with additional tool executions and adds the extracted data to analysis output
        objects. For example, the spot diagram analysis does not serialize ray data in
        the ZOS-API, so PyZemax runs batch ray traces and exposes the data as attributes
        on the results object. You can then plot the spot diagram or access the ray data
        for custom plotting and analysis.

        .. code:: python

            out = opsys.analyses.run_standard_spot(pattern="hexapolar", ray_density=32)
            out.plot(cmap="cet_CET_R2", markersize=3)

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_standard_spot(pattern="hexapolar", ray_density=32)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_CET_R2", markersize=3);

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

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

    .. tab-item:: Seidel coefficients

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

    .. tab-item:: Fans

        .. code:: python

            opsys.analyses.run_opd_fan().plot(cmap="cet_rainbow")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_opd_fan()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_rainbow");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_rainbow");

        .. code:: python

            opsys.analyses.run_ray_fan().plot(cmap="cet_rainbow")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_ray_fan()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_rainbow");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_rainbow");

        .. code:: python

            opsys.analyses.run_pupil_aberration_fan().plot(cmap="cet_rainbow")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_pupil_aberration_fan()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_rainbow");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_rainbow");

    .. tab-item:: FFA

        .. code:: python

            opsys.analyses.run_full_field_aberration().plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_full_field_aberration()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Field curvature

        .. code:: python

            opsys.analyses.run_field_curvature_and_distortion().plot(cmap="cet_isolum")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_field_curvature_and_distortion()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_isolum");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_isolum");

    .. tab-item:: Longitudinal aberration

        .. code:: python

            opsys.analyses.run_longitudinal_aberration().plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_longitudinal_aberration()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Lateral color

        .. code:: python

            opsys.analyses.run_lateral_color(all_waves=True).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_lateral_color(all_waves=True)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Chromatic focal shift

        .. code:: python

            opsys.analyses.run_chromatic_focal_shift().plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_chromatic_focal_shift()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

Wavefront
~~~~~~~~~

.. tab-set::

    .. tab-item:: Wavefront map

        You can pass PyZemax objects to some analysis settings. For example, pass a
        :class:`.Field` object to specify the field for a wavefront map analysis. In this
        example, the :attr:`.SystemFields.maximum_mag` property specifies the field with
        the maximum magnitude in the system.

        .. code:: python

            opsys.analyses.run_wavefront_map(field=opsys.fields.maximum_mag).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_wavefront_map(field=opsys.fields.maximum_mag)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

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

PSF
~~~

.. tab-set::

    .. tab-item:: FFT-PSF

        Where appropriate, the plot methods of some analysis output classes accept an optional ``log`` flag
        to display the plot on a logarithmic scale.

        .. code:: python

            opsys.analyses.run_fft_psf().plot(log=True)

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_fft_psf()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(log=True);

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(log=True);

    .. tab-item:: FFT-PSF line spread

        .. code:: python

            opsys.analyses.run_fft_psf_line_spread().plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_fft_psf_line_spread()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: FFT-PSF edge spread

        .. code:: python

            opsys.analyses.run_fft_psf_edge_spread().plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_fft_psf_edge_spread()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Huygens PSF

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

MTF
~~~

.. tab-set::

    .. tab-item:: FFT-MTF

        .. code:: python

            opsys.analyses.run_fft_mtf(sampling="256x256").plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_fft_mtf(sampling="256x256")

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: FFT-MTF through focus

        .. code:: python

            opsys.analyses.run_fft_tfm(freq=30, delta_focus="500 um").plot(cmap="coolwarm")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_fft_tfm(freq=30, delta_focus="500 um")

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="coolwarm");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="coolwarm");

    .. tab-item:: Huygens MTF

        .. code:: python

            opsys.analyses.run_huygens_mtf(wave=opsys.wavelengths.primary, max_freq=500).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_huygens_mtf(wave=opsys.wavelengths.primary, max_freq=500)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Geometric MTF

        .. code:: python

            opsys.analyses.run_geometric_mtf().plot(cmap="cet_blues")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_geometric_mtf()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_blues");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_blues");

    .. tab-item:: Geometric MTF vs field

        .. code:: python

            opsys.analyses.run_geometric_mtf_vs_field().plot(cmap="cet_CET_L19")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_geometric_mtf_vs_field()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                fig, _ = out.plot(cmap="cet_CET_L19")
                fig.set_size_inches(8, 6);

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                fig, _ = out.plot(cmap="cet_CET_L19")
                fig.set_size_inches(8, 6);

RMS
~~~

.. tab-set::

    .. tab-item:: RMS vs field

        .. code:: python

            opsys.analyses.run_rms_field().plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_rms_field()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: RMS vs focus

        .. code:: python

            opsys.analyses.run_rms_focus(min_defocus="-25 um", max_defocus="25 um").plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_rms_focus(min_defocus="-25 um", max_defocus="25 um")

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: RMS vs wavelength

        .. code:: python

            opsys.analyses.run_rms_wavelength().plot(cmap="cet_CET_R2")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_rms_wavelength()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_CET_R2");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_CET_R2");

    .. tab-item:: RMS vs field map

        .. code:: python

            opsys.analyses.run_rms_field_map(data_type="spot").plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_rms_field_map(data_type="spot")

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

Extended scene
~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: Image simulation

        .. jupyter-execute::
            :hide-code:
            :hide-output:

            zmx.env.use_dark_theme()

        .. jupyter-execute::

            opsys.analyses.run_image_simulation(input_file="Chart_Speos.png").plot();

    .. tab-item:: Relative illumination

        .. code:: python

            opsys.analyses.run_relative_illumination().plot(cmap="Greys")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_relative_illumination()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="Greys");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="Greys_r");

Lasers and fibers
~~~~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: Physical optics propagation

        See :ref:`physical_optics_propagation` for more details and usage examples.

        .. code:: python

            opsys.analyses.run_physical_optics_propagation(
                beam_type="gaussian_waist",
                waist_x="50 um", waist_y="50 um",
                order_x=1, order_y=2,
            ).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_physical_optics_propagation(
                beam_type="gaussian_waist",
                waist_x="50 um", waist_y="50 um",
                order_x=1, order_y=2,
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

Surface
~~~~~~~

.. tab-set::

    .. tab-item:: Surface sag

        .. code:: python

            # Select the surface in the system with the maximum curvature
            opsys.analyses.run_surface_sag(surf=max(opsys, key=lambda s: abs(s.curv.value))).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_surface_sag(surf=max(opsys, key=lambda s: abs(s.curv.value)))

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Surface slope

        .. code:: python

            opsys.analyses.run_surface_slope(surf=opsys.front_surface).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_surface_slope(surf=opsys.front_surface)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

    .. tab-item:: Surface curvature

        .. code:: python

            opsys.analyses.run_surface_curvature(surf=opsys.last_surface).plot(cmap="cet_fire")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_surface_curvature(surf=opsys.last_surface)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_fire");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(cmap="cet_fire");

    .. tab-item:: Surface phase

        .. code:: python

            opsys.analyses.run_surface_phase(surf=opsys.front_surface).plot()

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_surface_phase(surf=opsys.front_surface)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot();

Coatings
~~~~~~~~

.. tab-set::

    .. tab-item:: Reflection vs angle

        .. code:: python

            opsys.analyses.run_coating_reflection_vs_angle().plot(logy=True, cmap="jet")

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_coating_reflection_vs_angle()

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(logy=True, cmap="jet");

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(logy=True, cmap="jet");

    .. tab-item:: Transmission vs wavelength

        .. code:: python

            opsys.analyses.run_coating_transmission_vs_wavelength(surf=opsys.last_surface, angle="23 deg").plot(logy=True)

        .. jupyter-execute::
            :hide-code:

            out = opsys.analyses.run_coating_transmission_vs_wavelength(surf=opsys.last_surface, angle="23 deg")

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(logy=True);

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::
                :hide-code:

                out.plot(logy=True);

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

Spot, rays, and aberrations
~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: Single ray trace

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

        .. jupyter-execute::

            # You can access the columns of the structured array directly by their field names
            print("n direction cosines:", out.real_ray_data["n"]) # this gives a raw NumPy array of the n direction cosines at each surface

            # or with direct property access
            print("angles:", out.real_ray_data.angle) # this gives a NumPy array of angles wrapped in a Quantity

            # Accessing a value at a specific surface is as easy as indexing:
            print("y at stop surface:", out.real_ray_data.y[opsys.stop_surface.number])

            # Get the surface at which the angle of incidence of the ray is greatest
            max_angle_index = np.nanargmax(out.real_ray_data.angle.m)
            max_angle_surface = out.real_ray_data.surf[max_angle_index]
            print("surface with max AoI:", opsys[int(max_angle_surface)].description)

    .. tab-item:: Spot diagram

        The :class:`.StandardSpotOutput` class stores the results, via :class:`.SpotResultInfo` objects, for each field and wavelength
        combination included during the analysis execution.

        .. jupyter-execute::

            out = opsys.analyses.run_standard_spot()

            # Get the geometric, rms spot radii weighted over all fields and wavelengths
            print("weighted geometric spot size:", out.weighted_geo_spot_size)
            print("weighted rms spot size:", out.weighted_rms_spot_size)

            # Access the spot result information for the first field and primary wavelength combination
            spot_info = out[opsys.fields[1], opsys.primary_wavelength]
            spot_info.print()

            # The actual ray data can be accessed via the trace_data property
            ray_data = spot_info.trace_data

            # This is a structured array, so the usual access rules apply:
            print("First five ray X coordinates:", ray_data["x"][:5])
            print("First five ray Y coordinates:", ray_data["y"][:5])

    .. tab-item:: Seidel coefficients

        The :class:`.SeidelCoefficientsOutput` object provides separate
        structured arrays for Seidel, wave-aberration, transverse, and
        longitudinal coefficients. Named columns expose one coefficient across
        surfaces; indexing a row returns a record with unit-aware attributes.

        .. jupyter-execute::

            out = opsys.analyses.run_seidel_coefficients()
            coefficients = out.seidel_coefficients

            print("Surface numbers:", coefficients["surf"])
            print("Spherical aberration:", coefficients["spherical"])
            print("Coma at the first listed surface:", coefficients[0].coma)
            print("Wave-aberration columns:", out.seidel_coefficients_waves.dtype.names)
            print("Transverse columns:", out.transverse_coefficients.dtype.names)
            print("Longitudinal columns:", out.longitudinal_coefficients.dtype.names)

    .. tab-item:: Fans

        OPD, ray, and pupil-aberration fans share the same access pattern:
        ``x`` contains normalized pupil coordinates, and indexing by a
        ``(field, wavelength)`` pair returns tangential and sagittal arrays.
        Their units depend on the analysis type.

        .. jupyter-execute::

            field = opsys.fields.maximum_y
            wave = opsys.primary_wavelength
            opd = opsys.analyses.run_opd_fan(field=field, wave=wave)
            ray = opsys.analyses.run_ray_fan(field=field, wave=wave)
            pupil = opsys.analyses.run_pupil_aberration_fan(field=field, wave=wave)

            for name, out in (("OPD", opd), ("Ray", ray), ("Pupil aberration", pupil)):
                tangential, sagittal = out[field, wave]
                print(name, "pupil coordinates:", out.x[:5])
                print(name, "tangential values:", tangential[:5])
                print(name, "sagittal values:", sagittal[:5])
                print(name, "structured columns:", out.keys())

    .. tab-item:: FFA

        The :class:`.FullFieldAberrationOutput` object exposes field coordinates
        through ``grid`` and a 2D data array through ``z``. ``components`` lists
        the available scalar or vector components; ``all_z`` provides their
        arrays by name. Use ``z_masked`` to exclude invalid field samples.

        .. jupyter-execute::

            out = opsys.analyses.run_full_field_aberration()
            X, Y = out.grid
            values = out.z_masked
            index = np.unravel_index(np.ma.argmax(np.ma.abs(values)), values.shape)

            print("Available components:", out.components)
            print("Grid shape:", out.z.shape)
            print("Largest absolute value:", values[index])
            print("Field coordinates:", X[index], Y[index])

    .. tab-item:: Field curvature

        The output separates ``curvature`` and ``distortion`` results.
        Curvature data for a wavelength have two columns, tangential then
        sagittal; distortion data form a single array. Both use the field
        coordinates in ``out.x``.

        .. jupyter-execute::

            out = opsys.analyses.run_field_curvature_and_distortion()
            wave = opsys.primary_wavelength
            curvature = out.curvature[wave]
            tangential, sagittal = curvature[:, 0], curvature[:, 1]
            distortion = out.distortion[wave]

            print("Field coordinates:", out.x[:5])
            print("Edge-field focus separation:", tangential[-1] - sagittal[-1])
            print("Edge-field distortion:", distortion[-1])
            print("Curvature columns:", out.curvature.keys())

    .. tab-item:: Longitudinal aberration

        ``x`` contains normalized pupil heights. Index the
        :class:`.LongitudinalAberrationOutput` object by wavelength to obtain
        the corresponding longitudinal focus offsets.

        .. jupyter-execute::

            out = opsys.analyses.run_longitudinal_aberration()
            offsets = out[opsys.primary_wavelength]

            print("Normalized pupil heights:", out.x[:5])
            print("Focus offsets:", offsets[:5])
            print("Focus-offset range:", offsets.max() - offsets.min())
            print("Wavelength columns:", out.keys())

    .. tab-item:: Lateral color

        With ``all_waves=True``, lateral-color results contain a named series
        for each wavelength. Use a wavelength object to select one series, or
        ``y`` to access the full structured array.

        .. jupyter-execute::

            out = opsys.analyses.run_lateral_color(all_waves=True)
            color = out[opsys.wavelengths[1]]

            print("Sample coordinates:", out.x[:5])
            print("Lateral color:", color[:5])
            print("Largest absolute lateral color:", np.abs(color).max())
            print("Structured columns:", out.y.m.dtype.names)

    .. tab-item:: Chromatic focal shift

        The :class:`.ChromaticFocalShiftOutput` object stores wavelengths in
        ``x`` and focus shifts in ``y``. Both arrays retain their units.

        .. jupyter-execute::

            out = opsys.analyses.run_chromatic_focal_shift()
            index = np.argmin(np.abs(out.y.m))

            print("Wavelength samples:", out.x[:5].to("nm"))
            print("Focus-shift range:", out.y.max() - out.y.min())
            print("Wavelength nearest zero shift:", out.x[index].to("nm"))
            print("Shift at that wavelength:", out.y[index])

Wavefront
~~~~~~~~~

.. tab-set::

    .. tab-item:: Wavefront map

        Wavefront maps store a plain 2D NumPy array in ``z``, with values in
        waves, and normalized pupil coordinates in ``grid``. ``z_masked``
        masks invalid samples outside the pupil.

        .. jupyter-execute::

            out = opsys.analyses.run_wavefront_map(field=opsys.fields.maximum_mag)
            pupil_x, pupil_y = out.grid
            wavefront = out.z_masked

            print("Map shape:", wavefront.shape)
            print("Valid pupil samples:", wavefront.count())
            print("Peak-to-valley over valid samples [waves]:", wavefront.max() - wavefront.min())
            print("Pupil coordinate at the grid center:",
                  pupil_x[out.nx // 2, out.ny // 2], pupil_y[out.nx // 2, out.ny // 2])

PSF
~~~

.. tab-set::

    .. tab-item:: FFT-PSF

        ``z`` holds the PSF grid, while ``grid`` provides the corresponding
        image-plane coordinates. Use the same array index to retrieve a value
        and its location. The value units reflect the analysis settings.

        .. jupyter-execute::

            out = opsys.analyses.run_fft_psf()
            X, Y = out.grid
            index = np.unravel_index(np.argmax(out.z.m), out.z.shape)

            print("PSF shape:", out.z.shape)
            print("Peak value:", out.z[index])
            print("Peak location:", X[index], Y[index])

    .. tab-item:: FFT-PSF line spread

        The :class:`.FftPsfLineEdgeSpreadOutput` object stores a 1D position
        array in ``x`` and the line-spread profile in ``y``.

        .. jupyter-execute::

            out = opsys.analyses.run_fft_psf_line_spread()
            index = np.argmax(out.y.m)

            print("Position samples:", out.x[:5])
            print("Line-spread samples:", out.y[:5])
            print("Peak position and value:", out.x[index], out.y[index])

    .. tab-item:: FFT-PSF edge spread

        Edge-spread results use the same ``x`` and ``y`` interface. For
        example, find the sampled position nearest the midpoint of the
        profile's value range.

        .. jupyter-execute::

            out = opsys.analyses.run_fft_psf_edge_spread()
            midpoint = 0.5 * (out.y.min() + out.y.max())
            index = np.argmin(np.abs((out.y - midpoint).m))

            print("Position range:", out.x.min(), out.x.max())
            print("Midpoint position:", out.x[index])
            print("Edge-spread value:", out.y[index])

    .. tab-item:: Huygens PSF

        Huygens PSF results also expose ``z`` and ``grid``. NumPy slicing
        makes it easy to extract a profile without losing its units.

        .. jupyter-execute::

            out = opsys.analyses.run_huygens_psf(field=opsys.fields.maximum_y)
            center_row = out.z.shape[0] // 2
            profile = out.z[center_row, :]

            print("Image-plane X coordinates:", out.x[:5])
            print("Central-row profile:", profile[:5])
            print("Peak PSF value:", out.z.max())

MTF
~~~

.. tab-set::

    .. tab-item:: FFT-MTF

        MTF outputs expose spatial frequencies in ``x`` and structured series
        in ``y``. ``keys()`` lists the series names. Indexing by a field
        object or its alias returns tangential and sagittal arrays.

        .. jupyter-execute::

            opsys.fields[1].name = "on-axis"
            out = opsys.analyses.run_fft_mtf(wave=opsys.primary_wavelength)
            onax_mtf_tan, onax_mtf_sag = out["on-axis"]
            tangential, sagittal = out[opsys.fields.minimum_mag]
            average_mtf = 0.5 * (tangential + sagittal)

            print("Available series:", out.keys())
            print("Spatial frequencies:", out.x[:5])
            print("Tangential MTF:", tangential[:5])
            print("Structured rows:", out.y[:3])

        You can use the retrieved data for custom plots. Exclude zero
        frequencies and zero MTF values before plotting on logarithmic axes.

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::

                positive = (out.x.m > 0) & (average_mtf.m > 0)
                fig, ax = plt.subplots(layout="constrained")
                ax.loglog(out.x.m[positive], average_mtf.m[positive])
                ax.set(
                    xlabel=out.xlabel, ylabel=out.ylabel,
                    title="On-axis MTF averaged over tangential and sagittal",
                )
                ax.autoscale(tight=True)
                plt.show()

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                positive = (out.x.m > 0) & (average_mtf.m > 0)
                fig, ax = plt.subplots(layout="constrained")
                ax.loglog(out.x.m[positive], average_mtf.m[positive])
                ax.set(
                    xlabel=out.xlabel, ylabel=out.ylabel,
                    title="On-axis MTF averaged over tangential and sagittal",
                )
                ax.autoscale(tight=True)
                plt.show()

    .. tab-item:: FFT-MTF through focus

        Through-focus MTF outputs use defocus in ``x`` and the same
        field-keyed access to tangential and sagittal values.

        .. jupyter-execute::

            field = opsys.fields.maximum_y
            out = opsys.analyses.run_fft_tfm(field=field, freq=30, delta_focus="500 um")
            tangential, sagittal = out[field]
            average = 0.5 * (tangential + sagittal)
            best_index = np.argmax(average.m)

            print("Sampled best defocus:", out.x[best_index])
            print("Tangential and sagittal MTF at that sample:",
                  tangential[best_index], sagittal[best_index])

    .. tab-item:: Huygens MTF

        Huygens MTF results use the same field-keyed interface as FFT-MTF.
        The arrays share the spatial-frequency coordinates in ``x``.

        .. jupyter-execute::

            field = opsys.fields.maximum_y
            out = opsys.analyses.run_huygens_mtf(
                field=field, wave=opsys.primary_wavelength, max_freq=500,
            )
            tangential, sagittal = out[field]

            print("Spatial frequencies:", out.x[:5])
            print("Tangential MTF:", tangential[:5])
            print("Sagittal MTF:", sagittal[:5])

    .. tab-item:: Geometric MTF

        Geometric MTF also stores a pair of curves for each field. Selecting
        one field leaves ordinary unit-aware arrays for further calculations.

        .. jupyter-execute::

            field = opsys.fields.maximum_y
            out = opsys.analyses.run_geometric_mtf(field=field)
            tangential, sagittal = out[field]

            print("Spatial frequencies:", out.x[:5])
            print("Tangential minus sagittal MTF:", (tangential - sagittal)[:5])
            print("Structured series:", out.keys())

    .. tab-item:: Geometric MTF vs field

        Here, ``x`` contains field coordinates and each key identifies a
        configured spatial frequency rather than a field.

        .. jupyter-execute::

            out = opsys.analyses.run_geometric_mtf_vs_field()
            tangential, sagittal = out["freq_1"]

            print("Selected spatial frequency:", out.metadata.freqs["freq_1"])
            print("Field coordinates:", out.x[:5])
            print("Edge-field tangential and sagittal MTF:", tangential[-1], sagittal[-1])
            print("Available series:", out.keys())

RMS
~~~

.. tab-set::

    .. tab-item:: RMS vs field

        RMS-versus-field results use field coordinates in ``x`` and
        wavelength-keyed RMS values. Where supported, ``make_spline`` returns
        a :class:`scipy.interpolate.BSpline` for interpolation and derivatives.
        Its inputs and outputs use the magnitudes in the original result units.

        .. jupyter-execute::

            out = opsys.analyses.run_rms_field()
            x = out.x
            rms = out[opsys.primary_wavelength]
            print("Available series:", out.keys())
            print("Field coordinates:", x[:5])
            print("RMS values:", rms[:5])

            x_new = np.linspace(x.m.min(), x.m.max(), x.size * 10)
            spline = out.make_spline(opsys.primary_wavelength)
            rms_new = spline(x_new)
            slope = spline(x_new, nu=1)

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::

                fig, (ax, ax_d) = plt.subplots(
                    nrows=2, sharex=True, figsize=(8, 6), layout="constrained",
                )
                ax.plot(x.m, rms.m, "o", label="Data")
                ax.plot(x_new, rms_new, "-", label="B-spline")
                ax.set_ylabel(out.ylabel)
                ax.legend()
                ax_d.plot(x_new, slope, "--", label="1st derivative")
                ax_d.set_ylabel(f"RMS slope [{rms.units / x.units:~P}]")
                ax_d.set_xlabel(out.xlabel)
                ax_d.legend()
                plt.show()

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                fig, (ax, ax_d) = plt.subplots(
                    nrows=2, sharex=True, figsize=(8, 6), layout="constrained",
                )
                ax.plot(x.m, rms.m, "o", label="Data")
                ax.plot(x_new, rms_new, "-", label="B-spline")
                ax.set_ylabel(out.ylabel)
                ax.legend()
                ax_d.plot(x_new, slope, "--", label="1st derivative")
                ax_d.set_ylabel(f"RMS slope [{rms.units / x.units:~P}]")
                ax_d.set_xlabel(out.xlabel)
                ax_d.legend()
                plt.show()

    .. tab-item:: RMS vs focus

        ``x`` stores defocus samples. Indexing by field selects the RMS curve
        for that field, so its minimum identifies the best sampled focus.

        .. jupyter-execute::

            out = opsys.analyses.run_rms_focus(min_defocus="-25 um", max_defocus="25 um")
            rms = out[opsys.fields.maximum_y]
            index = np.argmin(rms.m)

            print("Defocus samples:", out.x[:5])
            print("Best sampled defocus:", out.x[index])
            print("RMS at that sample:", rms[index])

    .. tab-item:: RMS vs wavelength

        ``x`` contains wavelength samples, while field objects select curves
        from the structured ``y`` data.

        .. jupyter-execute::

            field = opsys.fields.maximum_y
            out = opsys.analyses.run_rms_wavelength(field=field)
            rms = out[field]
            index = np.argmin(rms.m)

            print("Wavelength samples:", out.x[:5])
            print("Wavelength with lowest sampled RMS:", out.x[index])
            print("Minimum sampled RMS:", rms[index])

    .. tab-item:: RMS vs field map

        A field map exposes a 2D RMS array in ``z`` and field-coordinate grids
        through ``grid``. Its value units depend on ``data_type``.

        .. jupyter-execute::

            out = opsys.analyses.run_rms_field_map(data_type="spot")
            X, Y = out.grid
            index = np.unravel_index(np.nanargmax(out.z.m), out.z.shape)

            print("RMS map shape:", out.z.shape)
            print("Largest sampled RMS spot size:", out.z[index])
            print("Field coordinates:", X[index], Y[index])

Extended scene
~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: Image simulation

        Unlike physical-quantity grids, ``image_data`` is an encoded
        ``uint8`` pixel array. Slice its first two axes to crop the image,
        leaving any color channels intact. Pixel values are not calibrated
        irradiance.

        .. jupyter-execute::

            out = opsys.analyses.run_image_simulation(
                input_file="Chart_Speos.png", output_file="temp",
            )
            image = out.image_data
            height, width = image.shape[:2]
            crop = image[height // 4:3 * height // 4, width // 4:3 * width // 4]

            print("Image shape and type:", image.shape, image.dtype)
            print("Central crop shape:", crop.shape)
            print("Encoded pixel range:", image.min(), image.max())

        ``output_file="temp"`` caches the image data and removes the temporary
        file. With a persistent output path, ``image_file`` identifies the
        saved image.

    .. tab-item:: Relative illumination

        The :class:`.RelativeIlluminationOutput` object exposes separate
        ``ri`` and ``effective_fnum`` arrays on the field-coordinate axis ``x``.
        The full structured data remain available through ``y``.

        .. jupyter-execute::

            out = opsys.analyses.run_relative_illumination()

            print("Field coordinates:", out.x[:5])
            print("Relative illumination:", out["ri"][:5])
            print("Edge-field illumination:", out.ri[-1])
            print("Edge-field effective f-number:", out.effective_fnum[-1])
            print("Structured columns:", out.y.m.dtype.names)

Lasers and fibers
~~~~~~~~~~~~~~~~~

.. tab-set::

    .. tab-item:: Physical optics propagation

        The :class:`.PhysicalOpticsPropagationOutput` object exposes
        one-dimensional coordinate arrays in ``x`` and ``y`` and a
        two-dimensional data array in ``z``. All three carry units. With
        ``data_type="irradiance"``, ``z`` contains irradiance samples indexed
        as ``[y, x]``.

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                beam_type="gaussian_waist",
                waist_x="50 um", waist_y="50 um",
                data_type="irradiance",
            )
            x, y = out.x, out.y
            irradiance = out.z

            print("Grid shape (Y, X):", irradiance.shape)
            print("First five X coordinates:", x[:5])
            print("Beam widths:", out.beam_width_x, out.beam_width_y)
            print("Peak irradiance:", out.peak_irradiance)

        Extract a horizontal cross-section by selecting the row nearest
        ``y=0``. Slicing preserves the irradiance units; use ``.m`` to pass
        the numeric arrays to Matplotlib and the output's labels to retain
        units on the axes.

        .. jupyter-execute::

            row = np.argmin(np.abs(y.m))
            profile = irradiance[row, :]
            print("Cross-section Y coordinate:", y[row])
            print("First five irradiance samples:", profile[:5])

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_light_theme()

            .. jupyter-execute::

                fig, ax = plt.subplots(layout="constrained")
                ax.semilogy(x.m, profile.m)
                ax.set(
                    xlabel=out.xlabel, ylabel=out.zlabel,
                    title=f"Cross-section at Y = {y[row]:.3g~P}",
                )
                plt.show()

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:
                :hide-output:

                zmx.env.use_dark_theme()

            .. jupyter-execute::

                fig, ax = plt.subplots(layout="constrained")
                ax.semilogy(x.m, profile.m)
                ax.set(
                    xlabel=out.xlabel, ylabel=out.zlabel,
                    title=f"Cross-section at Y = {y[row]:.3g~P}",
                )
                plt.show()

        See :ref:`physical_optics_propagation` for more details and usage examples.

Surface
~~~~~~~

Surface outputs store unit-aware 2D data in ``z`` and coordinate meshes in
``grid``. ``z_masked`` wraps a NumPy masked array to exclude invalid samples
while retaining units.

.. tab-set::

    .. tab-item:: Surface sag

        Use ordinary NumPy reductions on the masked grid to find a sag value
        and its location on the surface.

        .. jupyter-execute::

            out = opsys.analyses.run_surface_sag(surf=opsys.front_surface)
            Z = out.z_masked
            X, Y = out.grid
            index = np.unravel_index(np.ma.argmin(Z.m), Z.shape)

            print(f"Average sag of {out.metadata.surf_info.name}:", Z.mean())
            print("Minimum sag:", Z[index])
            print("Location of minimum sag:", X[index], Y[index])

    .. tab-item:: Surface slope

        Slope values use the same grid interface as sag. The units and
        ``metadata`` describe the selected slope representation.

        .. jupyter-execute::

            out = opsys.analyses.run_surface_slope(surf=opsys.front_surface)
            slopes = out.z_masked
            X, Y = out.grid
            index = np.unravel_index(np.ma.argmax(slopes.m), slopes.shape)

            print("Largest sampled slope:", slopes[index])
            print("Position:", X[index], Y[index])
            print("Slope units:", slopes.units)

    .. tab-item:: Surface curvature

        ``z`` contains the selected curvature measure rather than surface sag.
        Mask invalid samples before calculating its range.

        .. jupyter-execute::

            out = opsys.analyses.run_surface_curvature(surf=opsys.last_surface)
            curvature = out.z_masked

            print("Curvature map shape:", curvature.shape)
            print("Minimum curvature:", curvature.min())
            print("Maximum curvature:", curvature.max())
            print("Coordinate grid shape:", out.grid.shape)

    .. tab-item:: Surface phase

        Surface phase results also expose unit-aware ``z`` and ``grid``
        arrays. The phase may be uniform for surfaces without a phase profile.

        .. jupyter-execute::

            out = opsys.analyses.run_surface_phase(surf=opsys.front_surface)
            phase = out.z_masked
            X, Y = out.grid

            print("Phase map shape:", phase.shape)
            print("Phase range:", phase.min(), phase.max())
            print("X coordinate range:", X.min(), X.max())
            print("Y coordinate range:", Y.min(), Y.max())

Coatings
~~~~~~~~

.. tab-set::

    .. tab-item:: Reflection vs angle

        Coating outputs expose S, P, and average polarization data through
        ``s_pol``, ``p_pol``, and ``avg_pol``. For angle scans, ``x`` contains
        incidence angles.

        .. jupyter-execute::

            out = opsys.analyses.run_coating_reflection_vs_angle()
            difference = np.abs(out.s_pol - out.p_pol)
            index = np.argmax(difference.m)

            print("Available series:", out.keys())
            print("Angle with largest S/P difference:", out.x[index])
            print("S and P reflection:", out.s_pol[index], out.p_pol[index])

    .. tab-item:: Transmission vs wavelength

        Wavelength scans use the same polarization-series interface, with
        wavelengths on the ``x`` axis.

        .. jupyter-execute::

            out = opsys.analyses.run_coating_transmission_vs_wavelength(
                surf=opsys.last_surface, angle="2 deg",
            )
            index = np.argmin(out.avg_pol.m)

            print("Wavelength samples:", out.x[:5])
            print("Average transmission:", out["avg"][:5])
            print("Wavelength with lowest average transmission:", out.x[index])
            print("Transmission at that sample:", out.avg_pol[index])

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

Live animation of a parameter scan
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The :func:`.animate_analysis_scan` function is an on-demand view of how analysis results change over a
scan of a parameter. It scans the parameter in the same way as :func:`.scan_param_analysis`, but draws the
results of the analysis on a figure, as soon as they are available at each step. The figure is therefore
animated while the scan runs, and the current value of the scanned parameter is shown in its top-left corner.
This works for any analysis results that you can plot with their ``plot`` method, including spot diagrams
and Seidel coefficients.

.. code:: python

    with opsys.analyses.open_standard_spot() as an:
        an.settings(
            field=opsys.fields[1],
            ray_density=24,
        )
        zmx.parameter.actions.animate_analysis_scan(
            an,
            opsys.fields[1].y,
            0.0, 14.0,
            num=70,
            plot_kwargs={"cmap": "cet_CET_R2"},
        )

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        from pathlib import Path

        out_gif = Path("source/_static/animations/spot_diagram_light.gif")
        out_gif.parent.mkdir(parents=True, exist_ok=True)

        with opsys.analyses.open_standard_spot() as an:
            an.settings(
                field=opsys.fields[1],
                ray_density=24,
            )
            zmx.parameter.actions.animate_analysis_scan(
                an,
                opsys.fields[1].y,
                0.0, 14.0,
                num=70,
                save_gif=out_gif,
                plot_kwargs={"cmap": "cet_CET_R2"},
            )

    .. jupyter-execute::
        :hide-code:

        from IPython.display import display, IFrame

        display(IFrame(src="../_static/animations/spot_diagram_light.gif", width=832, height=480))

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        from pathlib import Path

        out_gif = Path("source/_static/animations/spot_diagram_dark.gif")
        out_gif.parent.mkdir(parents=True, exist_ok=True)

        with opsys.analyses.open_standard_spot() as an:
            an.settings(
                field=opsys.fields[1],
                ray_density=24,
            )
            zmx.parameter.actions.animate_analysis_scan(
                an,
                opsys.fields[1].y,
                0.0, 14.0,
                num=70,
                save_gif=out_gif,
                plot_kwargs={"cmap": "cet_CET_R2"},
            )

    .. jupyter-execute::
        :hide-code:

        from IPython.display import display, IFrame

        display(IFrame(src="../_static/animations/spot_diagram_dark.gif", width=832, height=480))

Unlike the other scan functions, this function stores nothing and returns ``None``. The results of
each step are discarded once they are drawn, so the memory use does not grow with the number of steps.
If you need the results of the scan, then use :func:`.scan_param_analysis` instead.

As with the other scan functions, there is also a delta variant, :func:`.animate_analysis_scan_delta`, which
scans the parameter relative to its current value:

.. code:: python

    with opsys.analyses.open_wavefront_map() as an:
        zmx.parameter.actions.animate_analysis_scan_delta(
            an,
            opsys.last_surface.thickness,
            "600 um",
        )

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        from pathlib import Path

        out_gif = Path("source/_static/animations/wavefront_map_light.gif")
        out_gif.parent.mkdir(parents=True, exist_ok=True)

        with opsys.analyses.open_wavefront_map() as an:
            zmx.parameter.actions.animate_analysis_scan_delta(
                an,
                opsys.last_surface.thickness,
                "600 um",
                save_gif=out_gif,
            )

    .. jupyter-execute::
        :hide-code:

        from IPython.display import display, IFrame

        display(IFrame(src="../_static/animations/wavefront_map_light.gif", width=832, height=480))

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        from pathlib import Path

        out_gif = Path("source/_static/animations/wavefront_map_dark.gif")
        out_gif.parent.mkdir(parents=True, exist_ok=True)

        with opsys.analyses.open_wavefront_map() as an:
            zmx.parameter.actions.animate_analysis_scan_delta(
                an,
                opsys.last_surface.thickness,
                "600 um",
                save_gif=out_gif,
            )

    .. jupyter-execute::
        :hide-code:

        from IPython.display import display, IFrame

        display(IFrame(src="../_static/animations/wavefront_map_dark.gif", width=832, height=480))

You can customize the animation with the following arguments:

- ``save_gif`` saves the animation as a GIF when the scan finishes. Give it the path of the file to save to,
  or ``True`` to automatically generate the file name in the current working directory. It is made from the
  ``name`` of the results (which you can set by passing ``name`` for the analysis' ``run`` method), or the name of
  the analysis if they have none, followed by "across" and the name of the scanned parameter.
- ``gif_frame_time`` sets the time, in seconds, that each frame of the saved GIF is shown for (default 0.1).
  Use a smaller value for a faster animation, for example ``gif_frame_time=0.05``.
- ``plot_kwargs`` forwards arguments to the ``plot`` method of the results at each step. For example, use
  ``plot_kwargs={"plot_type": "transverse"}`` to animate the transverse coefficients of a Seidel coefficients
  analysis.
- ``fig`` animates the results on an existing matplotlib figure, instead of a new one.
- ``block`` controls whether the function waits for you to close the figure window once the scan finishes.
  The window is closed automatically when you run in a Jupyter notebook with an inline plotting backend, where
  the final frame stays in the output of the cell instead.

If you close the figure window while the scan is running, then the scan ends early, and any GIF contains the
frames up until that point.

Live animation of a detector viewer scan
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The data that a detector viewer shows comes from the last non-sequential ray trace that was executed, so the
ray trace must run again at each step of a scan, for the results to reflect the new parameter value. The
animation functions do this for you when you give them a detector viewer: they run the ray trace before the
analysis at each step. For these analyses only, they accept one more argument, ``ray_trace_kwargs``. This is a
dictionary of the arguments to forward to :meth:`.NscSystemTools.run_nsc_ray_trace`. Everything else, including
the delta variant, ``save_gif`` and ``gif_frame_time``, works as described above.

.. code:: python

    detector = opsys[14].infer_as("DetectorRectangle")

    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        # Move the detector +/- 2 mm through focus, tracing 100,000 rays per source at each step
        zmx.parameter.actions.animate_analysis_scan_delta(
            viewer,
            detector.z,
            "2 mm",
            ray_trace_kwargs={"num_rays_per_source": 100_000},
        )

If you leave out ``ray_trace_kwargs``, the ray trace still runs at each step, with its default arguments. It
does not show its own progress bar unless you set ``show_progress`` in ``ray_trace_kwargs``. Keep the default
``clear_detectors=True`` so that the data from each step is not added to that of the previous step. If the ray
trace, or analysis, fails at a step then an error is logged and that step is skipped.

If the ray trace saves its rays to a ZRD file, using its ``rayfile`` argument, then the viewer reads the data from
that file at each step, instead of from the detectors. You can then filter the rays by passing ``ray_filter``
as an additional keyword argument, which is forwarded to the viewer's ``run`` method.

Passing ``ray_trace_kwargs`` with any other kind of analysis raises a ``TypeError``.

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
