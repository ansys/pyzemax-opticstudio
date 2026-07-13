# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Tests for the CreateZPRJTool and RestoreZPRJTool."""

import logging
from pathlib import Path

import pytest

from ansys.zemax.opticstudio.enums.file_manager import FileSource, KnownFolder
from ansys.zemax.opticstudio.results.outputs.tools.file_manager import FileWithOverwrite

from ..utils import assert_max_log_level

logger = logging.getLogger(__name__)


class TestCreateZPRJTool:
    @pytest.fixture
    def sys_for_tools_t(self, sys_for_tools, tmp_path_factory):
        """Fixture to provide a system saved into a temp folder for ZPRJ tool tests."""
        tmp_dir = tmp_path_factory.mktemp("zprj_sys")
        sys = sys_for_tools

        if sys.project_directory is None:
            sys.convert_to_project_directory(tmp_dir)
        return sys

    def test_verify_default_settings(self, sys_for_tools_t, caplog):
        opsys = sys_for_tools_t

        with opsys.tools.open_create_zprj_tool() as zprj:
            assert zprj.is_open
            assert not zprj.overwrite
            assert zprj.use_data_compression
            assert zprj.zprj_file == Path(opsys.filepath).with_suffix(".zprj")

        assert not zprj.is_open
        assert_max_log_level(caplog.records, logging.INFO)

    def test_verify_reset_settings(self, sys_for_tools_t, caplog, tmp_path):
        opsys = sys_for_tools_t

        with opsys.tools.open_create_zprj_tool() as zprj:
            zprj.overwrite = True
            zprj.use_data_compression = False
            zprj.zprj_file = tmp_path / "custom.zprj"

            assert zprj.overwrite
            assert not zprj.use_data_compression
            assert zprj.zprj_file == tmp_path / "custom.zprj"

            zprj.reset_settings()

            assert not zprj.overwrite
            assert zprj.use_data_compression
            assert zprj.zprj_file == Path(opsys.filepath).with_suffix(".zprj")

        assert not zprj.is_open
        assert_max_log_level(caplog.records, logging.INFO)

    def test_verify_settings_view(self, sys_for_tools_t, caplog, tmp_path):
        opsys = sys_for_tools_t

        with opsys.tools.open_create_zprj_tool() as zprj:
            custom_path = tmp_path / "custom.zprj"
            sv = zprj.settings(overwrite=True, use_data_compression=False, zprj_file=custom_path)

            assert zprj.overwrite
            assert not zprj.use_data_compression
            assert zprj.zprj_file == custom_path

            sv.reset()

            assert not zprj.overwrite
            assert zprj.use_data_compression
            assert zprj.zprj_file == Path(opsys.filepath).with_suffix(".zprj")

        assert not zprj.is_open
        assert_max_log_level(caplog.records, logging.INFO)

    def test_invalid_filepath_raises(self, sys_for_tools_t, caplog):
        opsys = sys_for_tools_t

        with opsys.tools.open_create_zprj_tool() as zprj:
            name_t = "just_a_name_no_path.zprj"
            with pytest.raises(
                ValueError, match=f"Failed to set the ZPRJ file to '{name_t}'. Please make sure the path is valid."
            ):
                zprj.zprj_file = name_t

        assert_max_log_level(caplog.records, logging.INFO)

    def test_file_exists_raises_when_no_overwrite(self, sys_for_tools_t, caplog, tmp_path):
        opsys = sys_for_tools_t
        tmp_path.mkdir(exist_ok=True)

        out = opsys.tools.run_create_zprj_tool(zprj_file=tmp_path / "test.zprj", overwrite=True)
        assert out.metadata.zprj_file.is_file()

        with pytest.raises(FileExistsError):
            opsys.tools.run_create_zprj_tool(zprj_file=out.metadata.zprj_file, overwrite=False)

        out.metadata.zprj_file.unlink(missing_ok=True)
        assert_max_log_level(caplog.records, logging.ERROR)

    @pytest.mark.parametrize(
        "settings",
        (
            {},
            {"overwrite": True},
            {"use_data_compression": False},
            {"overwrite": True, "use_data_compression": False},
        ),
    )
    def test_exec_create_zprj(self, sys_for_tools_t, tmp_path, caplog, settings):
        opsys = sys_for_tools_t
        zprj_path = tmp_path / "archive.zprj"

        out = opsys.tools.run_create_zprj_tool(zprj_file=zprj_path, **settings)

        assert out.metadata.zprj_file.is_file()
        assert out.metadata.overwrite == settings.get("overwrite", False)
        assert out.metadata.use_data_compression == settings.get("use_data_compression", True)

        out.metadata.zprj_file.unlink(missing_ok=True)
        assert_max_log_level(caplog.records, logging.WARNING)

    def test_temp_settings(self, sys_for_tools_t, caplog, tmp_path):
        opsys = sys_for_tools_t

        with opsys.tools.open_create_zprj_tool() as zprj:
            original_file = zprj.zprj_file
            original_compression = zprj.use_data_compression

            with zprj.temp_settings(zprj_file=tmp_path / "temp.zprj", use_data_compression=False):
                assert zprj.zprj_file == tmp_path / "temp.zprj"
                assert not zprj.use_data_compression

            assert zprj.zprj_file == original_file
            assert zprj.use_data_compression == original_compression

        assert_max_log_level(caplog.records, logging.INFO)


class TestRestoreZPRJTool:
    @pytest.fixture()
    def zprj_file_t(self, sys_for_tools, tmp_path):
        """Create a ZPRJ archive to restore from, then clean up."""
        opsys = sys_for_tools
        zprj_path = tmp_path / "restore_test.zprj"
        if opsys.project_directory is None:
            opsys.convert_to_project_directory(tmp_path)
        out = opsys.tools.run_create_zprj_tool(zprj_file=zprj_path, overwrite=True)
        res = out.metadata.zprj_file
        logger.info(f"Created ZPRJ file for testing at {res}")
        yield res
        out.metadata.zprj_file.unlink(missing_ok=True)

    def test_verify_default_settings(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            assert zprj.is_open
            assert zprj.zprj_file is None
            assert zprj.output_folder is None
            assert isinstance(zprj.files_in_use, list)
            assert isinstance(zprj.additional_files, list)

        assert not zprj.is_open
        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_zprj_file(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            assert zprj.zprj_file == zprj_file_t.with_suffix(".zprj")

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_invalid_zprj_filepath_raises(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            with pytest.raises(ValueError, match="Failed to set the zprj file"):
                zprj.zprj_file = "just_a_name_no_path.zprj"

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_output_folder(self, sys_for_tools, zprj_file_t, caplog, tmp_path):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            zprj.output_folder = tmp_path
            assert zprj.output_folder == tmp_path

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_invalid_output_folder_raises(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with pytest.raises(ValueError, match="Failed to set the output folder"):
                zprj.output_folder = "relative_no_root"

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_files_in_use_populated_after_set_zprj(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            # Files list is populated based on the archive contents
            assert isinstance(zprj.files_in_use, list)
            assert all(isinstance(f, FileWithOverwrite) for f in zprj.files_in_use)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_getter(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            assert zprj.all_to in ("project", "root", "mixed")

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_setter_project(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            zprj.all_to = "project"
            assert zprj.all_to == "project"

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_setter_root(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            zprj.all_to = "root"
            for file in zprj.files_in_use:
                if file.known_folder != KnownFolder.Project:
                    assert file.source == FileSource.Root

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_setter_mixed_warns(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with caplog.at_level(logging.WARNING):
                zprj.all_to = "mixed"
            assert any("Mixed" in r.message for r in caplog.records if r.levelno == logging.WARNING)

    def test_all_to_setter_invalid_raises(self, sys_for_tools, zprj_file_t):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with pytest.raises(ValueError, match="Invalid value for all_to"):
                zprj.all_to = "invalid"

    def test_overwrite_getter(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            assert zprj.overwrite in ("all", "none", "mixed")

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_overwrite_setter_all(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            if not zprj.files_in_use:
                pytest.skip("No files in archive.")
            zprj.overwrite = "all"
            assert zprj.overwrite == "all"
            assert all(f.overwrite for f in zprj.files_in_use)

        assert_max_log_level(caplog.records, logging.INFO)

    def test_overwrite_setter_none(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            if not zprj.files_in_use:
                pytest.skip("No files in archive.")
            zprj.overwrite = "all"
            zprj.overwrite = "none"
            assert zprj.overwrite == "none"
            assert not any(f.overwrite for f in zprj.files_in_use)

        assert_max_log_level(caplog.records, logging.INFO)

    def test_overwrite_setter_mixed_warns(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with caplog.at_level(logging.WARNING):
                zprj.overwrite = "mixed"
            assert any("Mixed" in r.message for r in caplog.records if r.levelno == logging.WARNING)

    def test_overwrite_setter_invalid_raises(self, sys_for_tools, zprj_file_t):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with pytest.raises(ValueError, match="Invalid value for overwrite"):
                zprj.overwrite = "invalid"

    def test_set_file_overwrite(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            if not zprj.files_in_use:
                pytest.skip("No files in archive.")
            zprj.set_file_overwrite(0, True)
            assert zprj.files_in_use[0].overwrite is True
            zprj.set_file_overwrite(0, False)
            assert zprj.files_in_use[0].overwrite is False

        assert_max_log_level(caplog.records, logging.INFO)

    def test_set_file_overwrite_invalid_index_raises(self, sys_for_tools, zprj_file_t):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with pytest.raises(ValueError, match="No file found with id"):
                zprj.set_file_overwrite(9999, True)

    def test_set_group_overwrite(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            if not zprj.files_in_use:
                pytest.skip("No files in archive.")
            first_folder = zprj.files_in_use[0].known_folder.name
            zprj.set_group_overwrite(first_folder, True)
            for file in zprj.files_in_use:
                if file.known_folder.name == first_folder:
                    assert file.overwrite is True

        assert_max_log_level(caplog.records, logging.INFO)

    def test_set_group_to_project_warns_for_project_folder(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with caplog.at_level(logging.WARNING):
                zprj.set_group_to_project("Project")
            assert any("project folder" in r.message.lower() for r in caplog.records if r.levelno == logging.WARNING)

    def test_set_group_to_root_warns_for_project_folder(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with caplog.at_level(logging.WARNING):
                zprj.set_group_to_root("project")
            assert any("project folder" in r.message.lower() for r in caplog.records if r.levelno == logging.WARNING)

    def test_show_current_cache_logs_info(self, sys_for_tools, zprj_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            with caplog.at_level(logging.INFO):
                zprj.show_current_cache()

        info_messages = [r.message for r in caplog.records if r.levelno == logging.INFO]
        assert any("files in use" in m.lower() for m in info_messages)
        assert any("additional files" in m.lower() for m in info_messages)

    @pytest.mark.parametrize(
        "overwrite",
        ("none", "all"),
    )
    def test_exec_restore_zprj(self, sys_for_tools, zprj_file_t, tmp_path, caplog, overwrite):
        opsys = sys_for_tools

        out = opsys.tools.run_restore_zprj_tool(
            zprj_file=zprj_file_t,
            output_folder=tmp_path,
            **({"overwrite": overwrite} if overwrite is not None else {}),
        )

        assert out.metadata.zprj_file == zprj_file_t.with_suffix(".zprj")
        assert out.metadata.output_folder == tmp_path
        assert isinstance(out.metadata.files_in_use, list)
        assert isinstance(out.metadata.additional_files, list)
        assert out.metadata.all_to in ("project", "root", "mixed")

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_verify_settings_view(self, sys_for_tools, zprj_file_t, tmp_path, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            sv = zprj.settings(zprj_file=zprj_file_t, output_folder=tmp_path, overwrite="all")

            assert zprj.zprj_file == zprj_file_t.with_suffix(".zprj")
            assert zprj.output_folder == tmp_path
            if zprj.files_in_use:
                assert zprj.overwrite == "all"

            sv.reset()

        assert not zprj.is_open
        assert_max_log_level(caplog.records, logging.WARNING)

    def test_temp_settings(self, sys_for_tools, zprj_file_t, tmp_path, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_restore_zprj_tool() as zprj:
            zprj.zprj_file = zprj_file_t
            original_overwrite_flags = [f.overwrite for f in zprj.files_in_use]

            with zprj.temp_settings(output_folder=tmp_path, overwrite="all"):
                assert zprj.output_folder == tmp_path
                if zprj.files_in_use:
                    assert zprj.overwrite == "all"

            restored_flags = [f.overwrite for f in zprj.files_in_use]
            assert restored_flags == original_overwrite_flags

        assert not zprj.is_open
        assert_max_log_level(caplog.records, logging.WARNING)
