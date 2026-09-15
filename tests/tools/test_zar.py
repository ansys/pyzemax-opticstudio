# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Test ZAR tool."""

import logging
from pathlib import Path

import pytest

from ..utils import assert_max_log_level


class TestCreateZAR:
    def test_verify_create_zar_default_settings(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_zar_creator() as zar:
            assert zar.is_open
            assert not zar.overwrite
            assert zar.use_data_compression
            assert zar.zar_file == Path(opsys.filepath).with_suffix(".ZAR")

        assert not zar.is_open

        assert_max_log_level(caplog.records, logging.INFO)

    def test_verify_reset_settings(self, sys_for_tools, caplog, tmpdir):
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

    def test_verify_settings_view(self, sys_for_tools, caplog, tmpdir):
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

    def test_invalid_filepath(self, sys_for_tools, caplog):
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
    def test_exec_create_zar(self, sys_for_tools, tmp_path, caplog, settings):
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


class TestRestoreZAR:
    @pytest.fixture(
        params=(
            {},
            {"overwrite": True},
            {"use_data_compression": False},
            {"zar_file": "custom_name.zar"},
            {"overwrite": True, "use_data_compression": False, "zar_file": "custom_name.zar"},
        ),
    )
    def zar_file_t(self, sys_for_tools, tmp_path, request):
        opsys = sys_for_tools
        settings = request.param
        if settings.get("zar_file", None) is not None:
            zar_path = tmp_path / settings.get("zar_file", None)
            settings["zar_file"] = zar_path

        try:
            out = opsys.tools.run_zar_creator(**settings)
        except FileExistsError:
            if not settings.get("overwrite", False):
                return
            raise

        res = out.metadata.zar_file
        yield res

        out.metadata.zar_file.unlink(missing_ok=True)

    def test_verify_default_settings(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_zar_restorer() as zar:
            assert zar.zar_file == Path(".")
            assert not zar.to_project_directory
            assert len(zar.file_status) == 0
            assert zar.output_folder == Path(sys_for_tools.filepath).parent

        assert not zar.is_open

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_verify_reset_settings(self, sys_for_tools, zar_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_zar_restorer() as zar:
            zar.zar_file = zar_file_t
            zar.to_project_directory = True

            assert zar.zar_file == zar_file_t
            assert zar.to_project_directory

            zar.reset_settings()

            assert zar.zar_file == zar_file_t
            assert not zar.to_project_directory

        assert not zar.is_open

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_verify_settings_view(self, sys_for_tools, zar_file_t, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_zar_restorer() as zar:

            settings = zar.settings(zar_file=str(zar_file_t), to_project_directory=True)

            settings.zar_file = zar_file_t
            settings.to_project_directory = True

            assert zar.zar_file == zar_file_t
            assert zar.to_project_directory

            settings.reset()

            assert zar.zar_file == zar_file_t
            assert not zar.to_project_directory

        assert not zar.is_open

        assert_max_log_level(caplog.records, logging.WARNING)

    @pytest.mark.parametrize(
        "settings",
        (
            {},
            {"to_project_directory": True},
        ),
    )
    def test_exec_restore_zar(self, sys_for_tools, zar_file_t, caplog, tmpdir, settings):
        opsys = sys_for_tools

        out = opsys.tools.run_zar_restorer(
            zar_file=zar_file_t, output_folder=tmpdir, to_project_directory=settings.get("to_project_directory", False)
        )

        assert out.metadata.zar_file == zar_file_t
        assert out.metadata.to_project_directory == settings.get("to_project_directory", False)

        if settings.get("to_project_directory", False):
            assert sys_for_tools.project_directory is not None
        else:
            assert sys_for_tools.project_directory is None

        assert len(out.metadata.file_status) > 0

        assert_max_log_level(caplog.records, logging.WARNING)
