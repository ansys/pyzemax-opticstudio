.. _running_analyses:

Running Analyses
================

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    zmx.auto_configure()

    import matplotlib.pyplot as plt
    plt.rcParams["figure.figsize"] = (12, 9)

    zos = zmx.launch_zos()

Once you have an application running and a system loaded, you can start running analyses and
extracting results. The simplest way to execute analyses in PyZemax is to use the "one-shot"
run methods provided by the ``opsys.analyses`` interface. These methods will, in a single call,
open the analysis, set the settings you provide as arguments (leaving any unspecified settings
at their defaults), run the analysis, extract the results, and return them in a Pythonic object
allowing easy access to the data and automatic plotting where applicable.

For the examples on this page, we will load a Double Gauss sample system:

.. jupyter-execute::

    opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 Degree Field.zmx")

FFT-MTF
-------

Simply execute an FFT-MTF analysis with a specified sampling, leaving all other settings at their
defaults, and get the results back in a convenient object:

.. jupyter-execute::

    out = opsys.analyses.run_fft_mtf(sampling="256x256")
    # Automatically plot the results
    out.plot();

Lateral Color
-------------

.. jupyter-execute::

    out = opsys.analyses.run_lateral_color(all_waves=True)
    # Automatically plot the results
    out.plot();

Field Curvature and Distortion
------------------------------

.. jupyter-execute::

    out = opsys.analyses.run_field_curvature_and_distortion()
    # Automatically plot the results
    out.plot();

Wavefront Map
-------------

Where appropriate, PyZemax objects can be used as arguments to some analysis settings. For example,
here we use a :class:`.Field` object to specify the field for a wavefront map analysis; in this case
we used the convenience property :attr:`.SystemFields.maximum_mag` to specify the field with the
maximum magnitude in the system.

.. jupyter-execute::

    # The default wavelength is automatically set to the primary wavelength for this analysis
    out = opsys.analyses.run_wavefront_map(field=opsys.fields.maximum_mag)
    # Automatically plot the results
    out.plot();
