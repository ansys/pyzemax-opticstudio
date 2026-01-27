"""
Example demonstrating parameter scan of diffraction grating spacing and effect on geometric MTF.

Steps:

- Launch OpticStudio and load a sample sequential system with a diffraction grating.
- Access the diffraction grating surface and its spacing parameter.
- Open a geometric MTF analysis and configure it for a specific field and wavelength.
- Perform a parameter scan on the grating spacing from 2 to 5 um with 40 steps.
- Auto-plot the resulting MTF curves to visualize the impact of groove density variations.
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Diffractive components/Grating.zmx")

    grating: zmx.typing.DiffractionGratingSurface = opsys[3]
    with opsys.analyses.open_geometric_mtf() as geometric_mtf:
        geometric_mtf.settings(field=1, wave=opsys.primary_wavelength)
        out = zmx.parameter.actions.scan_param_analysis(
            geometric_mtf,
            grating.grating_spacing,
            2,
            5,
            num=40,
            show_progress=True,
        )
        out.plot()

    zos.close()
