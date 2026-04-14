"""Test sequential cross-section layout export tool."""

import logging
from pathlib import Path

import pytest

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_cross_section_exporter_default_settings(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with opsys.tools.open_cross_section_export() as cse:
        assert cse.is_open

        assert cse.output_file == opsys.filepath.with_suffix(".png")
        assert cse.xpixels == 1920
        assert cse.ypixels == 1080
        assert cse.start_surf == opsys.front_surface
        assert cse.end_surf == opsys.image_surface
        assert cse.num_rays == 7
        assert cse.wave == opsys.primary_wavelength
        assert cse.field == "all"
        assert cse.fletch_rays is False
        assert cse.delete_vignetted is False
        assert cse.only_marginal_chief is False
        assert cse.surf_line_thickness == "standard"
        assert cse.ray_line_thickness == "standard"
        assert cse.color_rays_by == "fields"

    assert not cse.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"ray_line_thickness": "thin", "color_rays_by": "wavelength"},
        {"surf_line_thickness": "thick", "fletch_rays": True},
        {"field": 1, "wave": 2, "xpixels": 800, "ypixels": 600, "delete_vignetted": True},
    ),
)
def test_exec_cross_section_export(seq_sys_for_tools, settings, tmp_path, caplog):
    opsys = seq_sys_for_tools

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    settings.setdefault("output_file", tmp_path / "cross_section_export_test.png")
    out = opsys.tools.run_cross_section_export(**settings)

    nx, ny = settings.get("xpixels", 1920), settings.get("ypixels", 1080)
    assert out.metadata.resolution == (nx, ny)
    assert out.metadata.image_file == Path(settings["output_file"])
    assert out.metadata.image_file.is_file()
    assert out.read_image_data().shape == (ny, nx, 4)  # Expect RGBA data
    assert out.delete_image_file() is True

    assert_max_log_level(caplog.records, logging.INFO)
