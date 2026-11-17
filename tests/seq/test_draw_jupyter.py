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

"""Exercise sequential drawing in a real Jupyter kernel."""

import base64
from pathlib import Path
import sys
from textwrap import dedent

from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_notebook
import pytest


@pytest.mark.parametrize("jupyter_backend", (None, "static", "client", "server", "trame", "html", "none"))
def test_draw_jupyter(jupyter_backend, zos_version, tmp_path):
    version = str(zos_version) if isinstance(zos_version, Path) else str(zos_version.info)
    notebook = new_notebook(
        cells=[
            new_code_cell(
                dedent(
                    f"""\
                    from pathlib import Path
                    import sys
                    import warnings

                    import pyvista as pv
                    import ansys.zemax.opticstudio as zmx

                    assert Path(sys.executable).resolve() == Path({sys.executable!r}).resolve()
                    assert zmx.env.is_jupyter()
                    zmx.auto_configure(log_level="WARNING", log_to_stream=False, rich_tracebacks=False)
                    assert pv.global_theme.jupyter_backend == "trame"
                    """
                )
            ),
            new_code_cell(
                dedent(
                    f"""\
                    with zmx.launch_zos(version={version!r}) as zos:
                        zos.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
                        try:
                            with warnings.catch_warnings():
                                warnings.simplefilter("error", UserWarning)
                                plotter = zos.primary_system.draw(
                                    off_screen=True, jupyter_backend={jupyter_backend!r}
                                )
                            assert isinstance(plotter, pv.Plotter)
                            assert plotter.notebook
                            if {jupyter_backend!r} == "none":
                                assert plotter.last_image is not None
                                assert plotter.last_image.max() > plotter.last_image.min()
                            else:
                                assert plotter.renderer.actors
                        finally:
                            pv.close_all()
                    """
                )
            ),
        ]
    )
    client = NotebookClient(notebook, kernel_name="python3", timeout=180)
    kernel_spec = client.create_kernel_manager().kernel_spec
    assert kernel_spec is not None
    # Do not let a user-installed kernelspec select an interpreter outside the test environment.
    kernel_spec.argv = [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"]
    executed = client.execute(cwd=str(tmp_path))

    displays = [
        output.data for output in executed.cells[-1].outputs if output.output_type in ("display_data", "execute_result")
    ]
    if jupyter_backend == "none":
        assert not displays
    elif jupyter_backend == "static":
        images = [data["image/png"] for data in displays if "image/png" in data]
        assert images
        assert all(base64.b64decode(image).startswith(b"\x89PNG\r\n\x1a\n") for image in images)
    else:
        assert any(data.get("text/html") or data.get("application/vnd.jupyter.widget-view+json") for data in displays)
        assert not any("image/png" in data for data in displays), "Interactive backend fell back to a static image"
