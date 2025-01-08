"""Run a Huygens PSF analysis on the Houghton telescope sample file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Execute a Huygens PSF analysis with the default settings
- Print the output metadata
- Plot the results, as a log-scaled surface, via automated output plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure(plot_style="pyzemax-dark")

with zmx.launch_zos(load="Samples/Sequential/Telescopes/Houghton.zmx") as zos:
    out = zos.analyses.seq.run_huygens_psf()

out.print()
out.plot(plot_type="surface", log=True)
