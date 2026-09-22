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

"""Test basic properties and functionality of different nsc object types."""

from dataclasses import fields
import math
from pathlib import Path

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.parameter.base import Parameter
from ansys.zemax.opticstudio.parameter.coord import PositionParameter
from ansys.zemax.opticstudio.parameter.radius import NscCurvatureAuxParameter, NscRadiusOfCurvParameter
from ansys.zemax.opticstudio.parameter.sdia import HalfWidthParameter, ZHalfWidthParameter
from ansys.zemax.opticstudio.parameter.sources import (
    ChordToleranceParameter,
    CosineExponentParameter,
    DiodeAstigmatismParameter,
    DiodeDeltaParameter,
    DiodeDivergenceParameter,
    DiodeNumberParameter,
    DiodeSigmaParameter,
    DiodeSuperGaussParameter,
    DiodeWidthParameter,
    DiodeWidthSuperGaussParameter,
    FilamentLengthParameter,
    FilamentRadiusParameter,
    FilamentTurnsParameter,
    GaussDistributionParameter,
    GaussianBeamPositionParameter,
    GaussianBeamSizeParameter,
    SourceDistanceParameter,
    SourceImportedScaleParameter,
    SourceRadialAngleParameter,
    SourceRadialIntensityParameter,
    SourceRadialNumPointsParameter,
    SourceTwoAngleHalfAngleParameter,
    TubeLengthParameter,
    TubeRadiusParameter,
)

from ..utils import assert_entries_in_data_str


@pytest.fixture(scope="module")
def default_nsc_sys(zos_conn):
    zos_conn.reset_system(mode="nsc")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


@pytest.fixture(autouse=True)
def reset_to_default(zos_conn, default_nsc_sys):
    yield default_nsc_sys
    zos_conn.reset_system(default_nsc_sys, mode="nsc")


@pytest.mark.parametrize(
    "type_info",
    (
        (zmx.NscObjectType.Annulus, zmx.typing.AnnulusObject),
        (zmx.nsc_objects.AnnulusObjectData, zmx.typing.AnnulusObject),
        (zmx.NscObjectType.DetectorRectangle, zmx.typing.DetectorRectangleObject),
        (zmx.nsc_objects.detectors.DetectorRectangleObjectData, zmx.typing.DetectorRectangleObject),
        (zmx.NscObjectType.DetectorColor, zmx.typing.DetectorColorObject),
        (zmx.nsc_objects.detectors.DetectorColorObjectData, zmx.typing.DetectorColorObject),
        (zmx.NscObjectType.DetectorPolar, zmx.typing.DetectorPolarObject),
        (zmx.nsc_objects.detectors.DetectorPolarObjectData, zmx.typing.DetectorPolarObject),
        (zmx.NscObjectType.Ellipse, zmx.typing.EllipseObject),
        (zmx.nsc_objects.EllipseObjectData, zmx.typing.EllipseObject),
        (zmx.NscObjectType.NullObject, zmx.typing.NullObject),
        (zmx.nsc_objects.NullObjectData, zmx.typing.NullObject),
        (zmx.NscObjectType.Rectangle, zmx.typing.RectangleObject),
        (zmx.nsc_objects.RectangleObjectData, zmx.typing.RectangleObject),
        (zmx.NscObjectType.StandardLens, zmx.typing.StandardLensObject),
        (zmx.nsc_objects.StandardLensObjectData, zmx.typing.StandardLensObject),
        (zmx.NscObjectType.StandardSurface, zmx.typing.StandardSurfaceObject),
        (zmx.nsc_objects.StandardSurfaceObjectData, zmx.typing.StandardSurfaceObject),
        (zmx.NscObjectType.SourceDiffractive, zmx.typing.SourceDiffractiveObject),
        (zmx.nsc_objects.sources.SourceDiffractiveObjectData, zmx.typing.SourceDiffractiveObject),
        (zmx.NscObjectType.SourceDiode, zmx.typing.SourceDiodeObject),
        (zmx.nsc_objects.sources.SourceDiodeObjectData, zmx.typing.SourceDiodeObject),
        (zmx.NscObjectType.SourceDLL, zmx.typing.SourceDLLObject),
        (zmx.nsc_objects.sources.SourceDLLObjectData, zmx.typing.SourceDLLObject),
        (zmx.NscObjectType.SourcePoint, zmx.typing.SourcePointObject),
        (zmx.nsc_objects.sources.SourcePointObjectData, zmx.typing.SourcePointObject),
        (zmx.NscObjectType.SourceRadial, zmx.typing.SourceRadialObject),
        (zmx.nsc_objects.sources.SourceRadialObjectData, zmx.typing.SourceRadialObject),
        (zmx.NscObjectType.SourceRay, zmx.typing.SourceRayObject),
        (zmx.nsc_objects.sources.SourceRayObjectData, zmx.typing.SourceRayObject),
        (zmx.NscObjectType.SourceObject, zmx.typing.SourceReferenceObject),
        (zmx.nsc_objects.sources.SourceReferenceObjectData, zmx.typing.SourceReferenceObject),
        (zmx.NscObjectType.SourceRectangle, zmx.typing.SourceRectangleObject),
        (zmx.nsc_objects.sources.SourceRectangleObjectData, zmx.typing.SourceRectangleObject),
        (zmx.NscObjectType.SourceTube, zmx.typing.SourceTubeObject),
        (zmx.nsc_objects.sources.SourceTubeObjectData, zmx.typing.SourceTubeObject),
        (zmx.NscObjectType.SourceTwoAngle, zmx.typing.SourceTwoAngleObject),
        (zmx.nsc_objects.sources.SourceTwoAngleObjectData, zmx.typing.SourceTwoAngleObject),
        (zmx.NscObjectType.SourceEllipse, zmx.typing.SourceEllipseObject),
        (zmx.nsc_objects.sources.SourceEllipseObjectData, zmx.typing.SourceEllipseObject),
        (zmx.NscObjectType.SourceEULUMDATFile, zmx.typing.SourceEULUMDATFileObject),
        (zmx.nsc_objects.sources.SourceEULUMDATFileObjectData, zmx.typing.SourceEULUMDATFileObject),
        (zmx.NscObjectType.SourceFilament, zmx.typing.SourceFilamentObject),
        (zmx.nsc_objects.sources.SourceFilamentObjectData, zmx.typing.SourceFilamentObject),
        (zmx.NscObjectType.SourceFile, zmx.typing.SourceFileObject),
        (zmx.nsc_objects.sources.SourceFileObjectData, zmx.typing.SourceFileObject),
        (zmx.NscObjectType.SourceGaussian, zmx.typing.SourceGaussianObject),
        (zmx.nsc_objects.sources.SourceGaussianObjectData, zmx.typing.SourceGaussianObject),
        (zmx.NscObjectType.SourceIESNAFile, zmx.typing.SourceIESNAFileObject),
        (zmx.nsc_objects.sources.SourceIESNAFileObjectData, zmx.typing.SourceIESNAFileObject),
        (zmx.NscObjectType.SourceImported, zmx.typing.SourceImportedObject),
        (zmx.nsc_objects.sources.SourceImportedObjectData, zmx.typing.SourceImportedObject),
        (zmx.NscObjectType.SourceVolumeCylindrical, zmx.typing.SourceVolumeCylindricalObject),
        (
            zmx.nsc_objects.sources.SourceVolumeCylindricalObjectData,
            zmx.typing.SourceVolumeCylindricalObject,
        ),
        (zmx.NscObjectType.SourceVolumeElliptical, zmx.typing.SourceVolumeEllipseObject),
        (
            zmx.nsc_objects.sources.SourceVolumeEllipseObjectData,
            zmx.typing.SourceVolumeEllipseObject,
        ),
        (zmx.NscObjectType.SourceVolumeRectangular, zmx.typing.SourceVolumeRectangularObject),
        (
            zmx.nsc_objects.sources.SourceVolumeRectangularObjectData,
            zmx.typing.SourceVolumeRectangularObject,
        ),
        (zmx.NscObjectType.StopElliptical, zmx.typing.StopEllipticalObject),
        (zmx.nsc_objects.stops.StopEllipticalObjectData, zmx.typing.StopEllipticalObject),
        (zmx.NscObjectType.StopRectangular, zmx.typing.StopRectangularObject),
        (zmx.nsc_objects.stops.StopRectangularObjectData, zmx.typing.StopRectangularObject),
        (zmx.NscObjectType.Triangle, zmx.typing.TriangleObject),
        (zmx.nsc_objects.TriangleObjectData, zmx.typing.TriangleObject),
    ),
)
def test_nsc_object_type_objects(default_nsc_sys, type_info):
    opsys = default_nsc_sys

    obj_type_or_data, expect_cls = type_info

    if isinstance(obj_type_or_data, zmx.NscObjectType):
        obj_type = obj_type_or_data
        obj = opsys.append(obj_type=obj_type)
    else:
        assert issubclass(obj_type_or_data, zmx.nsc_objects.NscObjectData)
        data = obj_type_or_data()
        obj_type = data.obj_type
        obj = opsys.append(data=data)

    assert isinstance(obj, expect_cls)
    assert obj.data_type == obj_type
    assert obj.obj_type == obj_type
    assert obj.data_class_type == expect_cls.data_class_type

    default_data = expect_cls.data_class_type()
    for field in fields(expect_cls.data_class_type):
        assert hasattr(obj, field.name)
        p = getattr(obj, field.name)
        expect = getattr(default_data, field.name)
        if isinstance(p, Parameter):
            if not p.is_enabled:
                if isinstance(expect, zmx.Quantity):
                    assert isinstance(p.value, zmx.Quantity)
                    assert math.isnan(p.value.m)
                else:
                    assert isinstance(p.value, str)
                    assert not p.value

                assert "DISABLED" in str(p)

                continue

            assert "DISABLED" not in str(p)

            if isinstance(p, (NscRadiusOfCurvParameter, NscCurvatureAuxParameter)):
                assert p.value.m == 0 or math.isinf(p.value.m)
                continue

            p = p.value
        if isinstance(p, str) and p.casefold() == "none":
            p = ""

        if isinstance(p, np.ndarray) and p.size > 0 and all(isinstance(param, Parameter) for param in p):
            if isinstance(p[0].value, zmx.Quantity):
                p = zmx.Quantity(np.array([param.value.m for param in p]), p[0].value.u)
            else:
                p = np.array([param.value for param in p])

        if (
            obj_type
            in (
                zmx.NscObjectType.SourceDLL,
                zmx.NscObjectType.SourceEULUMDATFile,
                zmx.NscObjectType.SourceFile,
                zmx.NscObjectType.SourceIESNAFile,
                zmx.NscObjectType.SourceImported,
            )
            and field.name == "filepath"
        ):
            assert isinstance(p, Path)
            assert p.is_file()
        elif obj_type == zmx.NscObjectType.SourceObject and field.name == "parent_obj" and p is not None:
            assert p.number == expect
        elif isinstance(p, zmx.Quantity) and isinstance(p.m, np.ndarray):
            assert p.u == expect.u
            np.testing.assert_array_equal(p.m, expect.m)
        else:
            assert p == expect

    if obj.obj_type == zmx.NscObjectType.StopElliptical or obj.obj_type == zmx.NscObjectType.StopRectangular:
        assert obj.is_stop_object
        assert obj.material.value == "ABSORB"
    else:
        assert not obj.is_stop_object
        assert not obj.has_material

    if obj.obj_type == zmx.NscObjectType.Triangle:
        assert obj.is_right_angled
        assert not obj.is_equilateral
        assert obj.length_between_vertices(1, 2) == zmx.Quantity(1, opsys.lens_units)
        assert obj.length_between_vertices(1, 3) == zmx.Quantity(1, opsys.lens_units)
        assert obj.length_between_vertices(2, 3) == zmx.Quantity(math.sqrt(2), opsys.lens_units)

    assert_entries_in_data_str(str(obj), expect_cls.data_class_type)


@pytest.mark.parametrize(
    "type_info",
    (
        (
            zmx.enums.nscobjects.SourceArrayType.Rectangular,
            zmx.typing.RectangularSourceArraySettings,
            {"nx": 5, "ny": 5, "dx": 0.1, "dy": 0.2},
        ),
        (
            zmx.enums.nscobjects.SourceArrayType.Circular,
            zmx.typing.CircularSourceArraySettings,
            {"n": 11, "radius": 12.2},
        ),
        (
            zmx.enums.nscobjects.SourceArrayType.Hexapolar,
            zmx.typing.HexapolarSourceArraySettings,
            {"n_rings": 3, "spacing": 0.5},
        ),
        (
            zmx.enums.nscobjects.SourceArrayType.Hexagonal,
            zmx.typing.HexagonalSourceArraySettings,
            {"n_rings": 5, "spacing": 2},
        ),
    ),
)
def test_source_array_settings(default_nsc_sys, type_info):
    opsys = default_nsc_sys
    arr_type, expect_cls, init_kwargs = type_info

    source = opsys.append(zmx.NscObjectType.SourceRay)
    assert not source.is_array

    arr = source.change_array_settings(arr_type, **init_kwargs)
    assert isinstance(arr, expect_cls)
    assert source.is_array
    assert source.array_settings is arr

    for k, v in init_kwargs.items():
        val = getattr(arr, k)
        if isinstance(val, Parameter):
            assert np.isclose(zmx.value_magnitude(val.value), v)
        else:
            assert val == v

    assert_entries_in_data_str(str(arr), expect_cls.data_class_type)


def test_source_ray_random_seed_property(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceRay)

    assert not isinstance(obj.random_seed, Parameter)
    assert obj.random_seed is False

    obj.random_seed = True
    assert obj.random_seed is True

    obj.random_seed = False
    assert obj.random_seed is False

    obj = opsys.append(data=zmx.nsc_objects.sources.SourceRayObjectData(random_seed=True))
    assert obj.random_seed is True


def test_source_file_randomize_property(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceFile)

    assert not isinstance(obj.randomize, Parameter)
    assert obj.randomize is False

    obj.randomize = True
    assert obj.randomize is True

    obj.randomize = False
    assert obj.randomize is False


def test_source_file_filename_property(default_nsc_sys, tmp_path, monkeypatch):
    opsys = default_nsc_sys
    source_dir = tmp_path / "Objects" / "Sources" / "Source Files"
    source_dir.mkdir(parents=True)
    source_file = source_dir / "test_source.dat"
    source_file.write_text("", encoding="utf-8")

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceFile)
    reload_count = 0

    def reload():
        nonlocal reload_count
        reload_count += 1
        return True

    monkeypatch.setattr(obj, "_SourceFileObject__get_source_file_directories", lambda: [source_dir])
    monkeypatch.setattr(obj, "reload", reload)

    obj.filename = source_file.name

    assert obj.filename == source_file.name
    assert obj.comment == source_file.name
    assert obj.filepath == source_file
    assert reload_count == 1

    obj.filepath = source_file
    assert obj.filename == source_file.name
    assert reload_count == 2

    obj.filename = None
    # Setting the filename to None should default to the first available source file.
    assert obj.filename == source_file.name
    assert obj.filepath == source_file
    assert reload_count == 3

    with pytest.raises(ValueError, match="Source file filename 'missing.dat' is invalid"):
        obj.filename = "missing.dat"


def test_source_dll_filename_property(default_nsc_sys, tmp_path, monkeypatch):
    opsys = default_nsc_sys
    dll_dir = tmp_path / "DLL" / "Sources"
    dll_dir.mkdir(parents=True)
    source_dll = dll_dir / "test_source.dll"
    source_dll.write_text("", encoding="utf-8")
    (dll_dir / "not_a_source.txt").write_text("", encoding="utf-8")

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceDLL)
    reload_count = 0

    def reload():
        nonlocal reload_count
        reload_count += 1
        return True

    monkeypatch.setattr(obj, "_SourceDLLObject__get_source_dll_directories", lambda: [dll_dir])
    monkeypatch.setattr(obj, "reload", reload)

    assert list(obj.get_available_filenames()) == [source_dll.name]

    obj.filename = source_dll.name

    assert obj.filename == source_dll.name
    assert obj.comment == source_dll.name
    assert obj.filepath == source_dll
    assert reload_count == 1

    obj.filepath = source_dll
    assert obj.filename == source_dll.name
    assert reload_count == 2

    obj.filename = None
    assert obj.filename == source_dll.name
    assert reload_count == 3

    with pytest.raises(ValueError, match="Source DLL filename 'missing.dll' is invalid"):
        obj.filename = "missing.dll"


def test_source_eulumdat_file_properties(default_nsc_sys, tmp_path, monkeypatch):
    opsys = default_nsc_sys
    eulumdat_dir = tmp_path / "Objects" / "Sources" / "EULUMDAT"
    eulumdat_dir.mkdir(parents=True)
    source_file = eulumdat_dir / "test_source.ldt"
    source_file.write_text("", encoding="utf-8")
    (eulumdat_dir / "not_a_source.txt").write_text("", encoding="utf-8")

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceEULUMDATFile)
    reload_count = 0

    def reload():
        nonlocal reload_count
        reload_count += 1
        return True

    monkeypatch.setattr(obj, "_SourceEULUMDATFileObject__get_eulumdat_file_directories", lambda: [eulumdat_dir])
    monkeypatch.setattr(obj, "reload", reload)

    assert list(obj.get_available_filenames()) == [source_file.name]

    obj.filename = source_file.name

    assert obj.filename == source_file.name
    assert obj.comment.casefold() == source_file.name.casefold()
    assert obj.filepath == source_file
    assert reload_count == 1

    obj.filepath = source_file
    assert obj.filename == source_file.name
    assert reload_count == 2

    obj.filename = None
    assert obj.filename == source_file.name
    assert reload_count == 3

    assert not isinstance(obj.lumens_in_file, Parameter)
    assert isinstance(obj.lumens_in_file, zmx.Quantity)
    assert str(obj.lumens_in_file.units) == "lumen"

    with pytest.raises(ValueError, match="EULUMDAT source file filename 'missing.ldt' is invalid"):
        obj.filename = "missing.ldt"


def test_source_iesna_file_properties(default_nsc_sys, tmp_path, monkeypatch):
    opsys = default_nsc_sys
    iesna_dir = tmp_path / "Objects" / "Sources" / "IESNA"
    iesna_dir.mkdir(parents=True)
    source_file = iesna_dir / "test_source.ies"
    source_file.write_text("", encoding="utf-8")
    (iesna_dir / "not_a_source.txt").write_text("", encoding="utf-8")

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceIESNAFile)
    reload_count = 0

    def reload():
        nonlocal reload_count
        reload_count += 1
        return True

    monkeypatch.setattr(obj, "_SourceIESNAFileObject__get_iesna_file_directories", lambda: [iesna_dir])
    monkeypatch.setattr(obj, "reload", reload)

    assert list(obj.get_available_filenames()) == [source_file.name]

    obj.filename = source_file.name

    assert obj.filename == source_file.name
    assert obj.comment.casefold() == source_file.name.casefold()
    assert obj.filepath == source_file
    assert reload_count == 1

    obj.filepath = source_file
    assert obj.filename == source_file.name
    assert reload_count == 2

    obj.filename = None
    assert obj.filename == source_file.name
    assert reload_count == 3

    assert not isinstance(obj.lumens_in_file, Parameter)
    assert isinstance(obj.lumens_in_file, zmx.Quantity)
    assert str(obj.lumens_in_file.units) == "lumen"

    with pytest.raises(ValueError, match="IESNA source file filename 'missing.ies' is invalid"):
        obj.filename = "missing.ies"


def test_source_imported_file_properties(default_nsc_sys, tmp_path, monkeypatch):
    opsys = default_nsc_sys
    cad_dir = tmp_path / "Objects" / "CAD Files"
    cad_dir.mkdir(parents=True)
    source_file = cad_dir / "test_source.iges"
    source_file.write_text("", encoding="utf-8")
    (cad_dir / "test_source.stp").write_text("", encoding="utf-8")
    (cad_dir / "test_source.sat").write_text("", encoding="utf-8")
    (cad_dir / "not_a_source.txt").write_text("", encoding="utf-8")

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceImported)
    reload_count = 0

    def reload():
        nonlocal reload_count
        reload_count += 1
        return True

    monkeypatch.setattr(obj, "_SourceImportedObject__get_source_imported_directories", lambda: [cad_dir])
    monkeypatch.setattr(obj, "reload", reload)

    assert set(obj.get_available_filenames()) == {"test_source.iges", "test_source.sat", "test_source.stp"}

    obj.filename = source_file.name

    assert obj.filename == source_file.name
    assert obj.comment == source_file.name
    assert obj.filepath == source_file
    assert reload_count == 1

    obj.filepath = source_file
    assert obj.filename == source_file.name
    assert reload_count == 2

    obj.filename = None
    assert obj.filename in {"test_source.iges", "test_source.sat", "test_source.stp"}
    assert obj.filepath == cad_dir / obj.filename
    assert reload_count == 3

    assert isinstance(obj.scale, SourceImportedScaleParameter)
    assert isinstance(obj.cos_factor, CosineExponentParameter)

    obj.scale = 2.5
    obj.cos_factor = 4.0

    assert obj.scale.value == 2.5
    assert obj.cos_factor.value == 4.0

    with pytest.raises(ValueError, match="Imported source CAD file filename 'missing.iges' is invalid"):
        obj.filename = "missing.iges"


def test_source_gaussian_parameters(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceGaussian)

    assert isinstance(obj.beam_size, GaussianBeamSizeParameter)
    assert isinstance(obj.beam_position, GaussianBeamPositionParameter)

    obj.beam_size = 2.5
    obj.beam_position = 4.0

    assert obj.beam_size.value == zmx.Quantity(2.5, opsys.lens_units)
    assert obj.beam_position.value == zmx.Quantity(4.0, opsys.lens_units)


def test_source_rectangle_parameters(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceRectangle)

    assert isinstance(obj.x_half_width, HalfWidthParameter)
    assert isinstance(obj.y_half_width, HalfWidthParameter)
    assert isinstance(obj.distance, SourceDistanceParameter)
    assert isinstance(obj.cosine_exp, CosineExponentParameter)
    assert isinstance(obj.gauss_x, GaussDistributionParameter)
    assert isinstance(obj.gauss_y, GaussDistributionParameter)
    assert isinstance(obj.source_x, PositionParameter)
    assert isinstance(obj.source_y, PositionParameter)

    obj.x_half_width = 1.0
    obj.y_half_width = 2.0
    obj.distance = 3.0
    obj.cosine_exp = 4.0
    obj.gauss_x = 5.0
    obj.gauss_y = 6.0
    obj.source_x = 7.0
    obj.source_y = 8.0

    assert obj.x_half_width.value == zmx.Quantity(1.0, opsys.lens_units)
    assert obj.y_half_width.value == zmx.Quantity(2.0, opsys.lens_units)
    assert obj.distance.value == zmx.Quantity(3.0, opsys.lens_units)
    assert obj.cosine_exp.value == 4.0
    assert obj.gauss_x.value == 5.0
    assert obj.gauss_y.value == 6.0
    assert obj.source_x.value == zmx.Quantity(7.0, opsys.lens_units)
    assert obj.source_y.value == zmx.Quantity(8.0, opsys.lens_units)


def test_source_tube_parameters(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceTube)

    assert isinstance(obj.tube_length, TubeLengthParameter)
    assert isinstance(obj.tube_radius, TubeRadiusParameter)

    obj.tube_length = 2.5
    obj.tube_radius = 4.0

    assert obj.tube_length.value == zmx.Quantity(2.5, opsys.lens_units)
    assert obj.tube_radius.value == zmx.Quantity(4.0, opsys.lens_units)


def test_source_two_angle_properties(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceTwoAngle)

    assert isinstance(obj.x_half_width, HalfWidthParameter)
    assert isinstance(obj.y_half_width, HalfWidthParameter)
    assert isinstance(obj.x_half_angle, SourceTwoAngleHalfAngleParameter)
    assert isinstance(obj.y_half_angle, SourceTwoAngleHalfAngleParameter)
    assert not isinstance(obj.spatial_shape, Parameter)
    assert not isinstance(obj.angular_shape, Parameter)
    assert not isinstance(obj.uniform_angle, Parameter)

    obj.x_half_width = 1.0
    obj.y_half_width = 2.0
    obj.x_half_angle = 3.0
    obj.y_half_angle = 4.0
    obj.spatial_shape = "elliptical"
    obj.angular_shape = "elliptical"
    obj.uniform_angle = "uniform_in_angle_space"

    assert obj.x_half_width.value == zmx.Quantity(1.0, opsys.lens_units)
    assert obj.y_half_width.value == zmx.Quantity(2.0, opsys.lens_units)
    assert obj.x_half_angle.value == zmx.Quantity(3.0, "degrees")
    assert obj.y_half_angle.value == zmx.Quantity(4.0, "degrees")
    assert obj.spatial_shape == "elliptical"
    assert obj.angular_shape == "elliptical"
    assert obj.uniform_angle == "uniform_in_angle_space"

    obj.x_half_angle = 90.0
    assert obj.x_half_angle.value == zmx.Quantity(89.0, "degrees")

    with pytest.raises(ValueError, match="Expected shape to be one of"):
        obj.spatial_shape = "square"  # pyright: ignore[reportAttributeAccessIssue]

    with pytest.raises(ValueError, match="Expected uniform angle to be one of"):
        obj.uniform_angle = "uniform"  # pyright: ignore[reportAttributeAccessIssue]


def test_source_radial_parameters(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceRadial)

    assert isinstance(obj.x_half_width, HalfWidthParameter)
    assert isinstance(obj.y_half_width, HalfWidthParameter)
    assert isinstance(obj.min_angle, SourceRadialAngleParameter)
    assert isinstance(obj.max_angle, SourceRadialAngleParameter)
    assert isinstance(obj.number_of_points, SourceRadialNumPointsParameter)
    assert isinstance(obj.intensity(1), SourceRadialIntensityParameter)
    assert len(obj.intensities) == 5

    obj.x_half_width = 1.0
    obj.y_half_width = 2.0
    obj.min_angle = 3.0
    obj.max_angle = 45.0
    obj.intensity(1, 0.25)
    obj.intensities = {3: 0.75}

    assert obj.x_half_width.value == zmx.Quantity(1.0, opsys.lens_units)
    assert obj.y_half_width.value == zmx.Quantity(2.0, opsys.lens_units)
    assert obj.min_angle.value == zmx.Quantity(3.0, "degrees")
    assert obj.max_angle.value == zmx.Quantity(45.0, "degrees")
    assert obj.intensity(1).value == zmx.Quantity(0.25, "")
    assert obj.intensity(3).value == zmx.Quantity(0.75, "")

    obj.number_of_points = 7
    assert len(obj.intensities) == 7
    assert isinstance(obj.intensity(7), SourceRadialIntensityParameter)
    obj.intensities = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
    assert obj.intensity(7).value == zmx.Quantity(0.7, "")
    assert zmx.NscObjectType.SourceRadial in opsys.tabulate(show=False)

    with pytest.raises(ValueError, match="must be >= 5"):
        obj.number_of_points = 4

    with pytest.raises(ValueError, match="Intensity index must be between"):
        obj.intensity(8)


def test_source_filament_parameters(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceFilament)

    assert isinstance(obj.filament_length, FilamentLengthParameter)
    assert isinstance(obj.filament_radius, FilamentRadiusParameter)
    assert isinstance(obj.turns, FilamentTurnsParameter)

    obj.filament_length = 2.5
    obj.filament_radius = 4.0
    obj.turns = 6.0

    assert obj.filament_length.value == zmx.Quantity(2.5, opsys.lens_units)
    assert obj.filament_radius.value == zmx.Quantity(4.0, opsys.lens_units)
    assert obj.turns.value == 6.0


def test_source_diode_parameters(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceDiode)

    assert isinstance(obj.astigmatism, DiodeAstigmatismParameter)
    assert isinstance(obj.x_divergence, DiodeDivergenceParameter)
    assert isinstance(obj.y_divergence, DiodeDivergenceParameter)
    assert isinstance(obj.x_super_gauss, DiodeSuperGaussParameter)
    assert isinstance(obj.y_super_gauss, DiodeSuperGaussParameter)
    assert isinstance(obj.number_x, DiodeNumberParameter)
    assert isinstance(obj.number_y, DiodeNumberParameter)
    assert isinstance(obj.delta_x, DiodeDeltaParameter)
    assert isinstance(obj.delta_y, DiodeDeltaParameter)
    assert isinstance(obj.x_sigma, DiodeSigmaParameter)
    assert isinstance(obj.y_sigma, DiodeSigmaParameter)
    assert isinstance(obj.x_width, DiodeWidthParameter)
    assert isinstance(obj.y_width, DiodeWidthParameter)
    assert isinstance(obj.x_width_hx, DiodeWidthSuperGaussParameter)
    assert isinstance(obj.y_width_hy, DiodeWidthSuperGaussParameter)

    obj.astigmatism = 0.5
    obj.x_divergence = 1.0
    obj.y_divergence = 2.0
    obj.x_super_gauss = 3.0
    obj.y_super_gauss = 4.0
    obj.number_x = 5
    obj.number_y = 6
    obj.delta_x = 7.0
    obj.delta_y = 8.0
    obj.x_sigma = 9.0
    obj.y_sigma = 10.0
    obj.x_width = 11.0
    obj.y_width = 12.0
    obj.x_width_hx = 13.0
    obj.y_width_hy = 14.0

    assert obj.astigmatism.value == zmx.Quantity(0.5, opsys.lens_units)
    assert obj.x_divergence.value == zmx.Quantity(1.0, "degrees")
    assert obj.y_divergence.value == zmx.Quantity(2.0, "degrees")
    assert obj.x_super_gauss.value == 3.0
    assert obj.y_super_gauss.value == 4.0
    assert obj.number_x.value == 5
    assert obj.number_y.value == 6
    assert obj.delta_x.value == zmx.Quantity(7.0, opsys.lens_units)
    assert obj.delta_y.value == zmx.Quantity(8.0, opsys.lens_units)
    assert obj.x_sigma.value == zmx.Quantity(9.0, opsys.lens_units)
    assert obj.y_sigma.value == zmx.Quantity(10.0, opsys.lens_units)
    assert obj.x_width.value == zmx.Quantity(11.0, opsys.lens_units)
    assert obj.y_width.value == zmx.Quantity(12.0, opsys.lens_units)
    assert obj.x_width_hx.value == 13.0
    assert obj.y_width_hy.value == 14.0


def test_source_reference_object_parameters(default_nsc_sys):
    opsys = default_nsc_sys
    parent_obj = opsys.append(obj_type=zmx.NscObjectType.Rectangle)
    parent_obj.name = "parent"

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceObject)

    assert not isinstance(obj.parent_obj, Parameter)
    assert obj.parent_obj is None
    assert isinstance(obj.chord_tol, ChordToleranceParameter)
    assert isinstance(obj.cos_factor, CosineExponentParameter)

    obj.parent_obj = None
    assert obj.parent_obj is None

    obj.parent_obj = parent_obj
    assert obj.parent_obj is parent_obj

    obj.parent_obj = parent_obj.number
    assert obj.parent_obj is parent_obj

    obj.parent_obj = "parent"
    assert obj.parent_obj is parent_obj

    obj.chord_tol = 2.5
    obj.cos_factor = 4.0

    assert obj.chord_tol.value == zmx.Quantity(2.5, opsys.lens_units)
    assert obj.cos_factor.value == 4.0


@pytest.mark.parametrize(
    "obj_type",
    (
        zmx.NscObjectType.SourceVolumeCylindrical,
        zmx.NscObjectType.SourceVolumeElliptical,
        zmx.NscObjectType.SourceVolumeRectangular,
    ),
)
def test_source_volume_half_width_parameters(default_nsc_sys, obj_type):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=obj_type)

    assert isinstance(obj.x_half_width, HalfWidthParameter)
    assert isinstance(obj.y_half_width, HalfWidthParameter)
    assert isinstance(obj.z_half_width, ZHalfWidthParameter)

    obj.x_half_width = 1.0
    obj.y_half_width = 2.0
    obj.z_half_width = 3.0

    assert obj.x_half_width.value == zmx.Quantity(1.0, opsys.lens_units)
    assert obj.y_half_width.value == zmx.Quantity(2.0, opsys.lens_units)
    assert obj.z_half_width.value == zmx.Quantity(3.0, opsys.lens_units)


def test_source_diffractive_sampling_property(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.SourceDiffractive)

    assert not isinstance(obj.sampling, Parameter)
    assert obj.sampling == "32x32"

    obj.sampling = "64x64"

    assert obj.sampling == "64x64"

    with pytest.raises(ValueError, match="Expected sampling to be one of"):
        obj.sampling = "bad"  # pyright: ignore[reportAttributeAccessIssue]


def test_source_file_wavelength_range(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append("SourceFile")
    obj.filename = "CREE_XTE_1M.SDF"

    min_wavelength, max_wavelength = obj.wavelength_range(num_rays=1000)
    assert min_wavelength < max_wavelength


def test_nsc_object_faces(default_nsc_sys):
    opsys = default_nsc_sys

    obj = opsys.append(obj_type=zmx.NscObjectType.StandardLens)

    assert isinstance(obj.faces, zmx.typing.NscObjectFaces)
    assert len(obj.faces) > 0
    assert obj.faces.names == tuple(face.name for face in obj.faces)

    face = obj.faces[0]
    assert isinstance(face, zmx.typing.NscObjectFace)
    assert face.face_number == 0
    assert face.number == 0
    assert str(face) == face.name
    assert face == face.name
    assert face in obj.faces
    assert face.name in obj.faces
    assert obj.faces.index(face) == 0
    assert obj.faces[face.name] is face
    assert obj.faces[face.name.casefold()] is face

    with pytest.raises(ValueError, match="Face index 999 is out of range"):
        obj.faces[999]

    with pytest.raises(KeyError, match="Face 'nonexistent' not found"):
        obj.faces["nonexistent"]
