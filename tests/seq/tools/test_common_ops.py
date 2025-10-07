"""Test common tool operations."""

import logging

import pytest

from ...utils import (
    assert_export_import_task_settings_json,
    assert_max_log_level,
    evaluate_lazy_settings,
)


@pytest.mark.parametrize(
    "tool_name_settings",
    (
        (
            "quick_focus",
            {
                "criterion": "wavefront",
                "use_centroid": True,
            },
        ),
    ),
)
def test_tool_export_import_settings_json(seq_sys_for_tools, tool_name_settings, tmp_path, caplog):
    opsys = seq_sys_for_tools

    name, settings = tool_name_settings
    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with getattr(opsys.tools, f"open_{name}")() as an:
        assert_export_import_task_settings_json(an, tmp_path, **settings)

    assert_max_log_level(caplog.records, logging.INFO)
