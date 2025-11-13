"""
Run a FFT-MTF analysis on a Cooke Triplet sample file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Execute a FFT-MTF analysis with specified settings
- Plot the results via automated output plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure(plot_style="pyzemax-dark")

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys: zmx.typing.SeqSystem = zos.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

    out_mtf = opsys.analyses.run_fft_mtf(max_freq=50, sampling="256x256")
    out_mtf.print()
    out_mtf.plot()

    zos.close()
