.. _trace_seq_systems:

Sequential ray tracing
======================

Use the Single Ray Trace analysis to inspect one ray in detail, the batch ray
trace tool for many intercepts at one surface, and the full-path helper when
you need the intermediate ray coordinates.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    import matplotlib.pyplot as plt
    import numpy as np

    zmx.auto_configure(
        theme=None,
        log_level="WARNING",
        pyvista_jupyter_backend="html",
    )
    zos = zmx.launch_zos()

The examples use the Cooke objective shipped with OpticStudio.

.. jupyter-execute::

    opsys = zos.load_seq_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

Inspect a single ray
--------------------

The :meth:`.SeqSystemAnalyses.run_single_ray_trace` method returns real and
paraxial ray data. Set the field, wavelength, and normalized pupil coordinates
explicitly to make the traced ray unambiguous. ``use_global=True`` expresses
intercepts in a common coordinate system rather than each surface's local frame.

.. jupyter-execute::

    single = opsys.analyses.run_single_ray_trace(
        field=1,
        wave="primary",
        px=0,
        py=0.8,
        ray_trace_type="DirectionCosines",
        use_global=True,
    )
    real = single.real_ray_data
    paraxial = single.paraxial_ray_data

    print("Available columns:", real.dtype.names)
    print("Surface numbers:", real.surf)
    print(f"Image ray height: {real[-1].y:.5f~P}")
    print("Incidence angles:", real["angle"].to("deg"))

Both arrays support slicing, named columns, and Boolean masks. In
``"DirectionCosines"`` mode, the real-ray data also include surface normals,
incidence angles, and path lengths. Undefined values, such as incidence at an
infinite-distance object, can be ``NaN``; exclude them before reductions.

.. jupyter-execute::

    oblique = real[
        (real.surf > opsys.object_surface.number)
        & (real.surf < opsys.image_surface.number)
        & (np.abs(real.angle) > zmx.Quantity(5, "deg"))
    ]
    print("Surfaces with incidence above 5 degrees:", oblique.surf)

The built-in plot method accepts pairs of column names. Here it shows the
incidence angle at each surface.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        single.plot(plot_type=("surf", "angle"), title="Incidence along a marginal ray");

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        single.plot(plot_type=("surf", "angle"), title="Incidence along a marginal ray");

Use ``field="arbitrary"`` with ``hx`` and ``hy`` to specify a normalized field
point directly. Other trace types expose different columns: ``"TangentAngle"``
returns ray tangents, while ``"YmUmYcUc"`` exposes ``marginal_chief_data`` rather
than real and paraxial ray arrays.

Batch-trace a pupil
-------------------

The :meth:`.SeqSystemTools.run_batch_ray_trace` method traces many rays to one
destination surface. By default, it uses normalized pupil coordinates and
returns intercepts at IMAGE. The following code samples a circular pupil for
the largest Y field at every system wavelength.

.. jupyter-execute::

    coordinate = np.linspace(-0.95, 0.95, 41)
    pupil_x, pupil_y = np.meshgrid(coordinate, coordinate)
    in_pupil = pupil_x**2 + pupil_y**2 <= 0.95**2
    px, py = pupil_x[in_pupil], pupil_y[in_pupil]

    batch = opsys.tools.run_batch_ray_trace(
        field=opsys.fields.maximum_y,
        wave="all",
        end_surf="image",
        px=px,
        py=py,
    )
    hits = batch[opsys.primary_wavelength]
    print("Rays at the primary wavelength:", hits.size)
    print("Wavelength keys:", list(batch.data))

``px`` and ``py`` must have matching shapes; supply paired coordinate arrays
rather than relying on NumPy broadcasting. Wavelength and field numbers are
1-based. Surface numbers are 0-based.

Results are grouped by wavelength name in ``batch.data``. Index with a
wavelength object or its name; ``batch["*"]`` returns only the **first**
wavelength, not a combination of all wavelengths.

Read and filter intercepts
~~~~~~~~~~~~~~~~~~~~~~~~~~

The returned :class:`.StructuredBatchRayTraceData` is a structured NumPy array.
Columns are available through either attribute or dictionary-style access.

.. jupyter-execute::

    print("First five X coordinates:", hits.x[:5].to("mm"))
    print("First five Y coordinates:", hits["y"][:5].to("mm"))
    print("Direction cosines:", hits.n[:5])

    raw_hits = np.asarray(hits)
    print("Raw X values, in lens units:", raw_hits["x"][:5])

    good = (hits.error_code == 0) & (hits.vignette_code == 0)
    selected_hits = hits[
        good
        & ((np.abs(px) > 0.7) | (np.abs(py) > 0.7))
        & (hits.x > zmx.Quantity(0, "mm"))
    ]
    print("Successful, unvignetted rays:", np.count_nonzero(good))
    print("Selected outer-pupil rays on the right:", selected_hits.size)

``error_code`` and ``vignette_code`` are integer codes, **not bit flags**.
A zero code indicates success or no vignetting, respectively. Check both
before calculating spot statistics. The mask above combines trace validity,
input pupil coordinates, and an output intercept condition.

Plot wavelength-dependent image intercepts relative to the primary-wavelength
centroid. Each wavelength needs its own validity mask.

.. jupyter-execute::

    center_x = hits.x[good].mean()
    center_y = hits.y[good].mean()

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        fig, ax = plt.subplots(figsize=(6, 5), layout="constrained")
        for name, data in batch.data.items():
            valid = (data.error_code == 0) & (data.vignette_code == 0)
            ax.scatter(
                (data.x[valid] - center_x).to("um").m,
                (data.y[valid] - center_y).to("um").m,
                s=4, alpha=0.5, label=name,
            )
        ax.set(
            xlabel="X from primary centroid [um]",
            ylabel="Y from primary centroid [um]",
            title="Image intercepts across wavelengths",
            aspect="equal",
        )
        ax.legend()
        ax.grid(alpha=0.3)
        plt.show()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        fig, ax = plt.subplots(figsize=(6, 5), layout="constrained")
        for name, data in batch.data.items():
            valid = (data.error_code == 0) & (data.vignette_code == 0)
            ax.scatter(
                (data.x[valid] - center_x).to("um").m,
                (data.y[valid] - center_y).to("um").m,
                s=4, alpha=0.5, label=name,
            )
        ax.set(
            xlabel="X from primary centroid [um]",
            ylabel="Y from primary centroid [um]",
            title="Image intercepts across wavelengths",
            aspect="equal",
        )
        ax.legend()
        ax.grid(alpha=0.3)
        plt.show()

Launch rays directly
~~~~~~~~~~~~~~~~~~~~~

Set ``pupil=False`` to supply starting coordinates and direction cosines
instead of field and pupil coordinates. This is useful for tracing part of a
system. Coordinates are local to ``start_surf``; returned intercepts are local
to ``end_surf``.

.. jupyter-execute::

    angles = np.deg2rad(np.linspace(-2, 2, 9))
    zeros = np.zeros(angles.size)
    direct = opsys.tools.run_batch_ray_trace(
        pupil=False,
        wave="primary",
        start_surf=opsys.last_surface,
        end_surf="image",
        x=0.0, y=0.0, z=0.0,
        l=zeros, m=np.sin(angles), n=np.cos(angles),
    )
    direct_hits = direct["*"]
    print("Image Y coordinates for a direct fan:", direct_hits.y)

The position components must have matching shapes, as must the direction
components. Here, one starting point is traced in nine directions. Use
unit-bearing quantities for physical coordinates when they are not in lens
units. Direction cosines are dimensionless and should form unit vectors.
Set ``polarization=True`` when you need polarized tracing; those results also
provide complex ``ex``, ``ey``, and ``ez`` columns.

Follow complete ray paths
-------------------------

The :meth:`.SeqSystemTools.run_full_sequential_ray_path` helper accepts the same
tracing arguments. It runs a batch trace to each intermediate surface and
stitches the intercepts into paths in **global coordinates**. Use it for path
inspection and layout overlays; use a single batch trace when you only need one
surface.

.. jupyter-execute::

    fan_y = np.linspace(-0.95, 0.95, 21)
    paths = opsys.tools.run_full_sequential_ray_path(
        field=1,
        wave="primary",
        px=np.zeros_like(fan_y),
        py=fan_y,
    )
    rays = paths.ray_data
    segments = paths.data

    print("Rays:", rays.num_rays)
    print("Segments per ray:", rays.num_segs_per_ray)
    print("First ray's global Z coordinates:", rays[0].z)
    print("First five segment Y coordinates:", segments.y[:5])

``paths.data`` flattens all ray segments. ``paths[0]`` or ``rays[0]`` instead
returns the first complete path. The helper truncates a path before the first
failed or vignetted intercept; not every ray necessarily reaches IMAGE.
Inspect ``paths.per_surface_results`` for the original error and vignette codes.

Select complete rays using a condition on an intermediate intercept. The
following selection keeps rays whose height at the STOP exceeds 3 mm.

.. jupyter-execute::

    marginal_rays = rays.rays_where(
        lambda data: (
            (data.hit_obj == opsys.stop_surface.number)
            & (np.abs(data.y) > zmx.Quantity(3, "mm"))
        )
    )
    print("Rays selected at the STOP:", marginal_rays.num_rays)

The selection tests the STOP surface number in ``hit_obj``. Reuse the selected
paths in :meth:`.SeqSystem.draw` without tracing again.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.draw(
            rays=marginal_rays,
            ray_color_by="segment",
            mark_ray_intercepts=True,
            title="Marginal rays selected at the STOP",
        );

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.draw(
            rays=marginal_rays,
            ray_color_by="segment",
            mark_ray_intercepts=True,
            title="Marginal rays selected at the STOP",
        );

For a memory-efficient selection, use ``rays.each_ray_where(predicate)`` to
iterate over matching ray views. ``rays.rays_where(predicate)`` creates a new
collection containing copies of their segment data.
