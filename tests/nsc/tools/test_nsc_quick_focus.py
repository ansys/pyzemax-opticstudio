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

import logging

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, evaluate_lazy_settings


@pytest.fixture(scope="module")
def nsc_sys_for_qf(zos_conn):
    zos_conn.close_all_analyses()
    opsys = zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.NscSystem = opsys.convert_to_nsc()

    # Combine detectors into one sensor plane
    detectors = list(opsys.filter_type("DetectorRectangle"))
    furthest_detector = max(detectors, key=lambda d: max(d.x.value, d.y.value))
    det_extent = 3 * (furthest_detector.y.value + furthest_detector.y_half_width.value)  # type: ignore
    for det in detectors:
        if det.y.value.m == 0.0:  # keep just the on-axis detector
            det.name = "Sensor"
            det.x_half_width = det_extent
            det.y_half_width = det_extent
            det.material = "ABSORB"
        else:
            opsys.remove(det)

    sensor = opsys["Sensor"].infer_as("DetectorRectangle")
    # Shift the sensor away from the focus for testing purposes
    sensor.z = 10
    sensor.x = -3
    sensor.y = 4
    sensor.tx = 18.7
    sensor.ty = -9.9
    sensor.tz = 13.3

    try:
        opsys_.tools.run_sequence_generator(
            mode="straight-through-paths",
            clear_existing=True,
            enable_auto_grouping=True,
        )
    except Exception as ex:
        pytest.skip(f"Sequence selector tool unavailable in this environment: {ex}")

    if len(opsys_.sequences) == 0:
        pytest.skip("No sequences were generated in this sample system")

    yield opsys_


def test_verify_quick_focus_default_settings(nsc_sys_for_qf, caplog):
    opsys = nsc_sys_for_qf

    with opsys.tools.open_quick_focus() as qf:
        assert qf.is_open

        assert qf.detector is opsys["Sensor"]
        assert qf.sequence == "Direct"
        assert qf.snap_to_sequence == "SEQ1"
        assert qf.enable_first_ray_snapping is False
        assert qf.criterion == "spot"
        assert qf.wavelength == "all"
        assert qf.sampling == 257

    assert not qf.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"detector": "Sensor", "sequence": "PassThroughStop"},
        {"sequence": "SEQ2", "enable_first_ray_snapping": True},
        {"sequence": "Direct", "snap_to_sequence": "SEQ3", "wavelength": "primary"},
        {"criterion": "xspot", "sampling": 513, "sequence": "SEQ3"},
    ),
)
def test_exec_quick_focus(nsc_sys_for_qf, settings, caplog):
    opsys = nsc_sys_for_qf
    sensor = opsys["Sensor"].infer_as("DetectorRectangle")
    initial_sensor_rot, initial_sensor_pos = sensor.global_transform

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with opsys.temp_params():
        out = opsys.tools.run_quick_focus(**settings)

        assert np.abs(out.coordinate_transform - np.eye(4)).max() > 0

        # Execution time should be well under 200 ms for this tool
        assert out.metadata.exec_time < zmx.Quantity("200ms")

    reset_sensor_rot, reset_sensor_pos = sensor.global_transform
    assert np.allclose(initial_sensor_rot, reset_sensor_rot)
    assert np.allclose(initial_sensor_pos, reset_sensor_pos)

    assert_max_log_level(caplog.records, logging.INFO)
