"""
Example of running a single ray trace analysis then tabulating and plotting the results.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Execute a single ray trace analysis with specified settings
- Tabulate the results via automated output tabulation method
- Plot the results via automated output plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")

    out = opsys.analyses.run_single_ray_trace(use_global=True)
    out.real_ray_data.tabulate()

    # Plot the ray trace results, using the built-in plotting method. The plot_type argument specifies
    # which properties to plot on each axis. In this case, we are plotting the ray height (y) vs the
    # axial position (z). plot_type can alternatively be "ray" to plot the ray path in 3D space.
    out.plot(plot_type=("z", "y"))

    zos.close()
