# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Physical optics propagation, including the file-backed high-sampling path."""

import ast
import inspect
from pathlib import Path
import re
import shutil
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, create_autospec
from uuid import uuid4

import numpy as np
from numpy.testing import assert_allclose
from pint.errors import DimensionalityError
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.analyses.analysis import Analysis
from ansys.zemax.opticstudio.analyses.ops.seq import SeqAnalyses, SeqSystemAnalyses
from ansys.zemax.opticstudio.analyses.pop import (
    _BEAM_PARAMETERS,
    _FIBER_PARAMETERS,
    PhysicalOpticsPropagationAnalysis,
    _read_pop_text,
    _validate_beam_file,
    _validate_fiber_file,
    _validate_sampling,
)
from ansys.zemax.opticstudio.results.outputs.analyses.pop import PhysicalOpticsPropagationOutput, _parse_grid
from ansys.zemax.opticstudio.task import Task

from ...utils import (
    assert_entries_in_data_str,
    assert_export_import_task_settings_json,
    assert_no_nan_or_inf,
    assert_task_output_serialization_correct,
)

_LAUNCHER_COMMON_DEFAULTS = {
    "start_surf": 1,
    "end_surf": "image",
    "field": 1,
    "wave": "primary",
    "surface_to_beam": 0,
    "use_pol": False,
    "separate_xy": False,
    "use_disk_storage": False,
    "x_sampling": 256,
    "y_sampling": 256,
    "x_width": "auto",
    "y_width": "auto",
    "total_power": 1.0,
    "peak_irradiance": None,
    "data_type": "irradiance",
    "projection": "along_beam",
    "zoom": 1,
    "zero_phase_level": 0.001,
    "output_beam_file": None,
    "save_beam_at_all_surfaces": False,
    "ignore_fiber_pol": True,
    "fiber_type": None,
    "fiber_position": "chief_ray",
    "fiber_tilt_about_x": 0,
    "fiber_tilt_about_y": 0,
}
_LAUNCHER_BEAM_DEFAULTS = {
    "waist_x": "5 um",
    "waist_y": "5 um",
    "decenter_x": 0,
    "decenter_y": 0,
    "aperture_x": 0,
    "aperture_y": 0,
    "order_x": 0,
    "order_y": 0,
    "angle_x": "1 deg",
    "angle_y": "1 deg",
    "size_x": "10 um",
    "size_y": "10 um",
    "seed": 1,
    "scale": 1.0,
    "waist_position_x": 0,
    "waist_position_y": 0,
}


@pytest.fixture(scope="module")
def pop_sys(zos_conn):
    zos_conn.close_all_analyses()
    return zos_conn.load_seq_sample(r"Physical Optics\Basic Propagation.zmx")


@pytest.fixture(scope="module")
def pop_beam_file(pop_sys):
    filename = f"pyzemax_pop_test_{uuid4().hex}.zbf"
    path = zmx.launcher.get_zos().data_dir / "POP" / "BEAMFILES" / filename
    try:
        out = pop_sys.analyses.run_physical_optics_propagation(
            total_power="2 mW",
            x_sampling=32,
            y_sampling=32,
            end_surf=1,
            output_beam_file=filename,
        )
        assert path.is_file()
        assert out.total_power is not None
        yield filename, out.total_power
    finally:
        path.unlink(missing_ok=True)


@pytest.fixture
def pop_beam_file_pair(pop_beam_file):
    filename, _ = pop_beam_file
    file = zmx.launcher.get_zos().data_dir / "POP" / "BEAMFILES" / filename
    other = file.with_name(f"pyzemax_pop_roundtrip_{uuid4().hex}.zbf")
    try:
        shutil.copyfile(file, other)
        yield file, other
    finally:
        other.unlink(missing_ok=True)


@pytest.fixture
def pop_file_environment(tmp_path, monkeypatch):
    from ansys.zemax.opticstudio import launcher

    data = tmp_path / "data"
    project = tmp_path / "project"
    for root in (data, project):
        for folder in (root / "POP" / "BEAMFILES", root / "DLL" / "PhysicalOptics"):
            folder.mkdir(parents=True)
    monkeypatch.setattr(launcher, "get_zos", lambda: SimpleNamespace(data_dir=data))
    return SimpleNamespace(project_directory=project), data


@pytest.mark.parametrize(
    "validator,file_type,folder,filename",
    (
        (_validate_beam_file, "file", r"POP\BEAMFILES", "beam.ZBF"),
        (_validate_beam_file, "dll", r"DLL\PhysicalOptics", "beam.DLL"),
        (_validate_beam_file, "multimode", r"POP\BEAMFILES", "beam.ZMM"),
        (_validate_fiber_file, "file", r"POP\BEAMFILES", "fiber.ZBF"),
        (_validate_fiber_file, "dll", r"DLL\PhysicalOptics", "fiber.DLL"),
    ),
)
@pytest.mark.parametrize("in_project", (False, True))
@pytest.mark.parametrize("input_form", ("name", "path", "string_path", "relative_path", "upper_name", "home_path"))
def test_input_file_validation(
    pop_file_environment, tmp_path, monkeypatch, validator, file_type, folder, filename, in_project, input_form
):
    system, data = pop_file_environment
    root = system.project_directory if in_project else data
    file = root / folder / filename
    file.touch()
    settings = SimpleNamespace(beam_type=file_type, fiber_type=file_type)
    if input_form == "name":
        value = filename
    elif input_form == "upper_name":
        value = filename.upper()
    elif input_form == "string_path":
        value = str(file)
    elif input_form == "relative_path":
        monkeypatch.chdir(tmp_path)
        value = file.relative_to(tmp_path)
    elif input_form == "home_path":
        monkeypatch.setenv("USERPROFILE", str(tmp_path))
        value = Path("~") / file.relative_to(tmp_path)
    else:
        value = file
    assert validator(value, system, settings) == filename


@pytest.mark.parametrize("validator", (_validate_beam_file, _validate_fiber_file))
@pytest.mark.parametrize("invalid", ("typo", "missing", "wrong_type", "outside", "directory", "nested"))
def test_invalid_input_files(pop_file_environment, tmp_path, validator, invalid):
    system, data = pop_file_environment
    folder = data / "POP" / "BEAMFILES"
    valid = folder / "test_beam.zbf"
    valid.touch()
    settings = SimpleNamespace(beam_type="file", fiber_type="file")
    if invalid == "typo":
        value = "test_beem.zbf"
    elif invalid == "missing":
        value = "missing.zbf"
    elif invalid == "wrong_type":
        value = data / "DLL" / "PhysicalOptics" / "test_beam.dll"
        value.touch()
    elif invalid == "outside":
        value = tmp_path / valid.name
        value.touch()
    elif invalid == "directory":
        value = folder / "directory.zbf"
        value.mkdir()
    else:
        nested = folder / "nested"
        nested.mkdir()
        value = nested / valid.name
        value.touch()
    with pytest.raises(ValueError, match="is invalid") as error:
        validator(value, system, settings)
    assert "Available" in str(error.value)
    assert valid.name in str(error.value)
    if invalid == "typo":
        assert "Did you mean" in str(error.value)


@pytest.mark.parametrize("validator", (_validate_beam_file, _validate_fiber_file))
def test_input_file_project_precedence(pop_file_environment, validator):
    system, data = pop_file_environment
    filename = "test_beam.zbf"
    project_file = system.project_directory / "POP" / "BEAMFILES" / filename
    data_file = data / "POP" / "BEAMFILES" / filename
    project_file.touch()
    data_file.touch()
    settings = SimpleNamespace(beam_type="file", fiber_type="file")
    assert validator(filename, system, settings) == filename
    assert validator(project_file, system, settings) == filename
    assert validator(data_file, system, settings) == filename
    system.project_directory = None
    assert validator(filename, system, settings) == filename
    system.project_directory = project_file.parent.parent.parent
    project_file.unlink()
    assert validator(filename, system, settings) == filename


@pytest.mark.parametrize("validator", (_validate_beam_file, _validate_fiber_file))
@pytest.mark.parametrize("file_type", ("file", "dll", "gaussian_waist"))
def test_input_file_empty_selection(pop_file_environment, validator, file_type):
    system, _ = pop_file_environment
    settings = SimpleNamespace(beam_type=file_type, fiber_type=file_type)
    assert validator("", system, settings) == ""
    with pytest.raises(ValueError, match="is invalid"):
        validator(Path(""), system, settings)


@pytest.mark.parametrize("file_setting", ("beam_file", "fiber_file"))
def test_file_settings_roundtrip(pop_sys, pop_beam_file_pair, tmp_path, file_setting):
    type_setting = file_setting.replace("_file", "_type")
    file, other = pop_beam_file_pair
    filename, original_file = file.name, other.name
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(**{file_setting: original_file, type_setting: "file"})
        before = an.settings_view.asdict()
        with an.temp_settings(**{file_setting: file, type_setting: "file"}):
            assert getattr(an, file_setting) == filename
        assert an.settings_view.asdict() == before
        an.settings(**{file_setting: file, type_setting: "file"})
        assert getattr(an, file_setting) == filename
        with pytest.raises(ValueError, match="is invalid"):
            setattr(an, file_setting, tmp_path / filename)
        assert getattr(an, file_setting) == filename
        assert_export_import_task_settings_json(an, tmp_path)
        with an.temp_settings(**{file_setting: original_file, type_setting: "file"}):
            assert getattr(an, file_setting) == original_file
        assert getattr(an, file_setting) == filename
        setattr(an, type_setting, "gaussian_waist")
        validator = _validate_beam_file if file_setting == "beam_file" else _validate_fiber_file
        assert validator(file, pop_sys, an.settings_view) == filename


@pytest.mark.parametrize(
    "file_setting,file_type",
    (
        ("beam_file", "file"),
        ("beam_file", "dll"),
        ("beam_file", "multimode"),
        ("fiber_file", "file"),
        ("fiber_file", "dll"),
    ),
)
def test_native_input_file_lists(pop_sys, file_setting, file_type):
    validator = _validate_beam_file if file_setting == "beam_file" else _validate_fiber_file
    type_setting = file_setting.replace("_file", "_type")
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        setattr(an, type_setting, file_type)
        getter = an.get_beam_files if file_setting == "beam_file" else an.get_fiber_files
        files = getter()
        if not files:
            pytest.skip(f"No installed POP {file_type} files are available.")
        folder = Path("DLL") / "PhysicalOptics" if file_type == "dll" else Path("POP") / "BEAMFILES"
        for filename in files:
            assert validator(filename, pop_sys, an.settings_view) == filename
            path = zmx.launcher.get_zos().data_dir / folder / filename
            assert validator(path, pop_sys, an.settings_view) == filename


@pytest.fixture(
    scope="module",
    params=(
        ("native", "irradiance"),
        ("high_sampling", "irradiance"),
        ("native", "phase"),
        ("high_sampling", "phase"),
    ),
)
def pop_output(pop_sys, request):
    backend, data_type = request.param
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(x_sampling=32, y_sampling=64, zoom=1, data_type=data_type)
        out = an.run()
        if backend == "high_sampling":
            text, _ = an._run_high_sampling(False)
            out = PhysicalOpticsPropagationOutput(None, out.metadata, text=text)
    return out


def test_output_coordinates(pop_output):
    out = pop_output
    assert out.shape == (64, 32)
    assert out.grid.m.shape == (2, 64, 32)
    assert out.z.m.shape == out.shape
    assert out.grid.units == out.mesh.units == out.units_x
    assert_allclose(out.grid.m, out.mesh.m)
    assert_allclose(out.grid.m[0], np.broadcast_to(out.x.m, out.shape))
    assert_allclose(out.grid.m[1], np.broadcast_to(out.y.m[:, np.newaxis], out.shape))
    assert out.xmin.units == out.xmax.units == out.units_x
    assert out.ymin.units == out.ymax.units == out.units_y
    assert out.xmin.m == pytest.approx(out.x.m[0])
    assert out.xmax.m == pytest.approx(out.x.m[-1])
    assert out.ymin.m == pytest.approx(out.y.m[0])
    assert out.ymax.m == pytest.approx(out.y.m[-1])
    assert out.xmax.m == pytest.approx(out.xmin.m + (out.nx - 1) * out.dx.m)
    assert out.ymax.m == pytest.approx(out.ymin.m + (out.ny - 1) * out.dy.m)
    assert out.extent.units == out.units_x
    assert_allclose(out.extent.m, [out.xmin.m, out.xmax.m, out.ymin.m, out.ymax.m])


@pytest.mark.parametrize("ext", (".json", ".pkl"))
def test_output_coordinates_after_serialization(pop_output, tmp_path, ext):
    file = tmp_path / f"pop{ext}"
    pop_output.save(file)
    restored = zmx.results.load_output(file)
    assert isinstance(restored, PhysicalOpticsPropagationOutput)
    assert_allclose(restored.grid.m, pop_output.grid.m)
    assert_allclose(restored.z.m, pop_output.z.m)
    assert restored.xmin == pop_output.xmin
    assert restored.xmax == pop_output.xmax
    assert restored.ymin == pop_output.ymin
    assert restored.ymax == pop_output.ymax
    assert_allclose(restored.extent.m, pop_output.extent.m)


@pytest.mark.parametrize("reuse_plotter", (False, True))
def test_output_pvplot(pop_output, reuse_plotter):
    import pyvista as pv

    existing = pv.Plotter(off_screen=True) if reuse_plotter else None
    plotter = existing
    try:
        plotter = pop_output.pvplot(
            plotter=existing,
            title="POP surface" if reuse_plotter else True,
            cmap="viridis",
            show_edges=True,
            show_scalar_bar=False,
            lighting=False,
            off_screen=True,
            show=False,
            opacity=0.4,
        )
        if existing is not None:
            assert plotter is existing
        grid = plotter.mesh
        assert isinstance(grid, pv.StructuredGrid)
        assert grid.dimensions == (pop_output.ny, pop_output.nx, 1)
        x, y = pop_output.mesh.m
        assert_allclose(grid.points[:, 0], x.ravel(order="F"))
        assert_allclose(grid.points[:, 1], y.ravel(order="F"))
        assert_allclose(grid.points[:, 2], pop_output.z.m.ravel(order="F"))
        assert_allclose(grid.point_data[pop_output.zlabel], pop_output.z.m.ravel(order="F"))
        actor = next(actor for actor in plotter.actors.values() if isinstance(actor, pv.Actor))
        prop = actor.prop
        assert isinstance(prop, pv.Property)
        assert prop.show_edges
        assert not prop.lighting
        assert prop.opacity == pytest.approx(0.4)
        assert len(plotter.scalar_bars) == 0
    finally:
        if plotter is not None:
            plotter.close()


def test_output_save_pvplot(pop_output, tmp_path):
    target = tmp_path / "pop.png"
    pop_output.save_pvplot(target, title=False)
    assert target.is_file()
    assert target.stat().st_size > 0


@pytest.mark.parametrize(
    "cls, method_name",
    (
        (PhysicalOpticsPropagationAnalysis, "run"),
        (PhysicalOpticsPropagationAnalysis, "settings"),
        (PhysicalOpticsPropagationAnalysis, "temp_settings"),
        (SeqAnalyses, "run_physical_optics_propagation"),
        (SeqSystemAnalyses, "run_physical_optics_propagation"),
    ),
)
def test_explicit_settings_signatures_and_docstrings(cls, method_name):
    class_definition = ast.parse(inspect.getsource(cls)).body[0]
    assert isinstance(class_definition, ast.ClassDef)
    definition = next(
        node
        for node in class_definition.body
        if isinstance(node, ast.FunctionDef)
        and node.name == method_name
        and not any(isinstance(d, ast.Name) and d.id == "overload" for d in node.decorator_list)
    )
    args = definition.args
    parameters = args.args + args.kwonlyargs
    names = [arg.arg for arg in parameters if arg.arg not in ("self", "cls")]
    if cls is not PhysicalOpticsPropagationAnalysis:
        assert "show_progress" not in names
        assert "use_total_power" not in names
        assert "use_peak_irradiance" not in names
        assert "save_output_beam" not in names
        assert "compute_fiber_coupling" not in names
    setting_names = set(names) - {"lock", "name", "show_progress", "opsys"}
    beam_names = {name for group in _BEAM_PARAMETERS.values() for name in group}
    fiber_names = {f"fiber_{name}" for group in _FIBER_PARAMETERS.values() for name in group}
    launcher_defaults = {**_LAUNCHER_COMMON_DEFAULTS, "beam_type": "gaussian_waist"}
    expected_settings = set(PhysicalOpticsPropagationAnalysis._setting_metadata) | beam_names | fiber_names
    if cls is not PhysicalOpticsPropagationAnalysis:
        expected_settings -= {"use_total_power", "use_peak_irradiance", "save_output_beam", "compute_fiber_coupling"}
    assert setting_names == expected_settings
    run_class = ast.parse(inspect.getsource(PhysicalOpticsPropagationAnalysis)).body[0]
    assert isinstance(run_class, ast.ClassDef)
    run_definition = next(
        node for node in reversed(run_class.body) if isinstance(node, ast.FunctionDef) and node.name == "run"
    )
    run_settings = [arg.arg for arg in run_definition.args.kwonlyargs if arg.arg in setting_names]
    assert [name for name in names if name in setting_names] == run_settings
    assert all(arg.arg not in setting_names for arg in args.args)
    assert all(arg.annotation is not None for arg in parameters if arg.arg in setting_names)
    for arg in parameters:
        if cls is not PhysicalOpticsPropagationAnalysis and arg.arg == "output_beam_file":
            assert arg.annotation is not None
            assert ast.unparse(arg.annotation) == "str | Path | Literal[True] | None"
        if arg.arg in ("total_power", "peak_irradiance", "fiber_tilt_about_x", "fiber_tilt_about_y"):
            assert arg.annotation is not None
            suffix = (
                " | None"
                if cls is PhysicalOpticsPropagationAnalysis or arg.arg in ("total_power", "peak_irradiance")
                else ""
            )
            if cls is not PhysicalOpticsPropagationAnalysis and arg.arg == "total_power":
                suffix += " | EllipsisType"
            assert ast.unparse(arg.annotation) == f"ConvertableToRealScalarQuantityTy{suffix}"
    defaults: dict[str, ast.expr | None] = dict(
        zip([arg.arg for arg in args.args[-len(args.defaults) :]], args.defaults)
    )
    defaults.update(zip([arg.arg for arg in args.kwonlyargs], args.kw_defaults))
    for name in setting_names:
        default = defaults[name]
        assert isinstance(default, ast.Constant)
        if cls is PhysicalOpticsPropagationAnalysis or name not in launcher_defaults:
            assert default.value is None
        else:
            expected = Ellipsis if name == "total_power" else launcher_defaults[name]
            assert default.value == expected
    assert args.kwarg is None or args.kwarg.arg == "_"

    docstring = ast.get_docstring(definition)
    assert docstring is not None
    parameter_docs = docstring.split("\nParameters\n----------\n", 1)[1]
    parameter_docs = parameter_docs.split("\nReturns\n", 1)[0].split("\nYields\n", 1)[0]
    assert re.findall(r"^(\w+) : .+$", parameter_docs, re.MULTILINE) == names
    for name in setting_names:
        entry = re.search(rf"(?ms)^{name} : .*?(?=^\w+ : |\Z)", parameter_docs)
        assert entry is not None
        if cls is not PhysicalOpticsPropagationAnalysis and name in _LAUNCHER_BEAM_DEFAULTS:
            value = _LAUNCHER_BEAM_DEFAULTS[name]
        else:
            default = defaults[name]
            assert isinstance(default, ast.Constant)
            value = ast.literal_eval(default)
        formatted = f'"{value}"' if isinstance(value, str) else str(value)
        assert f"Default: {formatted}" in entry[0]
    section = "\nYields\n------\n" if method_name == "temp_settings" else "\nReturns\n-------\n"
    assert section in docstring


@pytest.mark.parametrize(
    "cls, method_name",
    (
        (PhysicalOpticsPropagationAnalysis, "run"),
        (PhysicalOpticsPropagationAnalysis, "settings"),
        (PhysicalOpticsPropagationAnalysis, "temp_settings"),
        (SeqAnalyses, "run_physical_optics_propagation"),
        (SeqSystemAnalyses, "run_physical_optics_propagation"),
    ),
)
def test_beam_overload_signatures(cls, method_name):
    runtime = ast.parse(Path(inspect.getfile(cls)).read_text())
    stub = ast.parse(Path(inspect.getfile(cls)).with_suffix(".pyi").read_text())
    definition = next(node for node in stub.body if isinstance(node, ast.ClassDef) and node.name == cls.__name__)
    overloads = [
        node
        for node in definition.body
        if isinstance(node, ast.FunctionDef)
        and node.name == method_name
        and any(isinstance(d, ast.Name) and d.id == "overload" for d in node.decorator_list)
    ]
    expected_count = (len(_BEAM_PARAMETERS) + 1) * (len(_FIBER_PARAMETERS) + 3)
    assert len(overloads) == expected_count
    runtime_class = next(node for node in runtime.body if isinstance(node, ast.ClassDef) and node.name == cls.__name__)
    runtime_methods = [
        node for node in runtime_class.body if isinstance(node, ast.FunctionDef) and node.name == method_name
    ]
    assert len(runtime_methods) == 1
    runtime_args = {arg.arg for arg in runtime_methods[0].args.args + runtime_methods[0].args.kwonlyargs}
    beam_names = {name for parameters in _BEAM_PARAMETERS.values() for name in parameters}
    fiber_names = {f"fiber_{name}" for parameters in _FIBER_PARAMETERS.values() for name in parameters}
    combinations = set()
    for overload in overloads:
        args = {arg.arg: arg for arg in overload.args.args + overload.args.kwonlyargs}
        assert set(args) <= runtime_args
        if cls is not PhysicalOpticsPropagationAnalysis:
            assert "show_progress" not in args
            assert "use_total_power" not in args
            assert "use_peak_irradiance" not in args
            assert "save_output_beam" not in args
            assert "compute_fiber_coupling" not in args
            annotation = args["output_beam_file"].annotation
            assert annotation is not None
            assert ast.unparse(annotation) == "str | Path | Literal[True] | None"
        beam = args["beam_type"].annotation
        beam_type = ast.literal_eval(beam.slice) if isinstance(beam, ast.Subscript) else None
        expected_beam = set(_BEAM_PARAMETERS[beam_type]) if beam_type is not None else set()
        assert set(args) & beam_names == expected_beam
        if cls is not PhysicalOpticsPropagationAnalysis:
            fiber = args["fiber_type"].annotation
            if isinstance(fiber, ast.Subscript):
                fiber_type = ast.literal_eval(fiber.slice)
            else:
                fiber_annotation = ast.unparse(fiber)
                fiber_type = (
                    "disabled"
                    if fiber_annotation == "None"
                    else "dynamic" if fiber_annotation == "_TY_POP_FIBER | None" else "current"
                )
                if fiber_type in ("disabled", "dynamic"):
                    assert not any(
                        name != "fiber_type" and (name.startswith("fiber_") or name == "ignore_fiber_pol")
                        for name in args
                    )
        else:
            coupling = ast.unparse(args["compute_fiber_coupling"].annotation)
            if coupling in ("Literal[False]", "bool", "bool | None"):
                assert not any(name.startswith("fiber_") or name == "ignore_fiber_pol" for name in args)
                fiber_type = "disabled" if coupling == "Literal[False]" else "dynamic"
            else:
                fiber = args["fiber_type"].annotation
                fiber_type = ast.literal_eval(fiber.slice) if isinstance(fiber, ast.Subscript) else "current"
        if fiber_type not in ("disabled", "dynamic"):
            expected = {f"fiber_{name}" for name in _FIBER_PARAMETERS[fiber_type]} if fiber_type != "current" else set()
            assert set(args) & fiber_names == expected
            for name in expected:
                annotation = ast.unparse(args[name].annotation)
                expected_type = "int" if name.startswith("fiber_order_") else "ConvertableToRealScalarQuantityTy"
                assert annotation == f"{expected_type} | None"
        if fiber_type == "dynamic" and cls is PhysicalOpticsPropagationAnalysis:
            assert overload.args.kwarg is not None
            assert ast.unparse(overload.args.kwarg.annotation) == "Never"
        else:
            assert overload.args.kwarg is None
        combinations.add((beam_type, fiber_type))
        assert ast.unparse(overload.returns) == (
            "Generator[ConfigSettingsView, None, None]"
            if method_name == "temp_settings"
            else "ConfigSettingsView" if method_name == "settings" else "PhysicalOpticsPropagationOutput"
        )
    assert combinations == {
        (beam, fiber)
        for beam in (*_BEAM_PARAMETERS, None)
        for fiber in (*_FIBER_PARAMETERS, "current", "disabled", "dynamic")
    }


@pytest.mark.parametrize("name", ("total_power", "peak_irradiance", "fiber_tilt_about_x", "fiber_tilt_about_y"))
def test_physical_property_signatures(name):
    definition = ast.parse(inspect.getsource(PhysicalOpticsPropagationAnalysis)).body[0]
    assert isinstance(definition, ast.ClassDef)
    getter, setter = [node for node in definition.body if isinstance(node, ast.FunctionDef) and node.name == name]
    assert getter.returns is not None and ast.unparse(getter.returns) == "RealQuantityTy"
    annotation = setter.args.args[1].annotation
    assert annotation is not None and ast.unparse(annotation) == "ConvertableToRealScalarQuantityTy"


@pytest.mark.parametrize("source_unit,lens_unit", (("W", "mm"), ("mW", "cm")))
@pytest.mark.parametrize("input_kind", ("scalar", "string", "quantity"))
@pytest.mark.parametrize(
    "name,native_name,physical_value",
    (
        ("total_power", "TotalPower", "2 W"),
        ("peak_irradiance", "PeakIrradiance", "200 W/m^2"),
        ("fiber_tilt_about_x", "TiltAboutX", "2 mrad"),
        ("fiber_tilt_about_y", "TiltAboutY", "-2 mrad"),
    ),
)
def test_physical_setting_quantities(pop_sys, name, native_name, physical_value, source_unit, lens_unit, input_kind):
    units = pop_sys.system_data.units
    original_source, original_lens, original_analysis = units.source_units, units.lens_units, units.analysis_units
    try:
        units.source_units = source_unit
        units.lens_units = lens_unit
        units.analysis_units = "W/ft^2"
        if name == "total_power":
            expected_unit = zmx.Unit(source_unit)
        elif name == "peak_irradiance":
            expected_unit = zmx.Unit(source_unit) / zmx.Unit(lens_unit) ** 2
        else:
            expected_unit = zmx.Unit("deg")
        value = 2 if input_kind == "scalar" else physical_value
        expected = 2 if input_kind == "scalar" else zmx.Quantity(physical_value).to(expected_unit).m
        if input_kind == "quantity":
            value = zmx.Quantity(physical_value)
        with pop_sys.analyses.open_physical_optics_propagation() as an:
            setattr(an, name, value)
            quantity = getattr(an, name)
            assert isinstance(quantity, zmx.Quantity)
            assert quantity.units == expected_unit
            assert quantity.m == pytest.approx(expected)
            assert getattr(an.TheSettings, native_name) == pytest.approx(expected)
            setattr(an.TheSettings, native_name, 0)
            an.settings(**{name: value})
            assert getattr(an.TheSettings, native_name) == pytest.approx(expected)
            assert getattr(an.settings_view, name) == quantity
            with an.temp_settings(**{name: 0}):
                temporary = getattr(an, name)
                assert isinstance(temporary, zmx.Quantity)
                assert temporary.units == expected_unit
                assert temporary.m == 0
            assert getattr(an, name) == quantity
    finally:
        units.source_units = original_source
        units.lens_units = original_lens
        units.analysis_units = original_analysis


@pytest.mark.parametrize("name", ("total_power", "peak_irradiance", "fiber_tilt_about_x", "fiber_tilt_about_y"))
def test_invalid_physical_setting_units_preserve_settings(pop_sys, name):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        with pytest.raises(DimensionalityError):
            setattr(an, name, "1 mm")
        with pytest.raises(DimensionalityError):
            an.settings(**{name: "1 mm"})
        with pytest.raises(DimensionalityError):
            with an.temp_settings(**{name: "1 mm"}):
                pytest.fail("Invalid units must not enter the temporary settings scope.")
        assert an.settings_view.asdict() == before


@pytest.mark.parametrize("on_system", (False, True))
def test_launcher_physical_quantities(pop_sys, on_system):
    kwargs = {
        "total_power": "2 mW",
        "peak_irradiance": None,
        "fiber_type": "gaussian_waist",
        "fiber_tilt_about_x": "1 mrad",
        "fiber_tilt_about_y": zmx.Quantity("-1 mrad"),
        "x_sampling": 32,
        "y_sampling": 32,
        "end_surf": 1,
    }
    if on_system:
        out = pop_sys.analyses.run_physical_optics_propagation(**kwargs)
    else:
        out = SeqAnalyses.run_physical_optics_propagation(pop_sys, **kwargs)
    assert out.total_power is not None
    assert out.total_power.to("mW").m == pytest.approx(2)


def test_physical_settings_serialization(pop_sys, tmp_path):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        assert_export_import_task_settings_json(
            an,
            tmp_path,
            total_power="2 mW",
            peak_irradiance="3 mW/mm^2",
            fiber_tilt_about_x="1 mrad",
            fiber_tilt_about_y="-1 mrad",
        )
        assert an.total_power.to("mW").m == pytest.approx(2)
        assert an.peak_irradiance.to("mW/mm^2").m == pytest.approx(3)
        assert an.fiber_tilt_about_x.to("mrad").m == pytest.approx(1)
        assert an.fiber_tilt_about_y.to("mrad").m == pytest.approx(-1)


@pytest.mark.parametrize("beam_type", [name for name in _BEAM_PARAMETERS if name != "dll"])
def test_named_beam_parameters_and_units(pop_sys, beam_type):
    values = {}
    expected = {}
    for name in _BEAM_PARAMETERS[beam_type]:
        if name in ("angle_x", "angle_y"):
            values[name] = "1 mrad"
            expected[f"{name}_deg"] = np.degrees(0.001)
        elif name in ("order_x", "order_y", "seed"):
            values[name] = 2
            expected[name] = 2
        elif name == "scale":
            values[name] = 0.5
            expected[name] = 0.5
        else:
            values[name] = zmx.Quantity(25, "um") if name.endswith("_x") else "25 um"
            expected[name] = 0.025
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        with getattr(an, "temp_settings")(beam_type=beam_type, **values):
            assert an.beam_type == beam_type
            assert set(an.beam_parameters) == set(expected)
            assert an.beam_parameters == pytest.approx(expected)
        assert an.settings_view.asdict() == before
        getattr(an, "settings")(beam_type=beam_type, **values)
        assert an.beam_parameters == pytest.approx(expected)


@pytest.mark.parametrize("fiber_type", [name for name in _FIBER_PARAMETERS if name != "dll"])
def test_named_fiber_parameters_and_units(pop_sys, fiber_type):
    values = {}
    expected = {}
    for name in _FIBER_PARAMETERS[fiber_type]:
        if name in ("angle_x", "angle_y"):
            values[f"fiber_{name}"] = "1 mrad"
            expected[f"{name}_deg"] = np.degrees(0.001)
        elif name in ("order_x", "order_y"):
            values[f"fiber_{name}"] = 2
            expected[name] = 2
        else:
            values[f"fiber_{name}"] = zmx.Quantity(25, "um") if name.endswith("_x") else "25 um"
            expected[name] = 0.025
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        with getattr(an, "temp_settings")(fiber_type=fiber_type, **values):
            assert an.fiber_type == fiber_type
            assert an.fiber_parameters == pytest.approx(expected)
        assert an.settings_view.asdict() == before
        getattr(an, "settings")(fiber_type=fiber_type, **values)
        assert an.fiber_parameters == pytest.approx(expected)


@pytest.mark.parametrize(
    "fiber_type,values,error",
    (
        ("top_hat", {"fiber_angle_x": 1}, ValueError),
        ("gaussian_angle", {"fiber_waist_x": 0.01}, ValueError),
        ("file", {"fiber_waist_x": 0.01}, ValueError),
        ("dll", {"fiber_waist_x": 0.01}, ValueError),
        ("gaussian_waist", {"fiber_waist_x": "1 degree"}, DimensionalityError),
        ("gaussian_angle", {"fiber_angle_x": "1 mm"}, DimensionalityError),
        ("gaussian_waist", {"fiber_order_x": 1.5}, TypeError),
        ("gaussian_waist", {"fiber_order_x": True}, TypeError),
        ("gaussian_waist", {"fiber_waist_x": float("nan")}, ValueError),
        ("gaussian_waist", {"fiber_waist_x": 0.01, "fiber_parameters": {"waist_x": 0.02}}, ValueError),
    ),
)
def test_invalid_named_fiber_parameters_preserve_settings(pop_sys, fiber_type, values, error):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        with pytest.raises(error):
            getattr(an, "settings")(fiber_type=fiber_type, **values)
        assert an.settings_view.asdict() == before


def test_named_fiber_parameters_respect_locks(pop_sys):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(lock="fiber_type", fiber_type="gaussian_angle")
        with pytest.raises(ValueError, match="does not support"):
            an.settings(fiber_type="gaussian_waist", fiber_waist_x="10 um")
        an.settings_view.unlock()
        an.settings(lock="fiber_parameters", fiber_type="gaussian_waist", fiber_waist_x="10 um")
        an.settings(fiber_waist_x="20 um")
        assert an.fiber_parameters["waist_x"] == pytest.approx(0.01)
        an.settings_view.unlock()


@pytest.mark.parametrize("high_sampling", (False, True))
def test_run_named_fiber_parameters(pop_sys, high_sampling):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        out = an.run(
            beam_type="gaussian_waist",
            waist_x="10 um",
            waist_y="20 um",
            compute_fiber_coupling=True,
            fiber_type="gaussian_angle",
            fiber_angle_x="2 mrad",
            fiber_angle_y="3 mrad",
            x_sampling=32768 if high_sampling else 32,
            y_sampling=32,
            end_surf=1,
        )
        assert out.metadata.fiber_type == "gaussian_angle"
        assert out.metadata.fiber_parameters["angle_x_deg"] == pytest.approx(np.degrees(0.002))
        assert out.metadata.fiber_parameters["angle_y_deg"] == pytest.approx(np.degrees(0.003))
        assert out.metadata.beam_parameters["waist_x"] == pytest.approx(0.01)
        assert an.settings_view.asdict() == before


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize("fiber_type", (None, *_FIBER_PARAMETERS))
def test_launcher_infers_fiber_coupling(monkeypatch, on_system, fiber_type):
    an = MagicMock()
    an.__enter__.return_value = an
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", Mock(return_value=an))
    system = Mock()
    if on_system:
        launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
        launch(fiber_type=fiber_type)
    else:
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        launch(system, fiber_type=fiber_type)
    kwargs = an.run.call_args.kwargs
    assert kwargs["compute_fiber_coupling"] is (fiber_type is not None)
    if fiber_type is None:
        assert "fiber_type" not in kwargs
    else:
        assert kwargs["fiber_type"] == fiber_type


@pytest.mark.parametrize("on_system", (False, True))
def test_launcher_named_fiber_parameters(pop_sys, on_system):
    kwargs = {
        "fiber_type": "gaussian_waist",
        "fiber_waist_x": "10 um",
        "fiber_waist_y": "20 um",
        "x_sampling": 32,
        "y_sampling": 32,
        "end_surf": 1,
    }
    if on_system:
        out = getattr(pop_sys.analyses, "run_physical_optics_propagation")(**kwargs)
    else:
        out = getattr(SeqAnalyses, "run_physical_optics_propagation")(pop_sys, **kwargs)
    assert out.metadata.fiber_parameters["waist_x"] == pytest.approx(0.01)
    assert out.metadata.fiber_parameters["waist_y"] == pytest.approx(0.02)


def test_named_fiber_lens_units_and_serialization(pop_sys, tmp_path):
    units = pop_sys.system_data.units
    original = units.lens_units
    try:
        units.lens_units = "cm"
        with pop_sys.analyses.open_physical_optics_propagation() as an:
            an.settings(fiber_type="gaussian_waist", fiber_waist_x="25 um")
            assert an.fiber_parameters["waist_x"] == pytest.approx(0.0025)
            assert_export_import_task_settings_json(
                an,
                tmp_path,
                fiber_type="gaussian_waist",
                fiber_waist_x="50 um",
                fiber_order_y=2,
            )
            assert an.fiber_parameters["waist_x"] == pytest.approx(0.005)
            assert an.fiber_parameters["order_y"] == 2
    finally:
        units.lens_units = original


@pytest.mark.parametrize(
    "beam_type, values, error",
    (
        ("top_hat", {"angle_x": 1}, ValueError),
        ("gaussian_angle", {"waist_x": 0.01}, ValueError),
        ("file", {"waist_x": 0.01}, ValueError),
        ("dll", {"waist_x": 0.01}, ValueError),
        ("gaussian_waist", {"beam_parameters": {"waist_x": 0.01}}, ValueError),
        ("gaussian_waist", {"waist_x": "1 degree"}, DimensionalityError),
        ("gaussian_angle", {"angle_x": "1 mm"}, DimensionalityError),
        ("gaussian_waist", {"order_x": 1.5}, TypeError),
        ("multimode", {"seed": True}, TypeError),
        ("gaussian_waist", {"waist_x": float("nan")}, ValueError),
    ),
)
def test_invalid_named_beam_parameters_preserve_settings(pop_sys, beam_type, values, error):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        with pytest.raises(error):
            getattr(an, "settings")(beam_type=beam_type, **values)
        assert an.settings_view.asdict() == before


def test_dll_parameter_mapping_forwarding(pop_sys, monkeypatch):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        forward = Mock()
        monkeypatch.setattr(Task, "settings", forward)
        an.settings(beam_type="dll", beam_parameters={"Custom DLL parameter": 1.25, 2: 4.5})
        forward.assert_called_once_with(
            lock=False,
            beam_type="dll",
            beam_parameters={"Custom DLL parameter": 1.25, 2: 4.5},
        )


def test_named_beam_lengths_follow_lens_units(pop_sys):
    units = pop_sys.system_data.units
    original_units = units.lens_units
    try:
        units.lens_units = "cm"
        with pop_sys.analyses.open_physical_optics_propagation() as an:
            an.settings(beam_type="astigmatic_gaussian", waist_x="1 mm", waist_position_y="-2 mm")
            assert an.beam_parameters["waist_x"] == pytest.approx(0.1)
            assert an.beam_parameters["waist_position_y"] == pytest.approx(-0.2)
    finally:
        units.lens_units = original_units


def test_named_beam_arguments_respect_locked_type(pop_sys):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(beam_type="gaussian_angle")
        an.settings_view.lock("beam_type")
        before = an.settings_view.asdict()
        with pytest.raises(ValueError, match="does not support"):
            an.settings(beam_type="gaussian_waist", waist_x="10 um")
        assert an.settings_view.asdict() == before


@pytest.mark.parametrize("high_sampling", (False, True))
def test_run_named_beam_parameters(pop_sys, high_sampling):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        out = an.run(
            beam_type="astigmatic_gaussian",
            waist_x="10 um",
            waist_y="20 um",
            waist_position_x="-1 mm",
            x_sampling=32768 if high_sampling else 32,
            y_sampling=32,
            end_surf=1,
            zoom=1,
        )
        assert out.metadata.beam_parameters["waist_x"] == pytest.approx(0.01)
        assert out.metadata.beam_parameters["waist_y"] == pytest.approx(0.02)
        assert out.metadata.beam_parameters["waist_position_x"] == pytest.approx(-1)
        assert out.shape == (32, 32768 if high_sampling else 32)
        assert_no_nan_or_inf(out.z.m)
        assert an.settings_view.asdict() == before


@pytest.mark.parametrize("on_system", (False, True))
def test_launcher_named_beam_parameters(pop_sys, on_system):
    if on_system:
        out = pop_sys.analyses.run_physical_optics_propagation(
            beam_type="gaussian_waist",
            waist_x="10 um",
            waist_y="20 um",
            x_sampling=32,
            y_sampling=32,
            end_surf=1,
            zoom=1,
        )
    else:
        out = SeqAnalyses.run_physical_optics_propagation(
            pop_sys,
            beam_type="gaussian_angle",
            angle_x="2 mrad",
            angle_y="3 mrad",
            x_sampling=32,
            y_sampling=32,
            end_surf=1,
            zoom=1,
        )
    assert out.shape == (32, 32)
    if on_system:
        assert out.metadata.beam_parameters["waist_x"] == pytest.approx(0.01)
    else:
        assert out.metadata.beam_parameters["angle_x_deg"] == pytest.approx(np.degrees(0.002))


@pytest.mark.parametrize("method_name", ("settings", "temp_settings", "run"))
@pytest.mark.parametrize("values", ("omitted", "false_and_zero", "all"))
def test_explicit_settings_forwarding(pop_sys, monkeypatch, method_name, values):
    if values == "all":
        provided = {
            name: object() for name in PhysicalOpticsPropagationAnalysis._setting_metadata if name != "beam_parameters"
        }
        provided["fiber_type"] = "dll"
    elif values == "false_and_zero":
        provided = {
            "use_pol": False,
            "surface_to_beam": 0,
            "output_beam_file": "",
            "fiber_parameters": {},
        }
    else:
        provided = {}
    kwargs: dict[str, object] = {name: None for name in PhysicalOpticsPropagationAnalysis._setting_metadata}
    kwargs.update(provided)

    with pop_sys.analyses.open_physical_optics_propagation() as an:
        call = getattr(an, method_name)
        if method_name == "run":
            context = MagicMock()
            context.__enter__.side_effect = RuntimeError("Stop before execution")
            forward = Mock(return_value=context)
            monkeypatch.setattr(an, "temp_settings", forward)
            with pytest.raises(RuntimeError, match="Stop before execution"):
                call(**kwargs)
            forward.assert_called_once_with(lock=True, **provided)
        elif method_name == "temp_settings":
            forward = Mock(return_value=MagicMock())
            monkeypatch.setattr(Task, "temp_settings", forward)
            with call(**kwargs) as view:
                assert view is an.settings_view
            forward.assert_called_once_with(lock=False, **provided)
        else:
            forward = Mock()
            monkeypatch.setattr(Task, "settings", forward)
            assert call(**kwargs) is an.settings_view
            forward.assert_called_once_with(lock=False, **provided)


@pytest.mark.parametrize("on_system", (False, True))
def test_explicit_launcher_forwarding(monkeypatch, on_system):
    provided = {
        name: object()
        for name in PhysicalOpticsPropagationAnalysis._setting_metadata
        if name not in ("use_total_power", "use_peak_irradiance", "save_output_beam", "compute_fiber_coupling")
    }
    provided["beam_type"] = "file"
    result = object()
    system = Mock()
    if on_system:
        forward = Mock(return_value=result)
        monkeypatch.setattr(SeqAnalyses, "run_physical_optics_propagation", forward)
        launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
        assert launch(name="POP", **provided) is result
        forward.assert_called_once_with(system, name="POP", **provided)
    else:
        an = MagicMock()
        an.__enter__.return_value = an
        an.run.return_value = result
        monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", Mock(return_value=an))
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        assert launch(system, name="POP", **provided) is result
        an.run.assert_called_once_with(
            name="POP",
            use_total_power=True,
            use_peak_irradiance=True,
            save_output_beam=True,
            compute_fiber_coupling=True,
            **provided,
        )


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize("beam_type", tuple(_BEAM_PARAMETERS))
def test_launcher_default_forwarding(monkeypatch, on_system, beam_type):
    an = MagicMock()
    an.__enter__.return_value = an
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", Mock(return_value=an))
    system = Mock()
    if on_system:
        launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
        result = launch() if beam_type == "gaussian_waist" else launch(beam_type=beam_type)
    else:
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        result = launch(system) if beam_type == "gaussian_waist" else launch(system, beam_type=beam_type)
    assert result is an.run.return_value
    expected = {
        "name": None,
        "beam_type": beam_type,
        **{name: value for name, value in _LAUNCHER_COMMON_DEFAULTS.items() if value is not None},
        "total_power": "auto" if beam_type == "file" else 1.0,
        "use_total_power": True,
        "use_peak_irradiance": False,
        "save_output_beam": False,
        "compute_fiber_coupling": False,
        **{name: _LAUNCHER_BEAM_DEFAULTS[name] for name in _BEAM_PARAMETERS[beam_type]},
    }
    an.run.assert_called_once_with(**expected)


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize(
    "option",
    (
        "show_progress",
        "show_as",
        "contour_format",
        "plot_scale",
        "log_scale",
        "row_or_column",
        "use_total_power",
        "use_peak_irradiance",
        "save_output_beam",
        "compute_fiber_coupling",
    ),
)
def test_launchers_reject_unsupported_options(monkeypatch, on_system, option):
    open_analysis = Mock()
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", open_analysis)
    system = Mock()
    if on_system:
        launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
        with pytest.raises(TypeError, match=option):
            launch(**{option: True})
    else:
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        with pytest.raises(TypeError, match=option):
            launch(system, **{option: True})
    open_analysis.assert_not_called()


@pytest.mark.parametrize("cls", (SeqAnalyses, SeqSystemAnalyses))
def test_launcher_overload_defaults_match_implementation(cls):
    tree = ast.parse(Path(inspect.getfile(cls)).with_suffix(".pyi").read_text())
    definition = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == cls.__name__)
    methods = [
        node
        for node in definition.body
        if isinstance(node, ast.FunctionDef) and node.name == "run_physical_optics_propagation"
    ]
    for method in methods:
        stub = any(isinstance(d, ast.Name) and d.id == "overload" for d in method.decorator_list)
        args = method.args
        defaults = dict(zip([arg.arg for arg in args.kwonlyargs], args.kw_defaults))
        beam_arg = next(arg for arg in args.kwonlyargs if arg.arg == "beam_type")
        annotation = beam_arg.annotation
        for name, expected in _LAUNCHER_COMMON_DEFAULTS.items():
            if name not in defaults:
                assert name.startswith("fiber_") or name == "ignore_fiber_pol"
                continue
            if name == "fiber_type":
                if defaults[name] is None:
                    continue
                assert ast.literal_eval(defaults[name]) is None
                continue
            if name == "total_power":
                if not stub:
                    expected = Ellipsis
                elif isinstance(annotation, ast.Subscript) and isinstance(annotation.slice, ast.Constant):
                    expected = "auto" if annotation.slice.value == "file" else 1.0
            default = defaults[name]
            assert default is not None and ast.literal_eval(default) == expected
        if stub and isinstance(annotation, ast.Subscript):
            assert isinstance(annotation.slice, ast.Constant)
            beam_type = annotation.slice.value
            assert isinstance(beam_type, str)
            if beam_type == "gaussian_waist":
                default = defaults["beam_type"]
                assert default is not None and ast.literal_eval(default) == beam_type
            else:
                assert defaults["beam_type"] is None
            for name in _BEAM_PARAMETERS[beam_type]:
                default = defaults[name]
                assert default is not None and ast.literal_eval(default) == _LAUNCHER_BEAM_DEFAULTS[name]
        else:
            default = defaults["beam_type"]
            assert default is not None and ast.literal_eval(default) == "gaussian_waist"


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize(
    "total_power,peak_irradiance",
    ((None, None), (0, None), (None, 0), ("2 mW", None), (None, "3 mW/mm^2"), ("2 mW", "3 mW/mm^2")),
)
def test_launcher_normalization_forwarding(monkeypatch, on_system, total_power, peak_irradiance):
    an = MagicMock()
    an.__enter__.return_value = an
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", Mock(return_value=an))
    system = Mock()
    if on_system:
        launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
        launch(total_power=total_power, peak_irradiance=peak_irradiance)
    else:
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        launch(system, total_power=total_power, peak_irradiance=peak_irradiance)
    kwargs = an.run.call_args.kwargs
    assert kwargs["use_total_power"] is (total_power is not None)
    assert kwargs["use_peak_irradiance"] is (peak_irradiance is not None)
    for name, value in (("total_power", total_power), ("peak_irradiance", peak_irradiance)):
        if value is None:
            assert name not in kwargs
        else:
            assert kwargs[name] == value


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize("output_beam_file", (None, "explicit.zbf", Path("explicit.zbf"), True))
@pytest.mark.parametrize("zos_version,extension", (("26R1", ".zbf"), ("26R1.01", ".zbf2"), ("26R1.02", ".zbf2")))
def test_launcher_beam_saving_forwarding(monkeypatch, on_system, output_beam_file, zos_version, extension):
    an = MagicMock()
    an.__enter__.return_value = an
    an.opsys.filepath = Path(r"C:\lenses\my.lens.zmx")
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", Mock(return_value=an))
    monkeypatch.setattr(
        zmx.launcher, "get_zos", Mock(return_value=SimpleNamespace(version=zmx.versioning.AZOSVersion(zos_version)))
    )
    system = Mock()
    if on_system:
        launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
        launch(output_beam_file=output_beam_file)
    else:
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        launch(system, output_beam_file=output_beam_file)
    kwargs = an.run.call_args.kwargs
    assert kwargs["save_output_beam"] is (output_beam_file is not None)
    if output_beam_file is None:
        assert "output_beam_file" not in kwargs
    else:
        expected = f"my.lens{extension}" if output_beam_file is True else output_beam_file
        assert kwargs["output_beam_file"] == expected


@pytest.mark.parametrize("on_system", (False, True))
def test_launcher_automatic_beam_filename_requires_lens_filename(monkeypatch, on_system):
    an = MagicMock()
    an.__enter__.return_value = an
    an.opsys.filepath = Path("")
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", Mock(return_value=an))
    system = Mock()
    with pytest.raises(ValueError, match="lens filename"):
        if on_system:
            launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
            launch(output_beam_file=True)
        else:
            launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
            launch(system, output_beam_file=True)
    an.run.assert_not_called()
    an.__exit__.assert_called_once()


@pytest.mark.parametrize("on_system", (False, True))
def test_launcher_output_beam_file_rejects_false(monkeypatch, on_system):
    open_analysis = Mock()
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", open_analysis)
    system = Mock()
    with pytest.raises(TypeError, match="output_beam_file"):
        if on_system:
            launch = getattr(SeqSystemAnalyses(system), "run_physical_optics_propagation")
            launch(output_beam_file=False)
        else:
            launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
            launch(system, output_beam_file=False)
    open_analysis.assert_not_called()


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize("automatic_filename", (False, True))
def test_launcher_saves_output_beam(zos_conn, tmp_path, on_system, automatic_filename):
    system = zos_conn.make_new_system("seq", f"POP saving {uuid4().hex}")
    stem = f"pyzemax_pop_saving_{uuid4().hex}"
    ext = ".zbf2" if zos_conn.version >= zmx.versioning.AZOSVersion("26R1.01") else ".zbf"
    file = zos_conn.data_dir / "POP" / "BEAMFILES" / f"{stem}{ext}"
    try:
        zos_conn.load_seq_sample(r"Physical Optics\Basic Propagation.zmx", opsys=system)
        system.save(tmp_path / f"{stem}.zmx")
        kwargs = {
            "x_sampling": 32,
            "y_sampling": 32,
            "end_surf": 1,
            "output_beam_file": True if automatic_filename else file.name,
        }
        if on_system:
            out = system.analyses.run_physical_optics_propagation(**kwargs)
        else:
            out = SeqAnalyses.run_physical_optics_propagation(system.name, **kwargs)
        assert out.shape == (32, 32)
        assert file.is_file()
        assert file.stat().st_size > 0
    finally:
        system.close()
        file.unlink(missing_ok=True)


@pytest.mark.parametrize("on_system", (False, True))
@pytest.mark.parametrize("normalization", ("default", "auto", "explicit", "peak"))
def test_file_beam_normalization(pop_sys, pop_beam_file, on_system, normalization):
    filename, file_power = pop_beam_file
    kwargs = {
        "beam_type": "file",
        "beam_file": filename,
        "x_sampling": 32,
        "y_sampling": 32,
        "x_width": "0.1 mm",
        "y_width": "0.1 mm",
        "end_surf": 1,
    }
    if normalization == "auto":
        kwargs["total_power"] = "auto"
    elif normalization == "explicit":
        kwargs["total_power"] = 1.0
    elif normalization == "peak":
        kwargs.update(total_power=None, peak_irradiance="3 mW/mm^2")
    if on_system:
        launch = getattr(pop_sys.analyses, "run_physical_optics_propagation")
        out = launch(**kwargs)
    else:
        launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
        out = launch(pop_sys, **kwargs)
    assert out.shape == (32, 32)
    if normalization == "peak":
        assert out.peak_irradiance is not None
        assert out.peak_irradiance.to("mW/mm^2").m == pytest.approx(3, rel=1e-4)
    else:
        assert out.total_power is not None
        expected = (
            zmx.Quantity(1.0, pop_sys.system_data.units.source_units) if normalization == "explicit" else file_power
        )
        assert out.total_power.to(expected.units).m == pytest.approx(expected.m, rel=1e-4)


@pytest.mark.parametrize("on_system", (False, True))
def test_launcher_defaults_override_native_settings(pop_sys, monkeypatch, on_system):
    original_open = SeqAnalyses.open_physical_optics_propagation
    auto_widths = {}
    stale_beam_file = f"pyzemax_pop_stale_{uuid4().hex}.zbf"

    def open_with_stale_settings(opsys):
        an = original_open(opsys)
        an.settings(
            beam_type="gaussian_angle",
            angle_x=2,
            angle_y=2,
            x_sampling=32,
            y_sampling=64,
            x_width="1 mm",
            y_width="2 mm",
            data_type="phase",
            total_power=3,
            use_pol=True,
            separate_xy=True,
            save_output_beam=True,
            output_beam_file=stale_beam_file,
            compute_fiber_coupling=True,
            fiber_type="top_hat",
        )
        original_auto_calculate = an.auto_calculate_beam_sampling

        def capture_auto_widths():
            original_auto_calculate()
            auto_widths.update(x=an.x_width, y=an.y_width)

        monkeypatch.setattr(an, "auto_calculate_beam_sampling", capture_auto_widths)
        return an

    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", staticmethod(open_with_stale_settings))
    if on_system:
        out = pop_sys.analyses.run_physical_optics_propagation()
    else:
        out = SeqAnalyses.run_physical_optics_propagation(pop_sys)
    assert out.shape == (256, 256)
    assert out.metadata.beam_type == "gaussian_waist"
    assert out.metadata.data_type == "irradiance"
    assert not out.metadata.used_pol
    assert not out.metadata.separate_xy
    assert out.metadata.beam_parameters == pytest.approx(
        {
            "waist_x": 0.005,
            "waist_y": 0.005,
            "decenter_x": 0,
            "decenter_y": 0,
            "aperture_x": 0,
            "aperture_y": 0,
            "order_x": 0,
            "order_y": 0,
        }
    )
    assert out.metadata.x_width == auto_widths["x"]
    assert out.metadata.y_width == auto_widths["y"]
    assert out.metadata.end_surf == pop_sys.image_surface.get_basic_info()
    assert set(out.metadata.wave) == {pop_sys.primary_wavelength.name}
    assert out.total_power is not None and out.total_power.m == pytest.approx(1)
    assert out.fiber_coupling is None
    assert out.metadata.fiber_type is None
    assert out.metadata.fiber_parameters is None
    assert not (zmx.launcher.get_zos().data_dir / "POP" / "BEAMFILES" / stale_beam_file).exists()
    assert_no_nan_or_inf(out.z.m)


def test_launcher_explicit_zero_and_beam_type_errors(pop_sys, monkeypatch):
    an = MagicMock()
    an.__enter__.return_value = an
    open_analysis = Mock(return_value=an)
    monkeypatch.setattr(SeqAnalyses, "open_physical_optics_propagation", open_analysis)
    pop_sys.analyses.run_physical_optics_propagation(
        beam_type="gaussian_waist",
        waist_x="15 um",
        decenter_x=0,
        order_x=0,
        use_pol=False,
        zoom=1,
    )
    assert an.run.call_args.kwargs["waist_x"] == "15 um"
    assert an.run.call_args.kwargs["waist_y"] == "5 um"
    assert an.run.call_args.kwargs["decenter_x"] == 0
    assert an.run.call_args.kwargs["order_x"] == 0
    assert an.run.call_args.kwargs["use_pol"] is False
    launch = getattr(SeqAnalyses, "run_physical_optics_propagation")
    with pytest.raises(ValueError, match="Unknown POP beam type"):
        launch(pop_sys, beam_type="not_a_beam")
    open_analysis.assert_called_once()


@pytest.mark.parametrize(
    "beam_type",
    ("gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "astigmatic_gaussian"),
)
def test_launcher_builtin_beam_defaults_execute(pop_sys, beam_type):
    launch = getattr(pop_sys.analyses, "run_physical_optics_propagation")
    out = launch(beam_type=beam_type, end_surf=1)
    assert out.metadata.beam_type == beam_type
    assert out.shape == (256, 256)
    assert set(out.metadata.beam_parameters) == {
        f"{name}_deg" if name in ("angle_x", "angle_y") else name for name in _BEAM_PARAMETERS[beam_type]
    }
    assert_no_nan_or_inf(out.z.m)


def test_launcher_defaults_do_not_mask_incompatible_arguments(pop_sys):
    launch = getattr(pop_sys.analyses, "run_physical_optics_propagation")
    with pytest.raises(ValueError, match="does not support"):
        launch(beam_type="gaussian_angle", waist_x="10 um")


@pytest.mark.parametrize("value", (32, 16384, 32768, 2**30, "64", "128x128"))
def test_sampling_validation(value):
    expected = int(value.split("x")[0]) if isinstance(value, str) else value
    assert _validate_sampling(value) == expected


@pytest.mark.parametrize("value", (0, -32, 16, 33, 2**31, True, 64.0, "32x64", "64x64x64", "invalid"))
def test_invalid_sampling(value):
    with pytest.raises((ValueError, TypeError)):
        _validate_sampling(value)


def test_registration(pop_sys):
    with pop_sys.analyses.open(zmx.AnalysisType.PhysicalOpticsPropagation) as an:
        assert isinstance(an, PhysicalOpticsPropagationAnalysis)
    out = pop_sys.analyses.run(
        zmx.AnalysisType.PhysicalOpticsPropagation,
        x_sampling=32,
        y_sampling=64,
        zoom=1,
    )
    assert isinstance(out, zmx.typing.PhysicalOpticsPropagationOutput)
    with SeqAnalyses.open_physical_optics_propagation(pop_sys) as an:
        assert isinstance(an, PhysicalOpticsPropagationAnalysis)
    out = SeqAnalyses.run_physical_optics_propagation(pop_sys, x_sampling=32, y_sampling=32, zoom=1)
    assert out.shape == (32, 32)

    raw = pop_sys.TheSystem.Analyses.New_Analysis_SettingsFirst(
        zmx.launcher.get_zos().ZOSAPI.Analysis.AnalysisIDM.PhysicalOpticsPropagation,
    )
    with Analysis._from_existing(raw, pop_sys) as mapped:
        assert isinstance(mapped, PhysicalOpticsPropagationAnalysis)


def test_settings_and_parameters(pop_sys, tmp_path):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        assert an.TheAnalysis.HasAnalysisSpecificSettings
        an.settings(
            start_surf="entrance_pupil",
            end_surf="image",
            field=1,
            wave=1,
            beam_type="gaussian_waist",
            waist_x=0.006,
            waist_y=0.007,
            fiber_type="gaussian_waist",
            fiber_parameters={"waist_x": 0.003},
            x_sampling=64,
            y_sampling="128x128",
            x_width="100 um",
            y_width="0.2 mm",
            data_type="phase",
            separate_xy=True,
        )
        assert an.start_surf == "entrance_pupil"
        assert an.end_surf is pop_sys.image_surface
        assert an.field is pop_sys.get_field(1)
        assert an.wave is pop_sys.get_wavelength(1)
        assert an.x_sampling == 64
        assert an.y_sampling == 128
        assert an.x_width.to("um").m == pytest.approx(100)
        assert an.beam_parameters["waist_x"] == pytest.approx(0.006)
        initial = an.settings_view.asdict()
        with an.temp_settings(waist_x=0.02, beam_type="top_hat", x_sampling=32768):
            assert an.beam_type == "top_hat"
            assert an.x_sampling == 32768
        assert an.settings_view.asdict() == initial
        assert_export_import_task_settings_json(an, tmp_path, x_sampling=32768, y_sampling=32)
        assert an.x_sampling == 32768
        cfg = tmp_path / "pop.cfg"
        with pytest.raises(ValueError, match="JSON"):
            an.settings_view.save(cfg)
        an.x_sampling = 64
        an.settings_view.save(cfg)
        an.x_sampling = 32768
        an.settings_view.load(cfg)
        assert an.x_sampling == 64
        with pytest.raises(ValueError, match="Unknown POP parameter"):
            an.beam_parameters = {"not_a_parameter": 1}
        with pytest.raises(ValueError, match="filename"):
            an.output_beam_file = tmp_path / "beam.zbf"


def test_sampling_and_parameter_locks(pop_sys):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(lock=True, x_sampling=64, waist_x=0.005)
        an.x_sampling = 32768
        an.beam_parameters = {"waist_x": 0.1}
        assert an.x_sampling == 64
        assert an.beam_parameters["waist_x"] == pytest.approx(0.005)
        an.settings_view.unlock()


@pytest.mark.parametrize("data_type", ("irradiance", "phase", "ex_irradiance", "transfer_magnitude"))
def test_exec_pop(pop_sys, data_type):
    out = pop_sys.analyses.run_physical_optics_propagation(
        name="POP",
        x_sampling=32,
        y_sampling=64,
        zoom=1,
        data_type=data_type,
        separate_xy=True,
        fiber_type="gaussian_waist",
    )
    assert isinstance(out, PhysicalOpticsPropagationOutput)
    assert out.name == "POP"
    assert out.shape == (64, 32)
    assert out.grid.m.shape == (2, *out.shape)
    assert out.mesh.m.shape == (2, 64, 32)
    assert_no_nan_or_inf(out.z.m)
    assert out.units_x == pop_sys.lens_units
    assert out.units_z == (
        zmx.Unit("rad")
        if "phase" in data_type
        else (
            zmx.Unit("")
            if data_type == "transfer_magnitude"
            else pop_sys.system_data.units.source_units / pop_sys.lens_units**2
        )
    )
    if data_type.startswith("transfer_"):
        assert out.beam_width_x is None
        assert out.beam_width_y is None
    else:
        assert out.beam_width_x is not None and out.beam_width_x.m > 0
        assert out.beam_width_y is not None and out.beam_width_y.m > 0
    if out.fiber_coupling is not None:
        assert out.fiber_coupling.coupling == pytest.approx(
            out.fiber_coupling.system * out.fiber_coupling.receiver,
            abs=2e-6,
        )
    assert out.retrieve_results_text()
    assert_entries_in_data_str(str(out), type(out.metadata))
    if data_type == "phase":
        assert out.center_phase is not None
        assert set(out.phase_reference_radii) == {"x", "y"}
        assert all(radius is None for radius in out.phase_reference_radii.values())
        assert set(out.pilot_beams) == {"x", "y"}
        spherical = PhysicalOpticsPropagationOutput(
            None,
            out.metadata,
            text=out.retrieve_results_text().replace("x phase ref to a plane", "x phase ref to radius 12.5"),
        )
        radius = spherical.phase_reference_radii["x"]
        assert radius is not None and radius.m == pytest.approx(12.5)


@pytest.mark.parametrize("show_as", ("CrossX", "CrossY", "Encircled", "Ensquared", "EnslittedX", "EnslittedY"))
def test_display_modes_keep_full_grid(pop_sys, show_as):
    display_modes = zmx.launcher.get_zos().ZOSAPI.Analysis.PhysicalOptics.POPShowAsTypes
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.TheSettings.ShowAs = getattr(display_modes, show_as)
        out = an.run(x_sampling=32, y_sampling=64, zoom=1)
        assert an.TheSettings.ShowAs == display_modes.FalseColor
    assert out.shape == (64, 32)
    assert_no_nan_or_inf(out.z.m)


@pytest.mark.parametrize("log_scale", ("Log_Minus_5", "Log_Minus_10", "Log_Minus_15"))
def test_log_scale_keeps_linear_grid(pop_sys, log_scale):
    scales = zmx.launcher.get_zos().ZOSAPI.Analysis.PhysicalOptics.POPScaleTypes
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(x_sampling=32, y_sampling=64, zoom=1, data_type="irradiance")
        linear = an.run()
        an.TheSettings.LogScale = getattr(scales, log_scale)
        out = an.run()
        assert an.TheSettings.LogScale == scales.Linear
        assert_allclose(out.z.m, linear.z.m)


def test_high_sampling_matches_normal_grid(pop_sys):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(x_sampling=32, y_sampling=64, zoom=1)
        normal = an.run()
        text, _ = an._run_high_sampling(False)
        high = PhysicalOpticsPropagationOutput(None, normal.metadata, text=text)
        assert high.shape == normal.shape
        assert_allclose(high.z.m, normal.z.m, rtol=1e-6, atol=1e-15)
        assert_allclose(high.x.m, normal.x.m, rtol=1e-4, atol=1e-12)
        assert_allclose(high.y.m, normal.y.m, rtol=1e-4, atol=1e-12)
        assert high.total_power == normal.total_power
        assert high.fiber_coupling == normal.fiber_coupling


@pytest.mark.parametrize("nx, ny", ((16384, 32), (32768, 32), (32, 32768)))
def test_automatic_high_sampling_and_restore(pop_sys, tmp_path, nx, ny):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        an.settings(x_sampling=64, y_sampling=32, zoom=1)
        before = an.settings_view.asdict()
        solution = an.attach_solution()
        out = an.run(x_sampling=nx, y_sampling=ny, end_surf=1)
        assert out.metadata.x_sampling == nx
        assert out.metadata.y_sampling == ny
        assert out.shape == (ny, nx)
        assert_no_nan_or_inf(out.z.m)
        assert an.settings_view.asdict() == before
        assert solution[PhysicalOpticsPropagationOutput] == [out]
        an.detach_solution()
    assert out.retrieve_results_text().startswith("Listing of POP")
    out.write_results_text(tmp_path / "pop.txt", on_overwrite="error")
    with pytest.raises(FileExistsError):
        out.write_results_text(tmp_path / "pop.txt", on_overwrite="error")


@pytest.mark.parametrize("status", ("error", "missing", "no_output"))
def test_high_sampling_status_errors(pop_sys, status):
    zos = zmx.launcher.get_zos()
    fake = create_autospec(PhysicalOpticsPropagationAnalysis, instance=True)
    fake.x_sampling, fake.y_sampling = 32768, 32
    fake.settings_view.save_output_beam = True
    fake.settings_view.output_beam_file = "pop_test.zbf"
    fake.settings_view.save_beam_at_all_surfaces = True
    fake.TheSettings.SaveTo.return_value = True
    execute = fake.opsys.TheSystem.Analyses.RunHighSamplingPOP
    execute.return_value = (
        None
        if status == "missing"
        else SimpleNamespace(
            ErrorCode=zos.ZOSAPI.Analysis.ErrorType.Success if status == "no_output" else object(),
            Text="Forced POP failure",
        )
    )
    with pytest.raises(RuntimeError, match="High-sampling POP"):
        PhysicalOpticsPropagationAnalysis._run_high_sampling(fake, False)
    args = execute.call_args.args
    assert args[4:] == ("pop_test.zbf", True)
    assert not Path(args[0]).exists()
    assert not Path(args[3]).exists()


def test_failed_run_restores_settings(pop_sys, monkeypatch):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()

        def fail(show_progress):
            raise RuntimeError("Forced failure")

        monkeypatch.setattr(an, "_run_high_sampling", fail)
        with pytest.raises(RuntimeError, match="Forced failure"):
            an.run(x_sampling=32768, waist_x=0.01)
        assert an.settings_view.asdict() == before


@pytest.mark.parametrize("sampling", (32, 32768))
def test_missing_output_beam_filename(pop_sys, sampling):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        before = an.settings_view.asdict()
        with pytest.raises(ValueError, match="nonempty"):
            an.run(x_sampling=sampling, y_sampling=32, save_output_beam=True, output_beam_file="")
        assert an.settings_view.asdict() == before


@pytest.mark.parametrize("ext", (".json", ".pkl"))
@pytest.mark.parametrize("high_sampling", (False, True))
def test_output_serialization(pop_sys, tmp_path, ext, high_sampling):
    with pop_sys.analyses.open_physical_optics_propagation() as an:
        assert_task_output_serialization_correct(
            an,
            tmp_path / f"pop{ext}",
            x_sampling=32768 if high_sampling else 32,
            y_sampling=32,
            end_surf=1,
            zoom=1,
            data_type="phase" if ext == ".json" else "irradiance",
        )


@pytest.mark.parametrize("plot_type", ("image", "surface", "contour", "contourf"))
def test_output_plot(pop_sys, tmp_path, plot_type):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    out = pop_sys.analyses.run_physical_optics_propagation(x_sampling=32, y_sampling=64, zoom=1)
    target = tmp_path / "pop.png"
    figure = Figure(figsize=(8, 6))
    FigureCanvasAgg(figure)
    out.save_plot(target, plot_type=plot_type, fig=figure)
    assert target.is_file()


def test_invalid_text_is_not_success_shaped():
    with pytest.raises(ValueError, match="grid dimensions"):
        _parse_grid("The POP run failed")
    text = "Grid size (X by Y): 2 by 2\nPoint spacing (X by Y): 1 by 1 Millimeters\n" "1 2\n3 4\n5 6\n"
    with pytest.raises(ValueError, match="shape"):
        _parse_grid(text)


def test_irradiance_uses_source_and_lens_units(pop_sys):
    units = pop_sys.system_data.units
    source, analysis = units.source_units, units.analysis_units
    try:
        units.source_units = "mW"
        units.analysis_units = "W/cm^2"
        out = pop_sys.analyses.run_physical_optics_propagation(
            x_sampling=32,
            y_sampling=64,
            zoom=1,
            total_power=1,
        )
        assert out.units_z == zmx.Unit("mW/mm^2")
        assert out.total_power is not None
        assert out.total_power.to("mW").m == pytest.approx(1)
        assert out.peak_irradiance is not None
        assert out.peak_irradiance.units == out.units_z
        assert out.peak_irradiance.m == pytest.approx(out.z.m.max(), rel=1e-4)
    finally:
        units.source_units = source
        units.analysis_units = analysis


@pytest.mark.parametrize("encoding", ("utf-16", "utf-8-sig", "cp1252"))
def test_native_text_encodings(tmp_path, encoding):
    text = "POP wavelength: \N{MICRO SIGN}m"
    file = tmp_path / "pop.txt"
    file.write_bytes(text.encode(encoding))
    assert _read_pop_text(file) == text
