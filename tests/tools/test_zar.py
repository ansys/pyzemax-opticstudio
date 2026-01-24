"""Test ZAR tool."""

import logging
from pathlib import Path

import pytest

from ..utils import assert_max_log_level


def test_verify_create_zar_default_settings(sys_for_tools, caplog):
    opsys = sys_for_tools

    with opsys.tools.open_zar_creator() as zar:
        assert zar.is_open
        assert not zar.overwrite
        assert zar.use_data_compression
        assert zar.zar_file == Path(opsys.filepath).with_suffix(".ZAR")

    assert not zar.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_create_zar_reset_settings(sys_for_tools, caplog, tmpdir):
    opsys = sys_for_tools

    with opsys.tools.open_zar_creator() as zar:
        zar.overwrite = True
        zar.use_data_compression = False

        folder = Path(tmpdir)
        zar.zar_file = folder.joinpath("custom_name.ZAR").with_suffix(".ZAR")

        assert zar.overwrite
        assert not zar.use_data_compression
        assert zar.zar_file == folder / "custom_name.ZAR"

        zar.reset_settings()

        assert not zar.overwrite
        assert zar.use_data_compression
        assert zar.zar_file == Path(opsys.filepath).with_suffix(".ZAR")

    assert not zar.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_create_zar_settings_view(sys_for_tools, caplog, tmpdir):
    opsys = sys_for_tools

    with opsys.tools.open_zar_creator() as zar:

        settings = zar.settings(
            overwrite=True, use_data_compression=False, zar_file=str(Path(tmpdir).joinpath("custom_name.ZAR"))
        )

        settings.overwrite = True
        settings.use_data_compression = False

        folder = Path(tmpdir)
        settings.zar_file = folder.joinpath("custom_name.ZAR").with_suffix(".ZAR")

        assert zar.overwrite
        assert not zar.use_data_compression
        assert zar.zar_file == folder / "custom_name.ZAR"

        settings.reset()

        assert not zar.overwrite
        assert zar.use_data_compression
        assert zar.zar_file == Path(opsys.filepath).with_suffix(".ZAR")

    assert not zar.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_create_zar_invalid_filepath(sys_for_tools, caplog):
    opsys = sys_for_tools

    name = "test.zar"
    with opsys.tools.open_zar_creator() as zar:
        with pytest.raises(ValueError) as excinfo:
            zar.zar_file = name

        assert (
            f"Failed to set the ZAR file to '{Path(name).with_suffix('.ZAR')}'. Please make sure the path is valid."
            in str(excinfo.value)
        )

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"overwrite": True},
        {"use_data_compression": False},
        {"zar_file": "custom_name.zar"},
        {"overwrite": True, "use_data_compression": False, "zar_file": "custom_name.zar"},
    ),
)
def test_exec_create_zar(sys_for_tools, tmp_path, caplog, settings):
    opsys = sys_for_tools
    if settings.get("zar_file", None) is not None:
        zar_path = tmp_path / settings.get("zar_file", None)
        settings["zar_file"] = zar_path

    try:
        out = opsys.tools.run_zar_creator(**settings)
    except FileExistsError:
        if not settings.get("overwrite", False):
            return
        raise

    assert out.metadata.zar_file.is_file()
    assert out.metadata.overwrite == settings.get("overwrite", False)
    assert out.metadata.use_data_compression == settings.get("use_data_compression", True)

    out.metadata.zar_file.unlink(missing_ok=True)

    assert_max_log_level(caplog.records, logging.WARNING)
