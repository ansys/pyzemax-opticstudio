"""Run a Huygens PSF analysis on the Houghton telescope sample file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Draw the system layout as a static image, using the shaded model export tool
- Execute a Huygens PSF analysis with the primary wavelength
- Plot the results, as a log-scaled surface, via automated output plotting method
"""

import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

fig, (ax_layout, ax_psf) = plt.subplots(1, 2, figsize=(18, 9))
with zmx.launch_zos(load="Samples/Sequential/Telescopes/Houghton.zmx") as zos:
    opsys = zos.primary_system.infer_as("seq")

    fig.sca(ax_layout)
    opsys.static_draw("shaded model", fig=fig, show=False)

    out = zos.analyses.seq.run_huygens_psf(wave=opsys.primary_wavelength)

    fig.sca(ax_psf)
    out.plot(fig=fig, plot_type="surface", log=True)
