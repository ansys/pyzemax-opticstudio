.. _trace_nsc_systems:

Non-sequential ray tracing
==========================

Use :meth:`.NscSystemTools.run_nsc_ray_trace` to populate detectors, save ray
trees to a Zemax Ray Database (ZRD), or investigate a few explicit rays.
Source arrays provide an efficient way to trace regular spatial patterns.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    import ansys.zemax.opticstudio as zmx
    from ansys.zemax.opticstudio.enums.tracing import RayStatus
    import matplotlib.pyplot as plt
    import numpy as np

    zmx.auto_configure(
        theme=None,
        log_level="WARNING",
        pyvista_jupyter_backend="html",
    )
    zos = zmx.launch_zos()

Set up a tracing model
----------------------

A point source illuminates a plane-parallel N-BK7 window and an absorbing
screen. Splitting rays at the window produces transmitted and reflected
branches, including weak paths that reach the screen after internal reflections.

.. jupyter-execute::

    opsys = zos.make_new_system("nsc", "Window ray tracing")
    source = opsys.append(
        "SourcePoint", key="source",
        cone_angle="12 deg", power="1 W", wave_number=1,
        num_analysis_rays=4000, num_layout_rays=25,
    )
    window = opsys.append(
        "StandardLens", key="window",
        z="10 mm", thickness="3 mm",
        front_radius=float("inf"), back_radius=float("inf"),
        front_mech_sdia="12 mm", back_mech_sdia="12 mm",
        front_clear_sdia="12 mm", back_clear_sdia="12 mm",
        material="N-BK7",
    )
    screen = opsys.append(
        "DetectorRectangle", key="screen",
        z="50 mm", x_half_width="12 mm", y_half_width="12 mm",
        num_x_pixels=64, num_y_pixels=64,
        material="ABSORB",
    )

Save the model before writing ray files. A temporary directory keeps these
examples separate from installed samples and existing results. Use a persistent
directory for results that you want to keep.

.. jupyter-execute::

    from pathlib import Path
    from tempfile import TemporaryDirectory

    workdir = TemporaryDirectory(prefix="pyzemax-rays-")
    opsys.save(Path(workdir.name) / "window.zmx");

Choose tracing options
-----------------------

A trace without ``rayfile`` updates detector data without retaining every ray
path. It returns execution metadata rather than a ray array.

.. jupyter-execute::

    detector_trace = opsys.tools.run_nsc_ray_trace(
        num_rays_per_source={"source": 4000, "*": 0},
        use_pol=True,
        split_rays=True,
        scatter_rays=False,
        clear_detectors=True,
        ignore_err=False,
        show_progress=False,
    )
    print("Power reaching the screen:", screen.extract_flux_data("flux").sum())

.. list-table::
    :header-rows: 1
    :widths: 30 70

    * - Option
      - Purpose
    * - ``num_rays_per_source``
      - Temporarily override analysis ray counts with an integer or an
        alias-to-count mapping. ``"*"`` supplies a count for other sources.
    * - ``use_pol``
      - Include polarization-dependent interface transmission and reflection.
    * - ``split_rays``
      - Follow reflected and transmitted branches. Also enables polarization.
    * - ``scatter_rays``
      - Enable scattering configured on the model's faces.
    * - ``clear_detectors``
      - Clear detector data before tracing; defaults to ``True``. Disable only
        for intentional accumulation.
    * - ``ignore_err``
      - Set to ``False`` while developing a model so tracing errors are not ignored.

These settings control the trace, not just its display. Keep the physics options
consistent when comparing power between runs. Layout ray counts are separate
from the analysis ray counts used here.

Save and read a ZRD file
------------------------

Use ``rayfile=True`` for a ZRD named after the lens file, a filename string for a
custom name, or :class:`.ZRDFileOption` to also choose the format. Filenames must
not contain a directory component; the ZRD is written beside the lens file.
An existing file with the same name can be overwritten.

.. jupyter-execute::

    saved = opsys.tools.run_nsc_ray_trace(
        rayfile=zmx.ZRDFileOption("window_rays.zrd", "UFD"),
        split_rays=True,
        ignore_err=False,
        show_progress=False,
    )
    rays = saved.read_all_rays()
    data = rays.data

    print("ZRD filename:", saved.zrd_file.name)
    print("Launched ray trees:", rays.num_rays)
    print("Stored segments:", data.size)
    print("Columns:", data.dtype.names)

``"UFD"`` stores uncompressed full data. ``"CFD"`` compresses full data, while
``"CBD"`` stores basic data only. Full data include direction cosines, face
numbers, normals, electric fields, and path lengths in addition to the basic
positions, power, and status information.
Compressed formats use single-precision floating-point data; use ``"UFD"``
when double precision is required.

A ray collection contains one tree per launched ray, not one row per branch.
``rays[0]`` returns every segment of the first tree, while ``rays.data`` flattens
all trees into one structured array. Coordinates are global.

.. jupyter-execute::

    first_tree = rays[0]
    print("First tree's object encounters:", first_tree.hit_obj)
    print("First five X coordinates:", data["x"][:5].to("mm"))
    print("First five direction cosines:", data.n[:5])

    raw_data = np.asarray(data)
    print("Raw power values, in storage units:", raw_data["intensity"][:5])

Filter segments with combined masks
-----------------------------------

ZRD ``status`` values are combinations of :class:`.RayStatus` flags. Test for
the presence of a flag with ``&``, not equality: a segment can be both
transmitted and reflected, or terminated with other flags set.

The following mask selects error-free detector crossings in a 3 mm radius.
This screen is centered on the global Z axis, so global X and Y coordinates
also describe its transverse coordinates.

.. jupyter-execute::

    no_error = (data.status & int(RayStatus.RayError)) == 0
    on_screen = data.hit_obj == screen.number
    in_center = np.hypot(data.x, data.y) < zmx.Quantity(3, "mm")
    central_hits = data[no_error & on_screen & in_center]

    reflected = (data.status & int(RayStatus.Reflected)) != 0
    transmitted = (data.status & int(RayStatus.Transmitted)) != 0
    interface_segments = data[no_error & (reflected | transmitted)]

    print("Central detector crossings:", central_hits.size)
    print("Reflected or transmitted segments:", interface_segments.size)
    print("Central collected power:", central_hits.intensity.sum())

Sum power at the detector, not over every segment in the model: summing a whole
ray path counts its power repeatedly. Detector crossings are not necessarily
unique launched rays, because multiple branches can reach the same detector.

Plot all screen crossings and highlight the selected central region.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        screen_hits = data[no_error & on_screen]
        fig, ax = plt.subplots(figsize=(6, 5), layout="constrained")
        ax.scatter(screen_hits.x.to("mm").m, screen_hits.y.to("mm").m, s=2, label="All")
        ax.scatter(
            central_hits.x.to("mm").m, central_hits.y.to("mm").m,
            s=4, label="Within 3 mm",
        )
        ax.set(xlabel="Global X [mm]", ylabel="Global Y [mm]", aspect="equal")
        ax.set_title("Window transmission at the screen")
        ax.legend()
        plt.show()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        screen_hits = data[no_error & on_screen]
        fig, ax = plt.subplots(figsize=(6, 5), layout="constrained")
        ax.scatter(screen_hits.x.to("mm").m, screen_hits.y.to("mm").m, s=2, label="All")
        ax.scatter(
            central_hits.x.to("mm").m, central_hits.y.to("mm").m,
            s=4, label="Within 3 mm",
        )
        ax.set(xlabel="Global X [mm]", ylabel="Global Y [mm]", aspect="equal")
        ax.set_title("Window transmission at the screen")
        ax.legend()
        plt.show()

Select complete ray trees
--------------------------

A segment mask extracts individual encounters; it does not retain the rest of
each path. Use :meth:`.StructuredMultiRayCollection.rays_where` to retain
complete trees that contain a matching segment.

.. jupyter-execute::

    central_trees = rays.rays_where(
        lambda segments: (
            (segments.hit_obj == screen.number)
            & ((segments.status & int(RayStatus.RayError)) == 0)
            & (np.hypot(segments.x, segments.y) < zmx.Quantity(3, "mm"))
        )
    )
    print("Trees reaching the central region:", central_trees.num_rays)

This keeps all branches of each selected tree, including reflected siblings.
For matching views without copying their segment arrays, iterate with
``rays.each_ray_where(predicate)`` instead.

Conditions in one predicate apply to the **same segment**. To find trees that
visit two different objects, intersect their ray-index sets rather than
requiring one segment to hit both objects.

.. jupyter-execute::

    window_indices = rays.indices_where(lambda segments: segments.hit_obj == window.number)
    screen_indices = rays.indices_where(lambda segments: segments.hit_obj == screen.number)
    through_both = np.intersect1d(window_indices, screen_indices)
    print("Trees visiting both window and screen:", through_both.size)

Use ``unique=False`` when you need a ray index for **every** matching segment,
for example to associate detector crossings with their source wavelengths.

.. jupyter-execute::

    crossing_ray_indices = rays.indices_where(
        lambda segments: segments.hit_obj == screen.number,
        unique=False,
    )
    crossing_wavelengths = rays.wavelengths[crossing_ray_indices]
    print("Wavelength values for detector crossings:", crossing_wavelengths[:5])

Read large files in blocks
~~~~~~~~~~~~~~~~~~~~~~~~~~

For large ZRD files, avoid loading every tree at once. The
:meth:`.NscRayTraceZRDOutput.open_zrd` context manager closes its reader
automatically. Block sizes count launched ray trees, not segment rows.

.. jupyter-execute::

    crossing_count = 0
    with saved.open_zrd() as reader:
        while block := reader.read(block_size=1000):
            crossing_count += np.count_nonzero(block.data.hit_obj == screen.number)
    print("Detector crossings counted in blocks:", crossing_count)

Set ``ray_filter=f"H{screen.number}"`` when saving to keep only trees that hit
the screen. This reduces saved data, but does not filter detector accumulation.
Use current object numbers in filters and regenerate them after structural edits.

Launch explicit probe rays
--------------------------

Use ``explicit_rays`` for a few diagnostic rays with specified starting
positions, directions, wavelengths, and powers. :class:`.ExplicitNscRays`
uses **global** coordinates. Position and direction arrays must be 1D and
have matching shapes; wavelength numbers and powers may also be supplied as
scalars.

.. jupyter-execute::

    angles = np.deg2rad(np.linspace(-8, 8, 5))
    zeros = np.zeros(angles.size)
    probes = zmx.ExplicitNscRays(
        x0=zeros, y0=zeros, z0=zeros,
        l0=np.sin(angles), m0=zeros, n0=np.cos(angles),
        wavenumber=1,
        power="1 mW",
    )
    probe_trace = opsys.tools.run_nsc_ray_trace(
        explicit_rays=probes,
        split_rays=True,
        ignore_err=False,
        show_progress=False,
    )
    probe_rays = probe_trace.rays
    print("Explicit ray trees:", probe_rays.num_rays)

Existing sources are disabled by default for this call. Set
``num_rays_per_source`` explicitly if you want to include them. Without a
``rayfile`` argument, PyZemax creates a temporary ZRD and exposes its contents
through ``probe_trace.rays``. Read the rays while the system is still open.
If you specify ``rayfile``, use the ZRD output's ``read_all_rays`` instead.

Reuse these paths in a layout without performing another trace.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        opsys.draw(
            rays=probe_rays,
            ray_color_by="segment",
            mark_ray_intercepts=True,
            title="Explicit probes and their reflected branches",
        );

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        opsys.draw(
            rays=probe_rays,
            ray_color_by="segment",
            mark_ray_intercepts=True,
            title="Explicit probes and their reflected branches",
        );

Trace regular source arrays
----------------------------

Each explicit ray requires a temporary source object. For larger regular
patterns, configure a :class:`.SourceRayObject` with source-array settings
instead. One analysis ray per array element gives one parallel probe per
position when ``random_seed=False``.

The following trial traces rectangular, circular, and hexapolar patterns
through the same window. Splitting and polarization are disabled here to
isolate the spatial sampling pattern. Rectangular arrays start at the source
vertex, while circular and hexapolar arrays are centered on it. Offset the
rectangular source by half the grid span to center all three patterns.

.. jupyter-execute::

    patterns = {}
    with opsys.make_copy("Source array trial") as trial:
        array_source = trial["source"].change_type("SourceRay")
        array_source.setdata(
            x_cosine=0, y_cosine=0, z_cosine=1,
            random_seed=False, wave_number=1, power="1 mW",
            num_analysis_rays=1, num_layout_rays=1,
        )
        array_screen = trial["screen"]
        settings = (
            ("Rectangular", dict(nx=7, ny=7, dx="1 mm", dy="1 mm")),
            ("Circular", dict(n=12, radius="4 mm")),
            ("Hexapolar", dict(n_rings=3, spacing="1 mm")),
        )
        for name, options in settings:
            offset = "-3 mm" if name == "Rectangular" else "0 mm"
            array_source.x = offset
            array_source.y = offset
            array_source.change_array_settings(name, **options)
            array_trace = trial.tools.run_nsc_ray_trace(
                rayfile="array_pattern.zrd",
                split_rays=False,
                use_pol=False,
                ignore_err=False,
            )
            array_rays = array_trace.read_all_rays()
            segments = array_rays.data
            patterns[name] = segments[segments.hit_obj == array_screen.number]
            print(f"{name}: {array_rays.num_rays} launched rays")

Array elements replicate the configured source power: the 7 by 7 array above
emits 49 mW, not 1 mW in total. Scale the source power when comparing patterns
at equal total power. Increasing ``num_analysis_rays`` repeats sampling at
each element; it does not increase the number of array positions.

.. container:: only-light

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_light_theme()

    .. jupyter-execute::

        fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), layout="constrained")
        for ax, (name, hits) in zip(axes, patterns.items()):
            ax.scatter(hits.x.to("mm").m, hits.y.to("mm").m, s=20)
            ax.set(
                title=name, xlabel="X [mm]", ylabel="Y [mm]",
                xlim=(-5, 5), ylim=(-5, 5), aspect="equal",
            )
            ax.grid(alpha=0.3)
        plt.show()

.. container:: only-dark

    .. jupyter-execute::
        :hide-code:
        :hide-output:

        zmx.env.use_dark_theme()

    .. jupyter-execute::

        fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), layout="constrained")
        for ax, (name, hits) in zip(axes, patterns.items()):
            ax.scatter(hits.x.to("mm").m, hits.y.to("mm").m, s=20)
            ax.set(
                title=name, xlabel="X [mm]", ylabel="Y [mm]",
                xlim=(-5, 5), ylim=(-5, 5), aspect="equal",
            )
            ax.grid(alpha=0.3)
        plt.show()

Use ``"Hexagonal"`` with ``n_rings`` and ``spacing`` for a hexagonal grid.
``source.remove_array()``, which is equivalent to ``source.change_array_settings(None)``, removes an array.
Array positions are defined in the source's local frame, so source tilts and reference objects
transform the entire pattern.

The trial closes automatically, while the extracted arrays remain available.
The original source and its settings are unchanged. See
:ref:`working_with_nonseq_sys` for object placement and detector measurements,
and :ref:`visualize_nsc_systems` for further ray overlays and filters.

.. jupyter-execute::
    :hide-code:
    :hide-output:

    opsys.close()
    workdir.cleanup()
