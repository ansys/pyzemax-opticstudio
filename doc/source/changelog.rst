.. _ref_release_notes:

Release notes
#############

This document contains the release notes for the project.

.. vale off

.. towncrier release notes start

`0.1.0 <https://github.com/ansys/pyzemax-opticstudio/releases/tag/v0.1.0>`_ - December 15, 2026
===============================================================================================

.. tab-set::


  .. tab-item:: Added

    .. list-table::
        :header-rows: 0
        :widths: auto

        * - MTF vs Field related analyses
          - `#8 <https://github.com/ansys/pyzemax-opticstudio/pull/8>`_

        * - Relative Illumination Analysis
          - `#20 <https://github.com/ansys/pyzemax-opticstudio/pull/20>`_

        * - Add Coating RTA analyses
          - `#28 <https://github.com/ansys/pyzemax-opticstudio/pull/28>`_

        * - Building sequential systems declaratively with construction specs
          - `#29 <https://github.com/ansys/pyzemax-opticstudio/pull/29>`_

        * - Wrappers for CAD, ROM Speos and Speos Whitebox exporter tools
          - `#30 <https://github.com/ansys/pyzemax-opticstudio/pull/30>`_

        * - Convenience functions for multiple design file visualization
          - `#31 <https://github.com/ansys/pyzemax-opticstudio/pull/31>`_

        * - Adding optimization tool wrappers
          - `#34 <https://github.com/ansys/pyzemax-opticstudio/pull/34>`_

        * - Surface wrappers for Fresnel classes
          - `#36 <https://github.com/ansys/pyzemax-opticstudio/pull/36>`_

        * - Key analysis and results wrappers for NSC mode
          - `#37 <https://github.com/ansys/pyzemax-opticstudio/pull/37>`_

        * - Implementation of NSC source objects and settings
          - `#48 <https://github.com/ansys/pyzemax-opticstudio/pull/48>`_

        * - Update maximum supported ZOS version to 27R1
          - `#56 <https://github.com/ansys/pyzemax-opticstudio/pull/56>`_

        * - Cleaning up docstrings and type-hints across the package
          - `#60 <https://github.com/ansys/pyzemax-opticstudio/pull/60>`_

        * - Support for unlockable UI when in interactive mode
          - `#62 <https://github.com/ansys/pyzemax-opticstudio/pull/62>`_

        * - Tech review
          - `#63 <https://github.com/ansys/pyzemax-opticstudio/pull/63>`_

        * - Physical optics propagation analysis and results handling
          - `#66 <https://github.com/ansys/pyzemax-opticstudio/pull/66>`_

        * - Handling of Detector Viewer analysis and results
          - `#78 <https://github.com/ansys/pyzemax-opticstudio/pull/78>`_


  .. tab-item:: Fixed

    .. list-table::
        :header-rows: 0
        :widths: auto

        * - The typo of the ObjectsApertures
          - `#33 <https://github.com/ansys/pyzemax-opticstudio/pull/33>`_

        * - Fix file manager run() method
          - `#38 <https://github.com/ansys/pyzemax-opticstudio/pull/38>`_

        * - Correct MTF field normalization and bounds
          - `#39 <https://github.com/ansys/pyzemax-opticstudio/pull/39>`_

        * - Handling for output path setting in Global Search tool
          - `#45 <https://github.com/ansys/pyzemax-opticstudio/pull/45>`_

        * - Closing the interactive OpticStudio application link
          - `#49 <https://github.com/ansys/pyzemax-opticstudio/pull/49>`_

        * - Set sdia solvers to automatic by default for inserted surfaces
          - `#53 <https://github.com/ansys/pyzemax-opticstudio/pull/53>`_

        * - Issues with determining ZOS versions installed via auto-installer
          - `#58 <https://github.com/ansys/pyzemax-opticstudio/pull/58>`_

        * - Resolves a logic issue in get_owning_opsys helper
          - `#59 <https://github.com/ansys/pyzemax-opticstudio/pull/59>`_

        * - Environment is required
          - `#76 <https://github.com/ansys/pyzemax-opticstudio/pull/76>`_

        * - Issue with incorrect axes extent and labels for plot_flux_data with flux / solid angle data type
          - `#77 <https://github.com/ansys/pyzemax-opticstudio/pull/77>`_


  .. tab-item:: Documentation

    .. list-table::
        :header-rows: 0
        :widths: auto

        * - Review of RST files
          - `#51 <https://github.com/ansys/pyzemax-opticstudio/pull/51>`_

        * - Adding info on UI lock/unlock method usage
          - `#65 <https://github.com/ansys/pyzemax-opticstudio/pull/65>`_

        * - Improvements to the User Guide
          - `#68 <https://github.com/ansys/pyzemax-opticstudio/pull/68>`_

        * - Reorganize and clean-up examples
          - `#75 <https://github.com/ansys/pyzemax-opticstudio/pull/75>`_

        * - Add remaining translated ZOS-API examples
          - `#79 <https://github.com/ansys/pyzemax-opticstudio/pull/79>`_

        * - Updating repository README
          - `#80 <https://github.com/ansys/pyzemax-opticstudio/pull/80>`_

        * - Full seq and nsc workflows
          - `#81 <https://github.com/ansys/pyzemax-opticstudio/pull/81>`_


  .. tab-item:: Dependencies

    .. list-table::
        :header-rows: 0
        :widths: auto

        * - Cleaning up dependency specifications
          - `#35 <https://github.com/ansys/pyzemax-opticstudio/pull/35>`_

        * - Bump the pip-deps group across 1 directory with 7 updates
          - `#54 <https://github.com/ansys/pyzemax-opticstudio/pull/54>`_

        * - Pinning trame dependency versions to avoid Jupyter issue
          - `#55 <https://github.com/ansys/pyzemax-opticstudio/pull/55>`_

        * - Update version constraints for trame-pvista and trame-vtk
          - `#71 <https://github.com/ansys/pyzemax-opticstudio/pull/71>`_

        * - Bump the pip-deps group across 1 directory with 2 updates
          - `#72 <https://github.com/ansys/pyzemax-opticstudio/pull/72>`_


  .. tab-item:: Maintenance

    .. list-table::
        :header-rows: 0
        :widths: auto

        * - Set up workflow files
          - `#14 <https://github.com/ansys/pyzemax-opticstudio/pull/14>`_

        * - Change to Apache-2.0 license
          - `#43 <https://github.com/ansys/pyzemax-opticstudio/pull/43>`_

        * - Change URLs to ansys
          - `#44 <https://github.com/ansys/pyzemax-opticstudio/pull/44>`_

        * - Only run main Python version in PRs and remove outdated Python versions
          - `#52 <https://github.com/ansys/pyzemax-opticstudio/pull/52>`_

        * - Bump the actions group across 1 directory with 14 updates
          - `#83 <https://github.com/ansys/pyzemax-opticstudio/pull/83>`_

        * - Uncomment pypi action
          - `#85 <https://github.com/ansys/pyzemax-opticstudio/pull/85>`_


.. vale on
