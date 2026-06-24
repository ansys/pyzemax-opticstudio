"""Simple example showing how to display tabulated data for optical systems."""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure(log_level="INFO")


with zmx.launch_zos() as zos:
    seq_opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    seq_opsys.tabulate()

    nsc_opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
    nsc_opsys.tabulate()
