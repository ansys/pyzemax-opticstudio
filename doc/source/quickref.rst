.. _ref_quickref:

Quick reference
-----------------------

.. vale off

This page lists the first-class analysis and tool wrappers that provide dedicated
``run_*`` executor methods. Use these methods when you know which analysis or
tool you need. Each method opens the analysis or tool, applies your settings,
runs it, returns the results, and closes it.

For an analysis or tool type that is not listed here, use the generic dispatch
APIs: :meth:`.SystemAnalyses.run`, :meth:`.SystemAnalyses.open`,
:meth:`.SystemTools.run`, or :meth:`.SystemTools.open` with the corresponding
:class:`.AnalysisType` or :class:`.ToolType` value.

Analyses (sequential)
---------------------

Call an executor method through the :attr:`.SeqSystem.analyses` interface. For
example, run a standard spot analysis as follows:

.. code:: python

    opsys = zos.primary_system
    out_spot = opsys.analyses.run_standard_spot()

See :ref:`running_analyses` for more examples of working with analyses in PyZemax.

Spot, rays, and aberrations
~~~~~~~~~~~~~~~~~~~~~~~~~~~

+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| **Analysis**                 | **Executor**                                | **Analysis class**                             | **Output class**                            |
+==============================+=============================================+================================================+=============================================+
| Single Ray Trace             | :meth:`.run_single_ray_trace`               | :class:`.SingleRayTraceAnalysis`               | :class:`.SingleRayTraceOutput`              |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Standard Spot                | :meth:`.run_standard_spot`                  | :class:`.StandardSpotAnalysis`                 | :class:`.StandardSpotOutput`                |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Seidel Coefficients          | :meth:`.run_seidel_coefficients`            | :class:`.SeidelCoefficientsAnalysis`           | :class:`.SeidelCoefficientsOutput`          |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| OPD Fan                      | :meth:`.run_opd_fan`                        | :class:`.OpticalPathFanAnalysis`               | :class:`.OpticalPathFanOutput`              |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Ray Fan                      | :meth:`.run_ray_fan`                        | :class:`.RayFanAnalysis`                       | :class:`.RayFanOutput`                      |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Pupil Aberration Fan         | :meth:`.run_pupil_aberration_fan`           | :class:`.PupilAberrationFanAnalysis`           | :class:`.PupilAberrationFanOutput`          |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Full Field Aberration        | :meth:`.run_full_field_aberration`          | :class:`.FullFieldAberrationAnalysis`          | :class:`.FullFieldAberrationOutput`         |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Field Curvature and          | :meth:`.run_field_curvature_and_distortion` | :class:`.FieldCurvatureAndDistortionAnalysis`  | :class:`.FieldCurvatureAndDistortionOutput` |
| Distortion                   |                                             |                                                |                                             |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Longitudinal Aberration      | :meth:`.run_longitudinal_aberration`        | :class:`.LongitudinalAberrationAnalysis`       | :class:`.LongitudinalAberrationOutput`      |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Lateral Color                | :meth:`.run_lateral_color`                  | :class:`.LateralColorAnalysis`                 | :class:`.LateralColorOutput`                |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+
| Chromatic Focal Shift        | :meth:`.run_chromatic_focal_shift`          | :class:`.ChromaticFocalShiftAnalysis`          | :class:`.ChromaticFocalShiftOutput`         |
+------------------------------+---------------------------------------------+------------------------------------------------+---------------------------------------------+

Wavefront
~~~~~~~~~

+------------------------------+------------------------------------+------------------------------------------------+--------------------------------------+
| **Analysis**                 | **Executor**                       | **Analysis class**                             | **Output class**                     |
+==============================+====================================+================================================+======================================+
| Wavefront Map                | :meth:`.run_wavefront_map`         | :class:`.WavefrontMapAnalysis`                 | :class:`.WavefrontMapOutput`         |
+------------------------------+------------------------------------+------------------------------------------------+--------------------------------------+

PSF
~~~

+------------------------------+---------------------------------------+------------------------------------------------+--------------------------------------+
| **Analysis**                 | **Executor**                          | **Analysis class**                             | **Output class**                     |
+==============================+=======================================+================================================+======================================+
| FFT PSF                      | :meth:`.run_fft_psf`                  | :class:`.FftPsfAnalysis`                       | :class:`.FftPsfOutput`               |
+------------------------------+---------------------------------------+------------------------------------------------+--------------------------------------+
| FFT PSF Line/Edge Spread     | :meth:`.run_fft_psf_line_edge_spread` | :class:`.FftPsfLineEdgeSpreadAnalysis`         | :class:`.FftPsfLineEdgeSpreadOutput` |
+------------------------------+---------------------------------------+------------------------------------------------+--------------------------------------+
| Huygens PSF                  | :meth:`.run_huygens_psf`              | :class:`.HuygensPsfAnalysis`                   | :class:`.HuygensPsfOutput`           |
+------------------------------+---------------------------------------+------------------------------------------------+--------------------------------------+

MTF
~~~

+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| **Analysis**                 | **Executor**                        | **Analysis class**                             | **Output class**                         |
+==============================+=====================================+================================================+==========================================+
| FFT MTF                      | :meth:`.run_fft_mtf`                | :class:`.FftMtfAnalysis`                       | :class:`.FftMtfOutput`                   |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| FFT Through Focus MTF        | :meth:`.run_fft_tfm`                | :class:`.FftThroughFocusMtfAnalysis`           | :class:`.FftThroughFocusMtfOutput`       |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| FFT MTF vs Field             | :meth:`.run_fft_mtf_vs_field`       | :class:`.FftMtfVsFieldAnalysis`                | :class:`.FftMtfVsFieldOutput`            |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| Huygens MTF                  | :meth:`.run_huygens_mtf`            | :class:`.HuygensMtfAnalysis`                   | :class:`.HuygensMtfOutput`               |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| Huygens Through Focus MTF    | :meth:`.run_huygens_tfm`            | :class:`.HuygensThroughFocusAnalysis`          | :class:`.HuygensThroughFocusMtfOutput`   |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| Huygens MTF vs Field         | :meth:`.run_huygens_mtf_vs_field`   | :class:`.HuygensMtfVsFieldAnalysis`            | :class:`.HuygensMtfVsFieldOutput`        |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| Geometric MTF                | :meth:`.run_geometric_mtf`          | :class:`.GeometricMtfAnalysis`                 | :class:`.GeometricMtfOutput`             |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| Geometric Through Focus MTF  | :meth:`.run_geometric_tfm`          | :class:`.GeometricThroughFocusMtfAnalysis`     | :class:`.GeometricThroughFocusMtfOutput` |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| Geometric MTF vs Field       | :meth:`.run_geometric_mtf_vs_field` | :class:`.GeometricMtfVsFieldAnalysis`          | :class:`.GeometricMtfVsFieldOutput`      |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+

RMS
~~~

+------------------------------+-----------------------------+------------------------------------------------+-------------------------------+
| **Analysis**                 | **Executor**                | **Analysis class**                             | **Output class**              |
+==============================+=============================+================================================+===============================+
| RMS Field                    | :meth:`.run_rms_field`      | :class:`.RmsFieldAnalysis`                     | :class:`.RmsFieldOutput`      |
+------------------------------+-----------------------------+------------------------------------------------+-------------------------------+
| RMS Focus                    | :meth:`.run_rms_focus`      | :class:`.RmsFocusAnalysis`                     | :class:`.RmsFocusOutput`      |
+------------------------------+-----------------------------+------------------------------------------------+-------------------------------+
| RMS Wavelength               | :meth:`.run_rms_wavelength` | :class:`.RmsWavelengthAnalysis`                | :class:`.RmsWavelengthOutput` |
+------------------------------+-----------------------------+------------------------------------------------+-------------------------------+
| RMS Field Map                | :meth:`.run_rms_field_map`  | :class:`.RmsFieldMapAnalysis`                  | :class:`.RmsFieldMapOutput`   |
+------------------------------+-----------------------------+------------------------------------------------+-------------------------------+

Extended scene
~~~~~~~~~~~~~~

+------------------------------+------------------------------------------+------------------------------------------------+------------------------------------------+
| **Analysis**                 | **Executor**                             | **Analysis class**                             | **Output class**                         |
+==============================+==========================================+================================================+==========================================+
| Image Simulation             | :meth:`.run_image_simulation`            | :class:`.ImageSimulationAnalysis`              | :class:`.ImageSimulationOutput`          |
+------------------------------+------------------------------------------+------------------------------------------------+------------------------------------------+
| Relative Illumination        | :meth:`.run_relative_illumination`       | :class:`.RelativeIlluminationAnalysis`         | :class:`.RelativeIlluminationOutput`     |
+------------------------------+------------------------------------------+------------------------------------------------+------------------------------------------+

Lasers and fibers
~~~~~~~~~~~~~~~~~

+------------------------------+------------------------------------------+------------------------------------------------+-------------------------------------------+
| **Analysis**                 | **Executor**                             | **Analysis class**                             | **Output class**                          |
+==============================+==========================================+================================================+===========================================+
| Physical Optics Propagation  | :meth:`.run_physical_optics_propagation` | :class:`.PhysicalOpticsPropagationAnalysis`    | :class:`.PhysicalOpticsPropagationOutput` |
+------------------------------+------------------------------------------+------------------------------------------------+-------------------------------------------+

Surface
~~~~~~~

+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| **Analysis**                 | **Executor**                           | **Analysis class**                             | **Output class**                       |
+==============================+========================================+================================================+========================================+
| Surface Sag                  | :meth:`.run_surface_sag`               | :class:`.SurfaceSagAnalysis`                   | :class:`.SurfaceSagOutput`             |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Sag Cross            | :meth:`.run_surface_sag_cross`         | :class:`.SurfaceSagCrossAnalysis`              | :class:`.SurfaceSagCrossOutput`        |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Slope                | :meth:`.run_surface_slope`             | :class:`.SurfaceSlopeAnalysis`                 | :class:`.SurfaceSlopeOutput`           |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Slope Cross          | :meth:`.run_surface_slope_cross`       | :class:`.SurfaceSlopeCrossAnalysis`            | :class:`.SurfaceSlopeCrossOutput`      |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Curvature            | :meth:`.run_surface_curvature`         | :class:`.SurfaceCurvatureAnalysis`             | :class:`.SurfaceCurvatureOutput`       |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Curvature Cross      | :meth:`.run_surface_curvature_cross`   | :class:`.SurfaceCurvatureCrossAnalysis`        | :class:`.SurfaceCurvatureCrossOutput`  |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Phase                | :meth:`.run_surface_phase`             | :class:`.SurfacePhaseAnalysis`                 | :class:`.SurfacePhaseOutput`           |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Phase Cross          | :meth:`.run_surface_phase_cross`       | :class:`.SurfacePhaseCrossAnalysis`            | :class:`.SurfacePhaseCrossOutput`      |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Phase Slope          | :meth:`.run_surface_phase_slope`       | :class:`.SurfacePhaseSlopeAnalysis`            | :class:`.SurfacePhaseSlopeOutput`      |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| Surface Phase Slope Cross    | :meth:`.run_surface_phase_slope_cross` | :class:`.SurfacePhaseSlopeCrossAnalysis`       | :class:`.SurfacePhaseSlopeCrossOutput` |
+------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+

Coatings
~~~~~~~~

+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+
| **Analysis**                 | **Executor**                                    | **Analysis class**                             | **Output class**                            |
+==============================+=================================================+================================================+=============================================+
| Reflection vs Angle          | :meth:`.run_coating_reflection_vs_angle`        | :class:`.SEQReflectionVsAngleAnalysis`         | :class:`.SEQReflectionVsAngleOutput`        |
+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+
| Transmission vs Angle        | :meth:`.run_coating_transmission_vs_angle`      | :class:`.SEQTransmissionVsAngleAnalysis`       | :class:`.SEQTransmissionVsAngleOutput`      |
+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+
| Absorption vs Angle          | :meth:`.run_coating_absorption_vs_angle`        | :class:`.SEQAbsorptionVsAngleAnalysis`         | :class:`.SEQAbsorptionVsAngleOutput`        |
+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+
| Reflection vs Wavelength     | :meth:`.run_coating_reflection_vs_wavelength`   | :class:`.SEQReflectionVsWavelengthAnalysis`    | :class:`.SEQReflectionVsWavelengthOutput`   |
+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+
| Transmission vs Wavelength   | :meth:`.run_coating_transmission_vs_wavelength` | :class:`.SEQTransmissionVsWavelengthAnalysis`  | :class:`.SEQTransmissionVsWavelengthOutput` |
+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+
| Absorption vs Wavelength     | :meth:`.run_coating_absorption_vs_wavelength`   | :class:`.SEQAbsorptionVsWavelengthAnalysis`    | :class:`.SEQAbsorptionVsWavelengthOutput`   |
+------------------------------+-------------------------------------------------+------------------------------------------------+---------------------------------------------+


Analyses (non-sequential)
-------------------------

Call an executor method through the :attr:`.NscSystem.analyses` interface. For
example, run an NSC surface sag analysis as follows:

.. code:: python

    opsys = zos.primary_system
    out_sag = opsys.analyses.run_nsc_surface_sag()

See :ref:`running_analyses` for examples of how to work with analyses in PyZemax.

Spot, rays, and aberrations
~~~~~~~~~~~~~~~~~~~~~~~~~~~

+-----------------------+--------------------------------------------------------------------+---------------------------+-----------------------------------------+
| **Analysis**          | **Executor**                                                       | **Analysis class**        | **Output class**                        |
+=======================+====================================================================+===========================+=========================================+
| NSC Single Ray Trace  | Use :meth:`.run_nsc_ray_trace` with ``explicit_rays`` argument set | :class:`.NscRayTraceTool` | :class:`.NscRayTraceExplicitRaysOutput` |
+-----------------------+--------------------------------------------------------------------+---------------------------+-----------------------------------------+
| NSC Spot              | :meth:`.run_nsc_spot`                                              | :class:`.NscSpotAnalysis` | :class:`.NscSpotOutput`                 |
+-----------------------+--------------------------------------------------------------------+---------------------------+-----------------------------------------+

.. hint::

    The :class:`.NscRayTraceExplicitRaysOutput` object returned by the
    :meth:`.run_nsc_ray_trace` method with ``explicit_rays`` set contains an
    :attr:`.NscRayTraceExplicitRaysOutput.rays` property. This property returns
    a :class:`.StructuredZRDFullRayData` object, which provides access to the ray
    trace results in a structured format.

    .. code:: python

        opsys = zos.primary_system

        # Run a single ray trace using an explicit ray start position and direction
        out_trace = opsys.analyses.run_nsc_ray_trace(explicit_rays=zmx.ExplicitNscRays(x0=0, y0=0, z0=0, l0=0, m0=0, n0=1))
        rays = out_trace.rays  # StructuredZRDFullRayData object
        ray_data = rays[0]  # the StructuredZRDSegmentData containing all segment data for the traced ray

        # Run a ray trace using an array of explicit rays
        explicit_rays = np.zeros((10, 8))  # 10 rays, each with 8 values (x0, y0, z0, l0, m0, n0, wavenum, power)
        # ... fill in explicit_rays with desired ray start positions, directions, wavenumbers, and powers ...
        out_trace = opsys.analyses.run_nsc_ray_trace(explicit_rays=zmx.ExplicitNscRays.from_array(explicit_rays))
        rays = out_trace.rays  # StructuredZRDFullRayData object
        first_ray_data = rays[0]  # the StructuredZRDSegmentData containing all segment data for the first traced ray
        first_3_rays = rays[:3] # a StructuredZRDSegmentData object containing segment data for the first 3 traced rays

MTF
~~~

+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+
| **Analysis**                 | **Executor**                        | **Analysis class**                             | **Output class**                         |
+==============================+=====================================+================================================+==========================================+
| NSC Geometric MTF            | :meth:`.run_nsc_geometric_mtf`      | :class:`.NscGeometricMtfAnalysis`              | :class:`.NscGeometricMtfOutput`          |
+------------------------------+-------------------------------------+------------------------------------------------+------------------------------------------+

Surface
~~~~~~~

+----------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| **Analysis**                     | **Executor**                           | **Analysis class**                             | **Output class**                       |
+==================================+========================================+================================================+========================================+
| NSC Surface Sag                  | :meth:`.run_nsc_surface_sag`           | :class:`.NscSurfaceSagAnalysis`                | :class:`.NscSurfaceSagOutput`          |
+----------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+
| NSC Surface Sag Cross            | :meth:`.run_nsc_surface_sag_cross`     | :class:`.NscSurfaceSagCrossAnalysis`           | :class:`.NscSurfaceSagCrossOutput`     |
+----------------------------------+----------------------------------------+------------------------------------------------+----------------------------------------+

Tools (common)
--------------

Project and file tools
~~~~~~~~~~~~~~~~~~~~~~

+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+
| **Tool**                    | **Executor**                                       | **Tool class**                   | **Output class**                      |
+=============================+====================================================+==================================+=======================================+
| File Manager                | :meth:`.run_file_manager`                          | :class:`.FileManager`            | :class:`.FileManagerOutput`           |
+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+
| Project to File Converter   | :meth:`.run_project_to_file_converter`             | :class:`.ProjectToFileConverter` | :class:`.ConvertProjectToFileOutput`  |
+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+
| Create ZAR                  | :meth:`.run_zar_creator`                           | :class:`.CreateZARTool`          | :class:`.CreateArchiveOutput`         |
+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+
| Restore ZAR                 | :meth:`.run_zar_restorer`                          | :class:`.RestoreZARTool`         | :class:`.RestoreArchiveOutput`        |
+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+
| Create ZPRJ                 | :meth:`.run_create_zprj_tool`                      | :class:`.CreateZPRJTool`         | :class:`.CreateProjectArchiveOutput`  |
+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+
| Restore ZPRJ                | :meth:`.run_restore_zprj_tool`                     | :class:`.RestoreZPRJTool`        | :class:`.RestoreProjectArchiveOutput` |
+-----------------------------+----------------------------------------------------+----------------------------------+---------------------------------------+

CAD and external exports
~~~~~~~~~~~~~~~~~~~~~~~~

+------------------------------+--------------------------------------------+----------------------------------------+-----------------------------------------+
| **Tool**                     | **Executor**                               | **Tool class**                         | **Output class**                        |
+==============================+============================================+========================================+=========================================+
| Export to CAD                | :meth:`.run_export_to_cad`                 | :class:`.ExportToCADTool`              | :class:`.ExportToCADOutput`             |
+------------------------------+--------------------------------------------+----------------------------------------+-----------------------------------------+
| Export to Speos Lens System  | :meth:`.run_export_to_speos_lens_system`   | :class:`.ExportToSpeosLensSystemTool`  | :class:`.ExportToSpeosLensSystemOutput` |
+------------------------------+--------------------------------------------+----------------------------------------+-----------------------------------------+
| Export to Speos Whitebox     | :meth:`.run_export_to_speos_whitebox`      | :class:`.ExportToSpeosWhiteboxTool`    | :class:`.ExportToSpeosWhiteboxOutput`   |
+------------------------------+--------------------------------------------+----------------------------------------+-----------------------------------------+

Optimization
~~~~~~~~~~~~

+---------------------+---------------------------------------------------+----------------------------------------+------------------------------------------+
| **Tool**            | **Executor**                                      | **Tool class**                         | **Output class**                         |
+=====================+===================================================+========================================+==========================================+
| Local Optimization  | Recommended: :meth:`.OpticalSystem.optimize`      | :class:`.LocalOptimizationTool`        | :class:`.LocalOptimizationOutput`        |
+---------------------+---------------------------------------------------+----------------------------------------+------------------------------------------+
| Hammer Optimization | Recommended: :meth:`.OpticalSystem.hammer`        | :class:`.HammerOptimizationTool`       | :class:`.HammerOptimizationOutput`       |
+---------------------+---------------------------------------------------+----------------------------------------+------------------------------------------+
| Global Optimization | Recommended: :meth:`.OpticalSystem.global_search` | :class:`.GlobalSearchOptimizationTool` | :class:`.GlobalSearchOptimizationOutput` |
+---------------------+---------------------------------------------------+----------------------------------------+------------------------------------------+

For example, run a local optimization with default settings followed by a
hammer optimization for five minutes:

.. code:: python

    opsys = zos.primary_system
    out_local = opsys.optimize()
    out_hammer = opsys.hammer(duration="5 min")

.. hint::

    To access a viewer for designs saved during a previous global search
    optimization, use the :func:`.view_global_search_design_candidates`
    function. It returns a :class:`.GlobalSearchDesignCandidatesViewer` object.

Tools (sequential)
------------------

Call an executor method through the :attr:`.SeqSystem.tools` interface. For
example, run a batch ray trace as follows:

.. code:: python

    opsys = zos.primary_system
    out_trace = opsys.tools.run_batch_ray_trace()

Ray tracing
~~~~~~~~~~~

+---------------------------+----------------------------------------+------------------------------+----------------------------------------+
| **Tool**                  | **Executor**                           | **Tool class**               | **Output class**                       |
+===========================+========================================+==============================+========================================+
| Batch Ray Trace           | :meth:`.run_batch_ray_trace`           | :class:`.BatchRayTraceBase`  | :class:`.BatchRayTraceResults`         |
+---------------------------+----------------------------------------+------------------------------+----------------------------------------+
| Full Sequential Ray Path  | :meth:`.run_full_sequential_ray_path`  | :class:`.BatchRayTraceBase`  | :class:`.FullSequentialRayPathResults` |
+---------------------------+----------------------------------------+------------------------------+----------------------------------------+

System visualization
~~~~~~~~~~~~~~~~~~~~

+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| **Tool**                     | **Executor**                                                              | **Tool class**                                | **Output class**                               |
+==============================+===========================================================================+===============================================+================================================+
| Cross Section Export         | Recommended: :meth:`.SeqSystem.static_draw` with ``mode="cross-section"`` | :class:`.SeqCrossSectionExportTool`           | :class:`.SeqCrossSectionExportOutput`          |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| 3D Layout Export             | Recommended: :meth:`.SeqSystem.static_draw` with ``mode="3d layout"``     | :class:`.Seq3DViewExportTool`                 | :class:`.Seq3DViewExportOutput`                |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| Shaded Model Export          | Recommended: :meth:`.SeqSystem.static_draw` with ``mode="shaded model"``  | :class:`.SeqShadedModelExportTool`            | :class:`.SeqShadedModelExportOutput`           |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| Shaded Model Visualization   | Recommended: :meth:`.SeqSystem.draw`                                      | :class:`.ShadedModelVisualizationExportTool`  | :class:`.ShadedModelVisualizationExportOutput` |
| Export                       |                                                                           |                                               |                                                |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+

Optimization
~~~~~~~~~~~~

+---------------+------------------------------------------+-------------------------------+--------------------------------+
| **Tool**      | **Executor**                             | **Tool class**                | **Output class**               |
+===============+==========================================+===============================+================================+
| Quick Adjust  | :meth:`.SeqSystemTools.run_quick_adjust` | :class:`.SeqQuickAdjustTool`  | :class:`.SeqQuickAdjustOutput` |
+---------------+------------------------------------------+-------------------------------+--------------------------------+
| Quick Focus   | :meth:`.SeqSystemTools.run_quick_focus`  | :class:`.SeqQuickFocusTool`   | :class:`.SeqQuickFocusOutput`  |
+---------------+------------------------------------------+-------------------------------+--------------------------------+

Conversion
~~~~~~~~~~

+------------------------------+------------------------------------------------+----------------------------------------+-----------------------------------------+
| **Tool**                     | **Executor**                                   | **Tool class**                         | **Output class**                        |
+==============================+================================================+========================================+=========================================+
| Convert to NSC               | Recommended: :meth:`.SeqSystem.convert_to_nsc` | :class:`.ConvertToNSCTool`             | :class:`.ConvertToNSCOutput`            |
+------------------------------+------------------------------------------------+----------------------------------------+-----------------------------------------+

Tools (non-sequential)
----------------------

Call an executor method through the :attr:`.NscSystem.tools` interface. For
example, run an NSC ray trace as follows:

.. code:: python

    opsys = zos.primary_system
    out_trace = opsys.tools.run_nsc_ray_trace()

Ray tracing
~~~~~~~~~~~

+---------------------+------------------------------------------+----------------------------------------+-----------------------------------------+
| **Tool**            | **Executor**                             | **Tool class**                         | **Output class**                        |
+=====================+==========================================+========================================+=========================================+
| NSC Ray Trace       | :meth:`.run_nsc_ray_trace`               | :class:`.NscRayTraceTool`              | :class:`.NscRayTraceOutput`             |
+---------------------+------------------------------------------+----------------------------------------+-----------------------------------------+
| NSC Ray Trace ZRD   | :meth:`.run_nsc_ray_trace`               | :class:`.NscRayTraceTool`              | :class:`.NscRayTraceZRDOutput`          |
+---------------------+------------------------------------------+----------------------------------------+-----------------------------------------+
| ZRD Reader          | :meth:`.open_zrd_reader`                 | :class:`.RayDatabaseReaderTool`        | :class:`.ZRDResultsReader`              |
+---------------------+------------------------------------------+----------------------------------------+-----------------------------------------+

System visualization
~~~~~~~~~~~~~~~~~~~~

+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| **Tool**                     | **Executor**                                                              | **Tool class**                                | **Output class**                               |
+==============================+===========================================================================+===============================================+================================================+
| 3D Layout Export             | Recommended: :meth:`.NscSystem.static_draw` with ``mode="3d layout"``     | :class:`.Nsc3DViewExportTool`                 | :class:`.Nsc3DViewExportOutput`                |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| Shaded Model Export          | Recommended: :meth:`.NscSystem.static_draw` with ``mode="shaded model"``  | :class:`.NscShadedModelExportTool`            | :class:`.NscShadedModelExportOutput`           |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+
| Shaded Model Visualization   | Recommended: :meth:`.NscSystem.draw`                                      | :class:`.ShadedModelVisualizationExportTool`  | :class:`.ShadedModelVisualizationExportOutput` |
| Export                       |                                                                           |                                               |                                                |
+------------------------------+---------------------------------------------------------------------------+-----------------------------------------------+------------------------------------------------+

Optimization
~~~~~~~~~~~~

+---------------+------------------------------------------+-------------------------------+--------------------------------+
| **Tool**      | **Executor**                             | **Tool class**                | **Output class**               |
+===============+==========================================+===============================+================================+
| Quick Focus   | :meth:`.NscSystemTools.run_quick_focus`  | :class:`.NscQuickFocusTool`   | :class:`.NscQuickFocusOutput`  |
+---------------+------------------------------------------+-------------------------------+--------------------------------+

Sequences
~~~~~~~~~

+---------------------+------------------------------------------------+------------------------------------------------------------+------------------------------------------------------------+
| **Tool**            | **Executor**                                   | **Tool class**                                             | **Output class**                                           |
+=====================+================================================+============================================================+============================================================+
| Sequence Generator  | :meth:`.NscSystemTools.run_sequence_generator` | :class:`.NscSequenceGeneratorStraightThroughPathsTool` or  | :class:`.NscSequenceGenerationOutput`                      |
|                     |                                                | :class:`.NscSequenceGeneratorViaRayDatabaseTool`           |                                                            |
+---------------------+------------------------------------------------+------------------------------------------------------------+------------------------------------------------------------+

Access to the underlying sequences is provided via the :attr:`.NscSystem.sequences` property, which returns a :class:`.NscSequenceList` object.

.. hint::

    Sequences can be generated automatically immediately after an NSC ray trace
    by setting the ``generate_sequences`` argument to ``True`` in a call to the
    :meth:`.run_nsc_ray_trace` method. To also group the sequences automatically, set
    the ``generate_sequences`` argument to the special value ``"auto-grouped"``.

    For example:

    .. code:: python

        opsys = zos.primary_system
        # Run a ray trace with splitting enabled, and then generate and group
        # sequences based on the ray trace results
        out_trace = opsys.tools.run_nsc_ray_trace(split_rays=True, generate_sequences="auto-grouped")

.. vale on
