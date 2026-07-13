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

"""Tests for the FileManager and ProjectToFileConverter tools."""

import logging
from pathlib import Path

import pytest

from ansys.zemax.opticstudio.enums.file_manager import FileSource, KnownFolder
from ansys.zemax.opticstudio.results.outputs.tools.file_manager import File, FileWithOverwrite

from ..utils import assert_max_log_level


class TestFileManager:
    def test_open_and_close(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            assert fm.is_open

        assert not fm.is_open
        assert_max_log_level(caplog.records, logging.INFO)

    def test_initial_state(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            assert isinstance(fm.files_in_use, list)
            assert isinstance(fm.additional_files, list)
            assert fm.all_to in ("project", "root", "mixed")
            assert fm.num_of_files == len(fm.files_in_use) + len(fm.additional_files)

        assert_max_log_level(caplog.records, logging.INFO)

    def test_set_all_to_project(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            fm.set_all_to_project()
            assert fm.all_to == "project"
            for file in fm.files_in_use:
                assert file.source == FileSource.Project

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_all_to_root(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            fm.set_all_to_root()
            # Files with KnownFolder.Project remain unchanged; all others are Root
            for file in fm.files_in_use:
                if file.known_folder != KnownFolder.Project:
                    assert file.source == FileSource.Root

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_setter_project(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            fm.all_to = "project"
            assert fm.all_to == "project"

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_setter_root(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            fm.all_to = "root"
            for file in fm.files_in_use:
                if file.known_folder != KnownFolder.Project:
                    assert file.source == FileSource.Root

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_all_to_setter_mixed_warns(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with caplog.at_level(logging.WARNING):
                fm.all_to = "mixed"
            assert any("Mixed" in r.message for r in caplog.records if r.levelno == logging.WARNING)

    def test_all_to_setter_invalid_raises(self, sys_for_tools):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with pytest.raises(ValueError, match="Invalid value for all_to"):
                fm.all_to = "invalid"

    def test_set_file_to_project_by_index(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            if not fm.files_in_use:
                pytest.skip("No files in use for this system.")

            # Ensure at least one non-Project-folder file to work with
            candidates = [i for i, f in enumerate(fm.files_in_use) if f.known_folder != KnownFolder.Project]
            if not candidates:
                pytest.skip("All files are in the Project folder.")

            idx = candidates[0]
            fm.set_file_to_root(idx)
            fm.set_file_to_project(idx)
            assert fm.files_in_use[idx].source == FileSource.Project

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_file_to_root_by_index(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            if not fm.files_in_use:
                pytest.skip("No files in use for this system.")

            candidates = [i for i, f in enumerate(fm.files_in_use) if f.known_folder != KnownFolder.Project]
            if not candidates:
                pytest.skip("All files are in the Project folder.")

            idx = candidates[0]
            fm.set_all_to_project()
            fm.set_file_to_root(idx)
            assert fm.files_in_use[idx].source == FileSource.Root

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_file_to_project_by_file_object(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            candidates = [f for f in fm.files_in_use if f.known_folder != KnownFolder.Project]
            if not candidates:
                pytest.skip("All files are in the Project folder.")

            target = candidates[0]
            fm.set_file_to_root(target)
            fm.set_file_to_project(target)
            assert target.source == FileSource.Project

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_file_to_root_by_file_object(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            candidates = [f for f in fm.files_in_use if f.known_folder != KnownFolder.Project]
            if not candidates:
                pytest.skip("All files are in the Project folder.")

            target = candidates[0]
            fm.set_all_to_project()
            fm.set_file_to_root(target)
            assert target.source == FileSource.Root

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_file_invalid_index_raises(self, sys_for_tools):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with pytest.raises(ValueError, match="No file found with id"):
                fm.set_file_to_project(9999)

    def test_set_file_invalid_type_raises(self, sys_for_tools):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with pytest.raises(TypeError, match="target must be of type File or int"):
                fm.set_file_to_project("not_a_file")

    def test_set_group_to_project(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            # Find a non-Project known folder that is represented
            non_project_groups = {f.known_folder.name for f in fm.files_in_use if f.known_folder != KnownFolder.Project}
            if not non_project_groups:
                pytest.skip("No non-Project known-folder groups present.")

            group = next(iter(non_project_groups))
            fm.set_group_to_root(group)
            fm.set_group_to_project(group)
            for file in fm.files_in_use:
                if file.known_folder.name == group:
                    assert file.source == FileSource.Project

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_group_to_root(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            non_project_groups = {f.known_folder.name for f in fm.files_in_use if f.known_folder != KnownFolder.Project}
            if not non_project_groups:
                pytest.skip("No non-Project known-folder groups present.")

            group = next(iter(non_project_groups))
            fm.set_all_to_project()
            fm.set_group_to_root(group)
            for file in fm.files_in_use:
                if file.known_folder.name == group:
                    assert file.source == FileSource.Root

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_group_to_project_warns_for_project_folder(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with caplog.at_level(logging.WARNING):
                fm.set_group_to_project("Project")
            assert any("project folder" in r.message.lower() for r in caplog.records if r.levelno == logging.WARNING)

    def test_set_group_to_root_warns_for_project_folder(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with caplog.at_level(logging.WARNING):
                fm.set_group_to_root("project")
            assert any("project folder" in r.message.lower() for r in caplog.records if r.levelno == logging.WARNING)

    def test_get_file(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            if not fm.files_in_use:
                pytest.skip("No files in use for this system.")

            retrieved = fm.get_file(0)
            assert retrieved is fm.files_in_use[0]

            assert fm.get_file(9999) is None

        assert_max_log_level(caplog.records, logging.INFO)

    def test_get_files_in_group(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            if not fm.files_in_use:
                pytest.skip("No files in use for this system.")

            first_folder = fm.files_in_use[0].known_folder
            group = fm.get_files_in_group(first_folder.name)
            assert all(f.known_folder == first_folder for f in group)

        assert_max_log_level(caplog.records, logging.INFO)

    def test_add_additional_file_via_file_object(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            initial_count = len(fm.additional_files)
            extra = File(
                name="test.cfg",
                known_folder=KnownFolder.Configs,
                relative_path="",
                source=FileSource.Project,
            )
            fm.add_additional_file(extra)
            assert len(fm.additional_files) == initial_count + 1
            assert fm.additional_files[-1] is extra

        assert_max_log_level(caplog.records, logging.INFO)

    def test_add_additional_file_via_path_outside_project_warns(self, sys_for_tools, caplog, tmp_path):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            initial_count = len(fm.additional_files)
            outside_path = tmp_path / "some_file.cfg"
            outside_path.touch()

            with caplog.at_level(logging.WARNING):
                fm.add_additional_file(outside_path)

            # No file should have been added
            assert len(fm.additional_files) == initial_count
            assert any("project directory" in r.message.lower() for r in caplog.records if r.levelno == logging.WARNING)

    def test_add_additional_file_invalid_type_raises(self, sys_for_tools):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with pytest.raises(TypeError, match="file must be of type File or Path"):
                fm.add_additional_file(42)

    def test_remove_additional_file_by_index(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            extra = File(
                name="test.cfg",
                known_folder=KnownFolder.Configs,
                relative_path="",
                source=FileSource.Project,
            )
            fm.add_additional_file(extra)
            count_after_add = len(fm.additional_files)
            fm.remove_additional_file(count_after_add - 1)
            assert len(fm.additional_files) == count_after_add - 1

        assert_max_log_level(caplog.records, logging.INFO)

    def test_remove_additional_file_by_file_object(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            extra = File(
                name="test.cfg",
                known_folder=KnownFolder.Configs,
                relative_path="",
                source=FileSource.Project,
            )
            fm.add_additional_file(extra)
            count_after_add = len(fm.additional_files)
            fm.remove_additional_file(extra)
            assert len(fm.additional_files) == count_after_add - 1

        assert_max_log_level(caplog.records, logging.INFO)

    def test_remove_additional_file_invalid_index_raises(self, sys_for_tools):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with pytest.raises(ValueError, match="No additional file found with id"):
                fm.remove_additional_file(9999)

    def test_remove_additional_file_invalid_type_raises(self, sys_for_tools):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with pytest.raises(TypeError, match="file must be of type File or int"):
                fm.remove_additional_file("not_valid")

    def test_get_additional_file(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            extra = File(
                name="test.cfg",
                known_folder=KnownFolder.Configs,
                relative_path="",
                source=FileSource.Project,
            )
            fm.add_additional_file(extra)
            idx = len(fm.additional_files) - 1
            assert fm.get_additional_file(idx) is extra
            assert fm.get_additional_file(9999) is None

        assert_max_log_level(caplog.records, logging.INFO)

    def test_show_current_cache_logs_info(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            with caplog.at_level(logging.INFO):
                fm.show_current_cache()

        info_messages = [r.message for r in caplog.records if r.levelno == logging.INFO]
        assert any("files in use" in m.lower() for m in info_messages)
        assert any("additional files" in m.lower() for m in info_messages)

    @pytest.mark.parametrize("all_to", ("project", "root"))
    def test_exec_run(self, sys_for_tools, caplog, all_to):
        opsys = sys_for_tools

        out = opsys.tools.run_file_manager(all_to=all_to)

        assert isinstance(out.metadata.files_in_use, list)
        assert isinstance(out.metadata.additional_files, list)
        assert out.metadata.all_to in ("project", "root", "mixed")

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_exec_run_default(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        out = opsys.tools.run_file_manager()

        assert isinstance(out.metadata.files_in_use, list)
        assert isinstance(out.metadata.additional_files, list)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_settings_view(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            sv = fm.settings(all_to="project")
            sv.all_to = "root"
            # Setter should propagate to the tool
            for file in fm.files_in_use:
                if file.known_folder != KnownFolder.Project:
                    assert file.source == FileSource.Root

            sv.reset()

        assert not fm.is_open
        assert_max_log_level(caplog.records, logging.WARNING)

    def test_temp_settings(self, sys_for_tools, caplog):
        opsys = sys_for_tools

        with opsys.tools.open_file_manager() as fm:
            fm.set_all_to_project()
            original_sources = [f.source for f in fm.files_in_use]

            with fm.temp_settings(all_to="root"):
                for file in fm.files_in_use:
                    if file.known_folder != KnownFolder.Project:
                        assert file.source == FileSource.Root

            restored_sources = [f.source for f in fm.files_in_use]
            assert restored_sources == original_sources

        assert_max_log_level(caplog.records, logging.WARNING)


class TestProjectToFileConverter:
    @pytest.fixture
    def sys_in_project_dir(self, sys_for_tools, tmp_path_factory):
        """Save the system into a temp folder and convert to project directory mode."""
        tmp_dir = tmp_path_factory.mktemp("ptf_sys")
        opsys = sys_for_tools
        if opsys.project_directory is None:
            opsys.convert_to_project_directory(tmp_dir)
        return opsys

    def test_open_and_close(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            assert ptf.is_open

        assert not ptf.is_open
        assert_max_log_level(caplog.records, logging.WARNING)

    def test_initial_state(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            assert isinstance(ptf.files_in_use, list)
            assert ptf.overwrite in ("all", "none", "mixed")
            assert isinstance(ptf.output_folder, Path)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_files_in_use_populated(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            assert len(ptf.files_in_use) > 0
            assert all(isinstance(f, FileWithOverwrite) for f in ptf.files_in_use)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_output_folder(self, sys_in_project_dir, caplog, tmp_path):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            ptf.output_folder = tmp_path
            assert ptf.output_folder == tmp_path

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_overwrite_setter_all(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            if not ptf.files_in_use:
                pytest.skip("No files in use.")
            ptf.overwrite = "all"
            assert ptf.overwrite == "all"
            assert all(f.overwrite for f in ptf.files_in_use)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_overwrite_setter_none(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            if not ptf.files_in_use:
                pytest.skip("No files in use.")
            ptf.overwrite = "all"
            ptf.overwrite = "none"
            assert ptf.overwrite == "none"
            assert not any(f.overwrite for f in ptf.files_in_use)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_overwrite_setter_mixed_warns(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            with caplog.at_level(logging.WARNING):
                ptf.overwrite = "mixed"
            assert any("Mixed" in r.message for r in caplog.records if r.levelno == logging.WARNING)

    def test_overwrite_setter_invalid_raises(self, sys_in_project_dir):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            with pytest.raises(ValueError, match="Invalid value for overwrite"):
                ptf.overwrite = "invalid"

    def test_set_file_overwrite(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            if not ptf.files_in_use:
                pytest.skip("No files in use.")
            ptf.set_file_overwrite(0, True)
            assert ptf.files_in_use[0].overwrite is True
            ptf.set_file_overwrite(0, False)
            assert ptf.files_in_use[0].overwrite is False

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_set_file_overwrite_invalid_index_raises(self, sys_in_project_dir):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            with pytest.raises(ValueError, match="No file found with id"):
                ptf.set_file_overwrite(9999, True)

    def test_set_group_overwrite(self, sys_in_project_dir, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            if not ptf.files_in_use:
                pytest.skip("No files in use.")
            first_folder = ptf.files_in_use[0].known_folder.name
            ptf.set_group_overwrite(first_folder, True)
            for file in ptf.files_in_use:
                if file.known_folder.name == first_folder:
                    assert file.overwrite is True
            ptf.set_group_overwrite(first_folder, False)
            for file in ptf.files_in_use:
                if file.known_folder.name == first_folder:
                    assert file.overwrite is False

        assert_max_log_level(caplog.records, logging.WARNING)

    @pytest.mark.parametrize("overwrite", ("none", "all"))
    def test_exec_run(self, sys_in_project_dir, tmp_path, caplog, overwrite):
        opsys = sys_in_project_dir

        out = opsys.tools.run_project_to_file_converter(
            output_folder=tmp_path,
            overwrite=overwrite,
        )

        assert isinstance(out.metadata.output_folder, Path)
        assert isinstance(out.metadata.files_in_use, list)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_exec_run_default(self, sys_in_project_dir, tmp_path, caplog):
        opsys = sys_in_project_dir

        out = opsys.tools.run_project_to_file_converter(output_folder=tmp_path)

        assert isinstance(out.metadata.output_folder, Path)
        assert isinstance(out.metadata.files_in_use, list)

        assert_max_log_level(caplog.records, logging.WARNING)

    def test_settings_view(self, sys_in_project_dir, tmp_path, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            sv = ptf.settings(output_folder=tmp_path, overwrite="all")
            assert ptf.output_folder == tmp_path
            if ptf.files_in_use:
                assert ptf.overwrite == "all"

            sv.reset()

        assert not ptf.is_open
        assert_max_log_level(caplog.records, logging.WARNING)

    def test_temp_settings(self, sys_in_project_dir, tmp_path, caplog):
        opsys = sys_in_project_dir

        with opsys.tools.open_project_to_file_converter() as ptf:
            original_overwrite_flags = [f.overwrite for f in ptf.files_in_use]

            with ptf.temp_settings(output_folder=tmp_path, overwrite="all"):
                assert ptf.output_folder == tmp_path
                if ptf.files_in_use:
                    assert ptf.overwrite == "all"

            restored_flags = [f.overwrite for f in ptf.files_in_use]
            assert restored_flags == original_overwrite_flags

        assert not ptf.is_open
        assert_max_log_level(caplog.records, logging.WARNING)
