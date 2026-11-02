.. _physical_optics_propagation:

Physical optics propagation
===========================

Use :meth:`.SeqSystemAnalyses.open_physical_optics_propagation` or
:meth:`.SeqSystemAnalyses.run_physical_optics_propagation` for sequential
physical optics propagation (POP). Both return a dedicated
:class:`.PhysicalOpticsPropagationOutput`, with an owned grid, cached text,
beam widths, and available fiber-coupling and pilot-beam information.

.. code-block:: python

    with opsys.analyses.open_physical_optics_propagation() as pop:
        pop.settings(
            start_surf=1,
            end_surf="image",
            field=1,
            wave="primary",
            beam_type="gaussian_waist",
            waist_x="5 um",
            waist_y="5 um",
            x_sampling=256,
            y_sampling=128,
            x_width="0.1 mm",
            y_width="0.1 mm",
            zoom=1,
        )
        result = pop.run()

    # Parsed data, plotting, and text export remain available after closing POP.
    result.plot()
    X, Y = result.grid
    print(result.z, result.beam_width_x, result.fiber_coupling)

The ``grid`` property is an alias of ``mesh`` and returns the X/Y coordinate
mesh with shape ``(2, ny, nx)``. The selected irradiance, phase, or transfer
data is available as ``z`` with shape ``(ny, nx)``. All three arrays use
``[y, x]`` indexing, so ``X``, ``Y``, and ``result.z`` have matching shapes.
Coordinate bounds are available as ``xmin``, ``xmax``, ``ymin``, and ``ymax``;
these bounds and the coordinate mesh use lens units.

Like other 2D analysis outputs, POP results support PyVista surface plots through
:meth:`.PhysicalOpticsPropagationOutput.pvplot` and image export through
:meth:`.Output.save_pvplot`:

.. code-block:: python

    result.pvplot()
    result.save_pvplot("pop.png")

Settings are documented on :meth:`.PhysicalOpticsPropagationAnalysis.settings`,
:meth:`.PhysicalOpticsPropagationAnalysis.temp_settings`, and
:meth:`.PhysicalOpticsPropagationAnalysis.run`. Each method exposes the settings
as explicit, typed arguments. ``None`` retains the current value; ``False``,
zero, and empty strings are applied when supplied. Select an explicit
``beam_type`` to get overload-specific completion for its named beam arguments:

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
      - ``seed``, ``scale``
    * - ``file``
      - No named beam parameters; select the input with ``beam_file``.
    * - ``dll``
      - DLL-defined parameters supplied through ``beam_parameters``.

Beam radii, decenters, truncation apertures, and waist positions accept
quantities and otherwise use lens units. ``angle_x`` and ``angle_y`` are
far-field divergence half-angles in air; quantities are converted to degrees,
and bare numbers use degrees. ``order_x``, ``order_y``, and ``seed`` are
integers; ``scale`` is dimensionless. For example:

.. code-block:: python

    with pop.temp_settings(
        beam_type="gaussian_angle",
        angle_x="2 mrad",
        angle_y="3 mrad",
        decenter_x="10 um",
    ):
        result = pop.run()

These arguments are also available on the one-shot launchers. Invalid beam-type
and named-argument combinations are rejected before settings are changed.
On an already-open analysis, omitted named arguments leave the corresponding
native parameter unchanged.
Temporary settings and run-time overrides restore the original beam type
and parameters on exit. Locking a named beam update locks the composite
``beam_parameters`` setting.

One-shot launcher defaults
--------------------------

Unlike an already-open analysis, the one-shot
:meth:`.SeqAnalyses.run_physical_optics_propagation` and
:meth:`.SeqSystemAnalyses.run_physical_optics_propagation` methods apply explicit
defaults instead of inheriting saved analysis settings. With no arguments they
propagate a Gaussian-waist beam from surface 1 to the image surface using
field 1, the primary wavelength, a 256 by 256 sampling grid, and automatically
calculated initial array widths (``x_width="auto"`` and ``y_width="auto"``).
The beam has 5 micrometer waist radii,
zero decenter, no truncation aperture, and mode orders of zero. For generated
beams, omitted total power defaults to 1 in system source units. For
``beam_type="file"``, it defaults to ``"auto"``, which reads the total power
from the selected beam file instead.

The one-shot launchers infer normalization from the supplied values rather
than accepting ``use_total_power`` and ``use_peak_irradiance`` flags.
``peak_irradiance`` defaults to ``None``. A non-``None`` power or irradiance
requests its corresponding mode, including when the value is zero.
When both values are non-``None``, peak irradiance takes precedence, as in
OpticStudio. Explicitly passing ``total_power=None`` does not replace it
with the beam-type-specific default.

.. code-block:: python

    result = opsys.analyses.run_physical_optics_propagation(
        total_power=None,
        peak_irradiance="3 mW/mm^2",
    )

The default output is irradiance viewed along the beam, with linear scaling,
no display zoom, and a relative zero-phase threshold of 0.001. Polarization,
separate X/Y propagation, disk storage, fiber coupling, and beam-file saving
are disabled by default. ``output_beam_file`` defaults to ``None``.
Supply a filename to enable saving, or use ``output_beam_file=True`` to use
the lens filename with a ``.zbf`` suffix. Automatic naming requires a named
lens file; otherwise supply an explicit output filename.

Each built-in beam type has defaults only for the parameters it supports:
Gaussian divergence half-angles default to 1 degree, Gaussian-size-angle
radii to 10 micrometers, astigmatic waist positions to zero, and multimode
``seed`` and ``scale`` to 1. These physical length and angle defaults are
converted to the system/API units just like explicitly supplied quantities.
The overload signatures show the selected beam type's defaults.
The broad runtime signatures retain ``None`` for conditional named beam
arguments; there it means "use this beam type's default", not "reuse the
native parameter".

File- and DLL-specific inputs cannot be inferred: provide ``beam_file`` and,
where needed, DLL ``beam_parameters``. Fiber files and parameter mappings
also remain optional; supply them when enabling coupling to a custom receiving
mode. Override the array widths with positive lengths when automatic sizing
is not appropriate for the optical system.

``beam_file`` and ``fiber_file`` accept a filename or a path to an existing
file in the system's project directory or the Zemax data directory.
ZBF files use ``POP\BEAMFILES``; multimode beam files use the same folder
with the ``.zmm`` extension. Beam and fiber DLLs use ``DLL\PhysicalOptics``.
Bare filenames are looked up in the project first, then in the Zemax data
directory. Only the filename is passed to OpticStudio, so files outside
these folders are rejected, even when they exist. Invalid selections report
available files and suggest similar names. Empty strings are accepted for
unset selections, and inactive selections remain available for settings restoration.

``beam_parameters`` is no longer accepted by these methods for built-in beam
types. It is reserved for ``beam_type="dll"``, whose parameter names depend on
the selected DLL. DLL mappings accept native names or zero-based indices and
raw values in the DLL's own units; the wrapper cannot infer arbitrary DLL units.
Native DLL parameter discovery can fail for an incompatible DLL, in which case
the native error is surfaced rather than inventing a parameter schema.

The ``pop.beam_parameters`` property still exposes native numeric values for
inspection and settings serialization. Fiber parameters continue to use
``fiber_parameters``, with native names or zero-based indices and values in
the units defined by the fiber type. Length settings accept quantities and otherwise use
lens units; initial power uses system source units, irradiance uses source
units per square lens unit, and fiber tilts use degrees. The ``total_power``,
``peak_irradiance``, ``fiber_tilt_about_x``, and ``fiber_tilt_about_y`` properties
always return quantities in these units. Their setters, settings methods, and
one-shot launchers accept quantities, unit-bearing strings, or bare numbers in
the corresponding native units. For example:

.. code-block:: python

    pop.total_power = "2 mW"
    pop.peak_irradiance = "3 mW/mm^2"
    pop.fiber_tilt_about_x = "1 mrad"
    pop.fiber_tilt_about_y = "-1 mrad"

The fiber tilt settings were renamed from ``tilt_about_x`` and ``tilt_about_y``
to make their receiving-mode role explicit. The detector-analysis area-unit
setting does not change POP irradiance units. The start surface also accepts
``"entrance_pupil"``.

High sampling uses the same interface
-------------------------------------

Each sampling axis accepts a power of two from 32 through 1,073,741,824.
Integers and square strings such as ``"256x256"`` are accepted. If either axis
exceeds 16,384, the wrapper automatically uses ``RunHighSamplingPOP`` rather
than executing the ordinary analysis:

.. code-block:: python

    result = opsys.analyses.run_physical_optics_propagation(
        x_sampling=32768,
        y_sampling=32,
        end_surf=1,
        zoom=1,
    )
    assert result.metadata.high_sampling

.. warning::

    Large grids can require substantial memory, processing time, and temporary
    disk space. The API's maximum sampling is not a guarantee that a particular
    grid fits in memory. High-sampling results also require a text export.

The wrapper saves the effective settings to a temporary CFG, supplies sampling
overrides to the high-sampling API, checks its execution status, and parses its
text output before deleting temporary files. It does not reuse results from a
previous ordinary execution. Extended sampling is retained by JSON settings
export/import; saving it to an ordinary CFG raises an error because that format
cannot represent the extended sampling overrides.

Both backends expose the full numeric data as ``z``, indexed as ``z[y, x]`` with
shape ``(ny, nx)``. Native cross-section and enclosed-power display modes are
reset to a grid display before execution, and logarithmic display scaling is
reset to linear. The display-only options ``show_as``, ``contour_format``,
``plot_scale``, ``log_scale``, and ``row_or_column`` are not exposed by the
wrapper's settings or run methods. Apply NumPy operations to the returned
data for logarithmic scaling or cross-sections.
High-sampling grid coordinates and values have the precision of OpticStudio's text export,
and there is no underlying ``TheResults`` handle for those runs. Reported
statistics can be absent when the selected native text display omits them;
their properties explicitly return ``None`` in that case.

Coordinates are relative to the selected field's chief ray. Beam widths use
the second-moment definition and are distinct from pilot-beam sizes. Phase
data is in radians, relative to OpticStudio's pilot reference plane or sphere,
not absolute optical path; the output exposes available center phase and
reference radii (``None`` denotes a reference plane). Transfer-function displays
omit beam widths, which are then ``None``. For unpolarized input, OpticStudio can report zero phase even
when polarization propagation is enabled.

For one-shot launchers, use ``output_beam_file="my_beam.zbf"`` or
``output_beam_file=True`` to save complex beam data. ``None`` disables saving;
``False`` is not accepted. On an already-open analysis, continue to use
``save_output_beam=True`` together with an explicit ``output_beam_file``.
The output name must be a filename, not a path: OpticStudio
writes it in its POP beamfiles folder. ``save_beam_at_all_surfaces=True`` adds
surface-specific beam files. These user-requested files are not temporary
files and are not removed by the wrapper.
