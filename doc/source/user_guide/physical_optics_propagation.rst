.. _physical_optics_propagation:

Physical optics propagation
===========================

Use :meth:`.SeqSystemAnalyses.run_physical_optics_propagation` to propagate a
beam through a sequential system. Like the helpers in :doc:`running_analyses`,
it opens the analysis, applies settings, extracts the results, and closes it.
The examples below use the **Basic Propagation.zmx** sample.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    import matplotlib.pyplot as plt

    zmx.auto_configure(theme=None, log_level="WARNING")
    zos = zmx.launch_zos()

Run and inspect results
-----------------------

Start with a Gaussian-waist beam. Lengths accept quantities or unit-bearing
strings; bare numbers use the system's lens units.

.. jupyter-execute::

    opsys = zos.load_seq_sample(r"Physical Optics\Basic Propagation.zmx")
    result = opsys.analyses.run_physical_optics_propagation(
        beam_type="gaussian_waist", waist_x="50 um", waist_y="50 um",
        zoom=4,  # show the beam profile more clearly
    )

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        fig, _ = result.plot(show=False)
        fig.set_size_inches(8, 6)

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        fig, _ = result.plot(show=False)
        fig.set_size_inches(8, 6)

The :class:`.PhysicalOpticsPropagationOutput` owns its data, so it remains
usable after the analysis closes. ``grid`` (also called ``mesh``) contains the
X/Y coordinates; ``z`` contains irradiance, phase, or transfer data.

.. jupyter-execute::

    X, Y = result.grid
    print("Coordinates:", X.shape, Y.shape, "Data:", result.z.shape)
    print("Beam widths:", result.beam_width_x, result.beam_width_y)

Arrays use ``[y, x]`` indexing and carry units. Coordinates and bounds
(``xmin``, ``xmax``, ``ymin``, ``ymax``) use lens units; irradiance uses source
units per square lens unit, independently of detector-analysis area units.
Beam widths are second-moment widths. Phase is relative to the pilot reference
plane or sphere, not absolute optical path.

The pilot beam data is accessed through the :attr:`.PhysicalOpticsPropagationOutput.pilot_beams` property. If the
propagation was separated into x, y directions, the pilot beams for each direction are available individually through
the ``"x"`` and ``"y"`` keys, respectively. Otherwise, a single ``"beam"`` key contains the pilot beam data.

.. jupyter-execute::

    pilot_beams = result.pilot_beams
    print("Pilot beams dict:", pilot_beams)
    pilot_beams.get("beam").print()

Configure propagation at a surface
----------------------------------

Each surface exposes its Physical Optics tab through
:attr:`.Surface.physical_optics_settings`, a
:class:`.PhysicalOpticsSurfaceSettings` instance. These settings are distinct
from the analysis's initial beam settings.

.. code-block:: python

    pop = opsys[1].physical_optics_settings
    pop.resample = True
    pop.auto_resample = False
    pop.sampling_x = 256
    pop.sampling_y = 512
    pop.width_x = "2 mm"
    pop.width_y = "3 mm"
    pop.pilot_radius_mode = "user"
    pop.pilot_radius_x = "100 mm"
    pop.pilot_radius_y = 0  # Infinite phase radius

Sampling counts are powers of two from 32 through 16384, not ZOS-API enum indices.
Widths and pilot radii return quantities in the owning system's lens units.
Bare numbers use those units, and a zero pilot radius denotes infinity.
The radius modes are ``"best_fit"`` (recommended), ``"shorter"``, ``"longer"``,
``"x"``, ``"y"``, ``"plane"``, and ``"user"``.

Enable ``resample`` before enabling ``auto_resample``. To assign manual
sampling counts or widths, enable ``resample`` and disable ``auto_resample``
first. To assign pilot radii, select ``pilot_radius_mode = "user"`` first.
Writes to disabled controls raise an error instead of being silently ignored.

``use_rays`` enables ray-based propagation to the next surface; OpticStudio
ignores resampling in that case. ``auto_resample`` refits the pilot beam and
chooses new widths without changing the sampling counts. ``rescale_beam`` uses
ray data to scale the beam; it is the inverse of the ZOS-API
``DoNotRescaleBeamSizeUsingRayData`` flag.

Other options include ``use_angular_spectrum`` to force constant-width angular
spectrum propagation, ``recompute_pilot_beam`` to refit after a beam-altering
surface, and ``use_x_axis_reference`` to align the transfer-function ray grid
with the X-axis instead of the Y-axis. ``draw_beam`` draws a saved ZBF file in
shaded model layouts instead of the surface, when a file with the lens name
and four-digit surface-number suffix exists.

Choose a beam distribution
---------------------------

Select ``beam_type`` for completion of its named arguments. Length arguments
accept quantities; divergence half-angles and ``fiber_tilt_about_x/y`` accept
angles, with bare numbers interpreted as degrees. Mode orders and ``seed``
are integers; ``scale`` is dimensionless.

.. list-table:: Named beam arguments
    :header-rows: 1
    :widths: 25 75

    * - Beam type
      - Arguments
    * - ``gaussian_waist``
      - ``waist_x``, ``waist_y``, ``decenter_x``, ``decenter_y``,
        ``aperture_x``, ``aperture_y``, ``order_x``, ``order_y``
    * - ``gaussian_angle``
      - ``angle_x``, ``angle_y``, ``decenter_x``, ``decenter_y``
    * - ``gaussian_size_angle``
      - ``size_x``, ``size_y``, ``angle_x``, ``angle_y``, ``decenter_x``, ``decenter_y``
    * - ``top_hat``
      - ``waist_x``, ``waist_y``, ``decenter_x``, ``decenter_y``
    * - ``astigmatic_gaussian``
      - ``waist_x``, ``waist_y``, ``waist_position_x``, ``waist_position_y``,
        ``decenter_x``, ``decenter_y``
    * - ``multimode``
      - ``beam_file``, ``seed``, ``scale``
    * - ``file``
      - ``beam_file``; no named beam parameters
    * - ``dll``
      - ``beam_file`` and DLL-defined ``beam_parameters``

These tabs illustrate beam distributions on the same system; the file-backed examples use standard Zemax
sample files.

.. tab-set::

    .. tab-item:: Gaussian waist

        .. jupyter-execute::

            waist = opsys.analyses.run_physical_optics_propagation(
                beam_type="gaussian_waist",
                waist_x="50 um", waist_y="50 um",
                order_x=3, order_y=2,
                zoom=4,
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = waist.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = waist.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: Gaussian angle

        .. jupyter-execute::

            angle = opsys.analyses.run_physical_optics_propagation(
                beam_type="gaussian_angle", angle_x="2 mrad", angle_y="3 mrad", zoom=4,
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = angle.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = angle.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: Gaussian size and angle

        ``size_x/y`` specify the initial radius, not the waist radius.

        .. jupyter-execute::

            size_angle = opsys.analyses.run_physical_optics_propagation(
                beam_type="gaussian_size_angle",
                size_x="50 um", size_y="50 um",
                angle_x="2 mrad", angle_y="2 mrad",
                x_sampling=512, y_sampling=512,
                zoom=4,
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = size_angle.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = size_angle.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: Top hat

        ``waist_x/y`` specify the beam half-widths.

        .. jupyter-execute::

            top_hat = opsys.analyses.run_physical_optics_propagation(
                beam_type="top_hat", waist_x="50 um", waist_y="50 um", zoom=2,
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = top_hat.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = top_hat.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: Astigmatic Gaussian

        The two axes can have different waist radii and positions.

        .. jupyter-execute::

            astigmatic = opsys.analyses.run_physical_optics_propagation(
                beam_type="astigmatic_gaussian",
                waist_x="50 um", waist_y="65 um",
                waist_position_x="-1 mm",
                zoom=4,
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = astigmatic.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = astigmatic.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: Beam file

        A ZBF supplies the complex field and its sampling. Total power defaults
        to ``"auto"``, preserving the power read from the file.

        .. jupyter-execute::

            from_file = opsys.analyses.run_physical_optics_propagation(
                beam_type="file", beam_file="test_one_64.zbf",
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = from_file.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = from_file.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: Multimode

        Select a mode-definition file; ``seed`` and ``scale`` control its
        randomization and transverse scale. This file uses 1 mm waist radii,
        so set wider array extents and keep ``zoom=1`` to show the whole ring.

        .. jupyter-execute::

            multimode = opsys.analyses.run_physical_optics_propagation(
                beam_type="multimode", beam_file="donut.zmm",
                seed=1, scale=1.0,
                x_width="4 mm", y_width="4 mm",
            )

        .. container:: only-light

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_light_theme()
                fig, _ = multimode.plot(show=False)
                fig.set_size_inches(8, 6)

        .. container:: only-dark

            .. jupyter-execute::
                :hide-code:

                zmx.env.use_dark_theme()
                fig, _ = multimode.plot(show=False)
                fig.set_size_inches(8, 6)

    .. tab-item:: DLL

        DLL availability and compatibility depend on the installation. List
        the installed plugins before selecting one:

        .. jupyter-execute::

            with opsys.analyses.open_physical_optics_propagation() as pop:
                print(pop.get_beam_files("dll"))

        After installing a compatible plugin, run it by filename:

        .. code-block:: python

            dll = opsys.analyses.run_physical_optics_propagation(
                beam_type="dll", beam_file="my_beam.dll",
            )

        Only DLL beams accept ``beam_parameters`` mappings. Keys are native
        parameter names or zero-based indices; values use the DLL's own units.
        Inspect ``pop.beam_parameters`` after selecting a compatible DLL.
        Incompatible plugins can raise native errors during parameter discovery
        or execution; these errors are not suppressed.

``beam_file`` and ``fiber_file`` accept names or paths in the project's or
Zemax data directory's ``POP\BEAMFILES`` folder (ZBF/ZMM) or
``DLL\PhysicalOptics`` folder (DLL). Bare names are searched in the project
first; files outside these folders are rejected. Use
:meth:`.PhysicalOpticsPropagationAnalysis.get_beam_files` and
:meth:`.PhysicalOpticsPropagationAnalysis.get_fiber_files` to discover choices. If
logging is enabled, these discoveries are also reported there when changing the beam
or fiber type in the analysis settings:

.. code-block:: python

    with opsys.analyses.open_physical_optics_propagation() as pop:
        pop.beam_type = "file"
        pop.beam_type = "multimode"
        pop.fiber_type = "dll"

.. jupyter-execute::
    :hide-code:

    with zmx.temp_log_level("DETAIL"):
        with opsys.analyses.open_physical_optics_propagation() as pop:
            pop.beam_type = "file"
            pop.beam_type = "multimode"
            pop.fiber_type = "dll"

Defaults, power, and reusable settings
--------------------------------------

The one-shot helper defaults to a 256 by 256 irradiance grid, automatically
calculated array widths, surface 1 to the image surface, field 1, and the
primary wavelength. Generated beams default to total power 1 in source units;
file beams read their power from the file. To normalize by peak irradiance:

.. jupyter-execute::

    normalized = opsys.analyses.run_physical_optics_propagation(
        total_power=None, peak_irradiance="3 mW/mm^2",
    )
    print(normalized.peak_irradiance)

A non-``None`` power or irradiance enables its normalization mode, including
zero. Peak irradiance takes precedence when both are supplied. Beam-type-specific
defaults are documented on :meth:`.SeqSystemAnalyses.run_physical_optics_propagation`.

For repeated runs, keep an analysis open. :meth:`.PhysicalOpticsPropagationAnalysis.settings`
keeps updates; :meth:`.PhysicalOpticsPropagationAnalysis.temp_settings` and
:meth:`.PhysicalOpticsPropagationAnalysis.run` restore overrides on exit.
Here, the temporary beam type returns to Gaussian waist:

.. jupyter-execute::

    with opsys.analyses.open_physical_optics_propagation() as pop:
        pop.settings(beam_type="gaussian_waist", waist_x="50 um", waist_y="50 um")
        with pop.temp_settings(beam_type="gaussian_angle", angle_x="2 mrad", angle_y="3 mrad"):
            temporary = pop.run()
        print("Restored beam type:", pop.beam_type)

On an open analysis, ``None`` leaves a setting unchanged; the one-shot helper
instead supplies explicit defaults. Named beam arguments reject incompatible
beam types. Power, irradiance, and fiber-tilt properties return quantities;
``beam_parameters`` and ``fiber_parameters`` expose native numeric mappings.

Computing fiber coupling
------------------------

On the one-shot helpers, select a non-``None`` ``fiber_type`` to enable
receiving-mode overlap calculations. Omitting it, or passing ``None``,
disables fiber coupling.

Receiving fibers use the same named arguments as the corresponding beam type,
prefixed with ``fiber_``. For example:

.. code-block:: python

    coupled = opsys.analyses.run_physical_optics_propagation(
        beam_type="gaussian_angle", angle_x="2 mrad", angle_y="3 mrad",
        fiber_type="gaussian_waist",
        fiber_waist_x="3 um", fiber_waist_y="3 um",
    )

Fiber lengths and angles follow the same unit conversion rules as beam arguments;
``fiber_order_x/y`` are integers. Multimode is beam-only. Existing
``fiber_parameters`` mappings remain supported for native numeric parameters,
but cannot be combined with named fiber arguments in the same call. DLL fiber
parameters remain plugin-defined.

The generated overloads provide completion for each beam/fiber combination.
For the one-shot helpers, the ``fiber_type=None`` overload exposes no other
fiber options. An already-open analysis still uses ``compute_fiber_coupling``
to control coupling independently of its stored fiber settings; omitting that
flag retains its current value, and ``False`` exposes no fiber options.

.. list-table:: Named fiber arguments
    :header-rows: 1
    :widths: 25 75

    * - Fiber type
      - Arguments
    * - ``gaussian_waist``
      - ``fiber_waist_x``, ``fiber_waist_y``, ``fiber_decenter_x``, ``fiber_decenter_y``,
        ``fiber_aperture_x``, ``fiber_aperture_y``, ``fiber_order_x``, ``fiber_order_y``
    * - ``gaussian_angle``
      - ``fiber_angle_x``, ``fiber_angle_y``, ``fiber_decenter_x``, ``fiber_decenter_y``
    * - ``gaussian_size_angle``
      - ``fiber_size_x``, ``fiber_size_y``, ``fiber_angle_x``, ``fiber_angle_y``,
        ``fiber_decenter_x``, ``fiber_decenter_y``
    * - ``top_hat``
      - ``fiber_waist_x``, ``fiber_waist_y``, ``fiber_decenter_x``, ``fiber_decenter_y``
    * - ``astigmatic_gaussian``
      - ``fiber_waist_x``, ``fiber_waist_y``, ``fiber_waist_position_x``, ``fiber_waist_position_y``,
        ``fiber_decenter_x``, ``fiber_decenter_y``
    * - ``file``
      - ``fiber_file``; no named fiber parameters
    * - ``dll``
      - ``fiber_file`` and DLL-defined ``fiber_parameters``

Each example below propagates a Gaussian-waist beam with 50 micrometer waist
radii and prints its coupling to a different receiving mode. ``System`` is
the system transmission efficiency, ``Receiver`` is the receiving-mode overlap,
and ``Coupling`` is their product.

.. tab-set::

    .. tab-item:: Gaussian waist

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                waist_x="50 um", waist_y="50 um",
                fiber_type="gaussian_waist",
                fiber_waist_x="50 um", fiber_waist_y="50 um",
            )
            out.fiber_coupling.print()

    .. tab-item:: Gaussian angle

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                waist_x="50 um", waist_y="50 um",
                fiber_type="gaussian_angle",
                fiber_angle_x="20 mrad", fiber_angle_y="20 mrad",
            )
            out.fiber_coupling.print()

    .. tab-item:: Gaussian size and angle

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                waist_x="50 um", waist_y="50 um",
                fiber_type="gaussian_size_angle",
                fiber_size_x="50 um", fiber_size_y="50 um",
                fiber_angle_x="20 mrad", fiber_angle_y="20 mrad",
            )
            out.fiber_coupling.print()

    .. tab-item:: Top hat

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                waist_x="50 um", waist_y="50 um",
                fiber_type="top_hat",
                fiber_waist_x="50 um", fiber_waist_y="50 um",
            )
            out.fiber_coupling.print()

    .. tab-item:: Astigmatic Gaussian

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                waist_x="50 um", waist_y="50 um",
                fiber_type="astigmatic_gaussian",
                fiber_waist_x="50 um", fiber_waist_y="100 um",
                fiber_waist_position_x="-1 mm",
            )
            out.fiber_coupling.print()

    .. tab-item:: Beam file

        Use the standard ZBF sample as the receiving mode.

        .. jupyter-execute::

            out = opsys.analyses.run_physical_optics_propagation(
                waist_x="50 um", waist_y="50 um",
                fiber_type="file", fiber_file="test_one_64.zbf",
            )
            out.fiber_coupling.print()

Saving and high sampling
-------------------------

The one-shot helper saves a ZBF when ``output_beam_file`` is a filename.
``True`` uses the lens filename with a ``.zbf`` suffix; ``None`` disables saving.
OpticStudio writes these files in its POP beam files folder. On an open analysis,
also set ``save_output_beam=True``. ``save_beam_at_all_surfaces=True`` adds
surface-specific files. Saving examples are not executed here, to avoid
overwriting user beam files.

.. code-block:: python

    opsys.analyses.run_physical_optics_propagation(output_beam_file="my_beam.zbf")

Sampling accepts powers of two from 32 through 1,073,741,824. If either axis
exceeds 16,384, the same interface automatically uses ``RunHighSamplingPOP``:

.. code-block:: python

    high = opsys.analyses.run_physical_optics_propagation(
        x_sampling=32768, y_sampling=32, end_surf=1,
    )

.. warning::

    Large grids require substantial memory, time, and temporary disk space.
    High-sampling results use text-export precision and have no ``TheResults``
    handle. Extended sampling survives JSON settings export/import, but cannot
    be saved in an ordinary CFG file.

Both backends return full grids. Native cross-section displays are reset to a
grid display and logarithmic scaling to linear; use NumPy slicing or
``result.plot(log=True)`` for visualization. Results also support
:meth:`.PhysicalOpticsPropagationOutput.pvplot` for 3D surfaces, cached text
through ``retrieve_results_text()``, and available pilot-beam and fiber-coupling data.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    plt.close("all")
    zos.close()
