.. _tracing_rays:

Tracing rays
============

Use PyZemax to trace individual rays, sample a pupil, or follow non-sequential
ray trees through a model. Results expose structured NumPy arrays with named
columns, unit-aware coordinates, and vectorized filtering.

.. grid:: 2

    .. grid-item-card:: Sequential ray tracing
        :padding: 2 2 2 2
        :link: trace_seq_systems
        :link-type: doc

        Inspect one ray, batch-trace a pupil, and assemble complete paths.

    .. grid-item-card:: Non-sequential ray tracing
        :padding: 2 2 2 2
        :link: trace_nsc_systems
        :link-type: doc

        Save and filter ZRD data, launch explicit rays, and trace source arrays.

.. toctree::
    :maxdepth: 1
    :hidden:

    trace_seq_systems
    trace_nsc_systems

Choose the right result container
---------------------------------

.. list-table::
    :header-rows: 1
    :widths: 28 35 37

    * - Trace
      - Access
      - Meaning
    * - Single sequential ray
      - ``out.real_ray_data``
      - One row per surface; paraxial results are separate.
    * - Sequential batch
      - ``out[opsys.primary_wavelength]``
      - One intercept per input ray at one destination surface.
    * - Full sequential paths
      - ``out.ray_data`` and ``out.data``
      - A ray collection and its flattened segment array.
    * - NSC ray database
      - ``out.read_all_rays()``
      - A ray collection containing launched ray trees, including split branches.
    * - Explicit NSC rays, without ``rayfile``
      - ``out.rays``
      - The traced ray collection, loaded from an automatically managed ZRD file.

Named columns such as ``data["x"]`` and ``data.x`` return the same unit-aware
array. Use ``data.x.to("mm").m`` for numeric values in a chosen unit.
``np.asarray(data)`` exposes the raw structured array; its numeric fields have
no attached units and retain the original storage units.

Array slices and Boolean selections preserve the structured container.
Combine conditions with ``&`` and ``|``, enclosing each comparison in
parentheses. Python's ``and`` and ``or`` do not combine array conditions.

For multi-ray collections, distinguish **segments** from **rays**:
``rays.data[:5]`` selects five segment rows, while ``rays[0]`` returns all
segments of the first ray. Use ``indices_where``, ``rays_where``, or
``each_ray_where`` to select complete rays that contain matching segments.
Keeping complete rays preserves the connectivity needed for layout overlays.
