# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Static contracts and reproducibility of the generated POP overloads."""

import ast
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys

import pytest

from ansys.zemax.opticstudio.analyses.pop import _BEAM_PARAMETERS, _FIBER_PARAMETERS

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    ROOT / r"src\ansys\zemax\opticstudio\analyses\pop.py",
    ROOT / r"src\ansys\zemax\opticstudio\analyses\ops\seq.py",
)


def _generator():
    spec = spec_from_file_location("generate_pop_stubs", ROOT / "scripts" / "generate_pop_stubs.py")
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _structural_tree(source):
    tree = ast.parse(source)
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                imports.append((getattr(node, "level", 0), getattr(node, "module", ""), alias.name, alias.asname))
    tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
    return sorted(set(imports), key=str), ast.dump(tree, include_attributes=False)


@pytest.mark.parametrize("source", SOURCES, ids=("analysis", "helpers"))
def test_generated_pop_stubs_are_current(source):
    generator = _generator()
    expected = generator.generate(source, _BEAM_PARAMETERS)
    actual = source.with_suffix(".pyi").read_text(encoding="utf-8")
    assert _structural_tree(expected) == _structural_tree(actual)


@pytest.mark.parametrize("source", SOURCES, ids=("analysis", "helpers"))
def test_stub_preserves_module_and_class_surface(source):
    runtime = ast.parse(source.read_text(encoding="utf-8"))
    stub = ast.parse(source.with_suffix(".pyi").read_text(encoding="utf-8"))

    def definitions(nodes):
        return {node.name for node in nodes if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}

    def variables(nodes):
        names = set()
        for node in nodes:
            if isinstance(node, ast.Assign):
                names.update(target.id for target in node.targets if isinstance(target, ast.Name))
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names.add(node.target.id)
            elif isinstance(node, ast.Import):
                names.update(alias.asname or alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.update(alias.asname or alias.name for alias in node.names)
            elif isinstance(node, ast.If):
                names.update(variables(node.body))
        return names

    assert definitions(runtime.body) == definitions(stub.body)
    assert variables(runtime.body) <= variables(stub.body)
    for runtime_class in (node for node in runtime.body if isinstance(node, ast.ClassDef)):
        stub_class = next(
            node for node in stub.body if isinstance(node, ast.ClassDef) and node.name == runtime_class.name
        )
        assert definitions(runtime_class.body) == definitions(stub_class.body)
        assert variables(runtime_class.body) <= variables(stub_class.body)
        assert [ast.unparse(base) for base in runtime_class.bases] == [ast.unparse(base) for base in stub_class.bases]
        for member in runtime_class.body:
            if not isinstance(member, ast.FunctionDef) or member.name in (
                "run",
                "settings",
                "temp_settings",
                "run_physical_optics_propagation",
            ):
                continue
            counterparts = [
                node
                for node in stub_class.body
                if isinstance(node, ast.FunctionDef)
                and node.name == member.name
                and [ast.unparse(d) for d in node.decorator_list] == [ast.unparse(d) for d in member.decorator_list]
            ]
            assert len(counterparts) == 1
            assert ast.dump(counterparts[0].args, include_attributes=False) == ast.dump(
                member.args, include_attributes=False
            )
            if member.returns is not None:
                assert ast.dump(counterparts[0].returns, include_attributes=False) == ast.dump(
                    member.returns, include_attributes=False
                )


def test_pop_overloads_typecheck(tmp_path):
    lines = [
        "from typing import assert_type",
        "from ansys.zemax.opticstudio.analyses.pop import PhysicalOpticsPropagationAnalysis",
        "from ansys.zemax.opticstudio.analyses.pop import _TY_FIBER",
        "from ansys.zemax.opticstudio.analyses.ops.seq import SeqAnalyses, SeqSystemAnalyses",
        "from ansys.zemax.opticstudio.opsys import SeqSystem",
        "from ansys.zemax.opticstudio.task import ConfigSettingsView",
        "from ansys.zemax.opticstudio.utilities._type_aliases import RealQuantityTy",
        "from ansys.zemax.opticstudio.results.outputs.analyses.pop import PhysicalOpticsPropagationOutput",
        "def check(an: PhysicalOpticsPropagationAnalysis, opsys: SeqSystem, flag: bool, "
        "fiber_kind: _TY_FIBER, optional_fiber: _TY_FIBER | None) -> None:",
        "    assert_type(an.total_power, RealQuantityTy)",
    ]

    def arguments(kind, parameters, prefix=""):
        result = [f'{prefix}type="{kind}"' if prefix else f'beam_type="{kind}"']
        for name in parameters:
            value = (
                "1"
                if name in ("order_x", "order_y", "seed")
                else "1.0" if name == "scale" else '"1 mrad"' if name.startswith("angle_") else '"25 um"'
            )
            result.append(f"{prefix}{name}={value}")
        if kind in ("file", "dll", "multimode"):
            result.append(
                f'{prefix}file="example.{"dll" if kind == "dll" else "zmm" if kind == "multimode" else "zbf"}"'
                if prefix
                else 'beam_file="example.zbf"'
            )
        if kind == "dll":
            result.append(f"{prefix}parameters={{0: 1.0}}" if prefix else "beam_parameters={0: 1.0}")
        return result

    for beam, beam_parameters in _BEAM_PARAMETERS.items():
        for fiber, fiber_parameters in _FIBER_PARAMETERS.items():
            helper_args = ", ".join(arguments(beam, beam_parameters) + arguments(fiber, fiber_parameters, "fiber_"))
            args = helper_args + ", compute_fiber_coupling=True"
            lines.extend(
                (
                    f"    assert_type(an.run({args}), PhysicalOpticsPropagationOutput)",
                    f"    assert_type(an.settings({args}), ConfigSettingsView)",
                    f"    with an.temp_settings({args}) as settings:",
                    "        assert_type(settings, ConfigSettingsView)",
                    f"    assert_type(SeqAnalyses.run_physical_optics_propagation(opsys, {helper_args}), "
                    "PhysicalOpticsPropagationOutput)",
                    f"    assert_type(SeqSystemAnalyses(opsys).run_physical_optics_propagation({helper_args}), "
                    "PhysicalOpticsPropagationOutput)",
                )
            )
        args = ", ".join(arguments(beam, beam_parameters))
        for compute in ("False", "flag"):
            lines.extend(
                (
                    f"    an.run({args}, compute_fiber_coupling={compute})",
                    f"    an.settings({args}, compute_fiber_coupling={compute})",
                    f"    with an.temp_settings({args}, compute_fiber_coupling={compute}):",
                    "        pass",
                )
            )
        for fiber in ("", ", fiber_type=None", ", fiber_type=fiber_kind", ", fiber_type=optional_fiber"):
            lines.extend(
                (
                    f"    SeqAnalyses.run_physical_optics_propagation(opsys, {args}{fiber})",
                    f"    SeqSystemAnalyses(opsys).run_physical_optics_propagation({args}{fiber})",
                )
            )
    lines.extend(
        (
            '    an.settings(fiber_type="gaussian_waist", fiber_waist_x="25 um")',
            '    an.run(compute_fiber_coupling=True, fiber_parameters={"waist_x": 0.003})',
            '    SeqAnalyses.run_physical_optics_propagation(opsys, fiber_type="gaussian_waist", '
            'fiber_waist_x="25 um")',
            "    SeqAnalyses.run_physical_optics_propagation(opsys, fiber_type=fiber_kind, "
            'fiber_parameters={"waist_x": 0.003})',
            '    SeqSystemAnalyses(opsys).run_physical_optics_propagation(fiber_type="gaussian_waist", '
            'fiber_parameters={"waist_x": 0.003})',
        )
    )
    invalid = (
        'compute_fiber_coupling=False, fiber_type="gaussian_waist"',
        'compute_fiber_coupling=False, fiber_waist_x="25 um"',
        "compute_fiber_coupling=False, ignore_fiber_pol=True",
        "compute_fiber_coupling=False, fiber_parameters={0: 1.0}",
        'compute_fiber_coupling=False, fiber_file="example.zbf"',
        'compute_fiber_coupling=False, fiber_position="chief_ray"',
        'compute_fiber_coupling=False, fiber_tilt_about_x="1 mrad"',
        'compute_fiber_coupling=True, fiber_type="gaussian_angle", fiber_waist_x="25 um"',
        'compute_fiber_coupling=True, fiber_type="gaussian_waist", fiber_order_x="wrong"',
        'compute_fiber_coupling=True, fiber_type="multimode"',
        'beam_type="gaussian_angle", waist_x="25 um"',
    )
    expected_error_lines = set()
    for args in invalid:
        for call in (
            f"an.run({args})",
            f"an.settings({args})",
            f"an.temp_settings({args})",
        ):
            expected_error_lines.add(len(lines))
            lines.append(f"    {call}")
    helper_invalid = (
        "compute_fiber_coupling=True",
        'compute_fiber_coupling=False, fiber_type="gaussian_waist"',
        'fiber_type=None, fiber_waist_x="25 um"',
        "fiber_type=None, ignore_fiber_pol=True",
        "fiber_type=None, fiber_parameters={0: 1.0}",
        'fiber_type=None, fiber_file="example.zbf"',
        'fiber_type=None, fiber_position="chief_ray"',
        'fiber_type=None, fiber_tilt_about_x="1 mrad"',
        'fiber_type="gaussian_angle", fiber_waist_x="25 um"',
        'fiber_type="gaussian_waist", fiber_order_x="wrong"',
        'fiber_type="multimode"',
        'beam_type="gaussian_angle", waist_x="25 um"',
        'fiber_waist_x="25 um"',
        "fiber_parameters={0: 1.0}",
        "fiber_type=optional_fiber, fiber_parameters={0: 1.0}",
    )
    for args in helper_invalid:
        for call in (
            f"SeqAnalyses.run_physical_optics_propagation(opsys, {args})",
            f"SeqSystemAnalyses(opsys).run_physical_optics_propagation({args})",
        ):
            expected_error_lines.add(len(lines))
            lines.append(f"    {call}")
    fixture = tmp_path / "pop_calls.py"
    fixture.write_text("\n".join(lines) + "\n", encoding="utf-8")
    config = tmp_path / "pyrightconfig.json"
    config.write_text(
        json.dumps(
            {
                "include": [str(fixture)],
                "extraPaths": [str(ROOT / "src")],
                "pythonVersion": "3.12",
                "typeCheckingMode": "standard",
            }
        ),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "pyright", "--pythonpath", sys.executable, "--project", str(config), "--outputjson"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
        timeout=180,
    )
    assert result.returncode in (0, 1), result.stderr
    report = json.loads(result.stdout)
    errors = [item for item in report["generalDiagnostics"] if item["severity"] == "error"]
    assert all(Path(item["file"]) == fixture for item in errors), errors
    assert {item["range"]["start"]["line"] for item in errors} == expected_error_lines, errors
    assert report["summary"]["warningCount"] == 0
