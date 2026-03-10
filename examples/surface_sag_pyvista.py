"""
Execute a surface sag analysis and use the built-in PyVista plotting method to visualize the results.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Execute a surface sag analysis with specified settings
- Plot the results via automated PyVista plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 Degree Field.zmx")

    out = opsys.analyses.run_surface_sag(surf=opsys.front_surface, sampling="513x513")
    out.pvplot()

    zos.close()
