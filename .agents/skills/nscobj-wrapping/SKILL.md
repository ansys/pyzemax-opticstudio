---
name: nscobj-wrapping
description: 'Wrap a new non-sequential (NSC) object type using the existing NscObject class architecture. Use when: adding a new NSC object type wrapper, creating an NscObjectData subclass, registering NSC object type overloads, creating Parameter subclasses for NSC object properties.'
argument-hint: 'Name and properties of the NSC object type to wrap (e.g. "Aspheric Surface with conic and coefficients")'
---

# Wrapping a New Non-Sequential (NSC) Object Type

This skill guides you through the complete workflow for wrapping a new non-sequential
component (NSC) object type in the pyzemax-opticstudio codebase. It covers creating
the data class, the object wrapper class, any new parameter classes needed, and
registering the object in all required overload and mapper locations.

## When to Use

- Adding first-class support for a ZOS-API NSC object type that currently
  falls back to `ProxyNscObject`
- The target object type exists in the `NscObjectType` enum in
  `src/ansys/zemax/opticstudio/enums/nscobjects.py`

## Prerequisites

Before starting, you need:

1. **The ZOS-API NSC object type name** (as it appears in the `NscObjectType` enum,
   e.g. `NscObjectType.AsphericSurface`)

The remaining information (interface name, properties, cell accessors) should be
obtained automatically via Step 0 below.

## Architecture Overview

NSC objects have a richer class hierarchy than sequential surfaces, with intermediate
abstract bases for specific object categories:

| Category | Base Class | Module | Common Traits |
|----------|-----------|--------|---------------|
| General | `NscObject` | `nsc_objects/nscobj.py` | Position (x,y,z), tilt (tx,ty,tz), material |
| Detectors | `DetectorObject` | `nsc_objects/detectors/base.py` | Pixel counts, data extraction methods |
| Sources | `SourceObject` | `nsc_objects/sources/base.py` | Ray counts, power, wave number; no material |
| Geometry | `NscObject` (direct) | `nsc_objects/plane_geometries.py` | Half-width parameters |
| Stops | `NscObject` (direct) | `nsc_objects/stops.py` | Default material `"ABSORB"` |

Determine which category the new object belongs to before choosing the base class.

## Procedure

Follow these steps in order. Each step references existing code patterns to follow.

---

### Step 0: Scrape the ZOS-API Object Interface Definition

Before writing any code, fetch the ZOS-API documentation for the target object's
interface to discover its properties, cell accessors, and data types. This enables
automated generation of the wrapper classes.

#### URL Construction

The ZOS-API reference docs live at:

```
https://developer.ansys.com/docs/zemax-opticstudio-zos-api-2026-r1/reference/
```

The IObject subpage URL follows this pattern — the interface name
`ZOSAPI.Editors.NCE.IObject<PascalCaseName>` maps to a URL slug of the form:

```
interface_z_o_s_a_p_i_1_1_editors_1_1_n_c_e_1_1_i_object_<snake_case_name>.md
```

**Conversion rules** for the slug suffix (`<snake_case_name>`):
- Split the PascalCase object type name into words at uppercase boundaries
- Lowercase everything and join with underscores
- Examples:
  - `StandardSurface` → `standard_surface`
  - `StandardLens` → `standard_lens`
  - `DetectorRectangle` → `detector_rectangle`
  - `SourcePoint` → `source_point`
  - `SourceVolumeElliptical` → `source_volume_elliptical`
  - `AsphericSurface` → `aspheric_surface`

The **main IObject page** (listing all object interface links) is:

```
https://developer.ansys.com/docs/zemax-opticstudio-zos-api-2026-r1/reference/interface_z_o_s_a_p_i_1_1_editors_1_1_n_c_e_1_1_i_object.md
```

#### Scraping Procedure

1. **Fetch the specific object interface page** using the constructed URL. Use the
   `fetch_webpage` tool with a query like `"properties cells <ObjectTypeName>"`.

2. **If the specific page fails** (403, 404, etc.), try fetching the main IObject
   page instead and look for a link to the target interface.

3. **Extract from the page content:**
   - **Interface name**: Confirm the exact `IObject<Name>` string (this becomes `_api_data_name`)
   - **Properties**: Each property listed corresponds to a cell accessor. Look for
     patterns like `<PropertyName>Cell` (e.g. `RadiusCell`, `ConicCell`,
     `MaxApertureCell`)
   - **Property data types**: Determine whether each property is a `double`, `int`,
     `string`, or an enum from the return type in the documentation
   - **Inherited properties**: Note which properties come from the base `IObject`
     interface (these are already handled by the base `NscObject` class)

4. **If scraping fails entirely** (site unreachable), fall back to:
   - Ask the user for the interface name and property list
   - Infer the interface name from the `NscObjectType` enum name using the convention
     `IObject<EnumName>` (e.g. `NscObjectType.AsphericSurface` → `IObjectAsphericSurface`)
   - Check existing wrapped NSC objects for naming pattern confirmation

#### Mapping Scraped Properties to Code

Once you have the property list, map each to the wrapping constructs:

| ZOS-API Pattern | Maps To | Cell Path |
|----------------|---------|-----------|
| `<Name>Cell` property returning `IEditorCell` (double) | Quantity or dimensionless parameter | `"TheData.<Name>Cell"` |
| `<Name>Cell` property returning `IEditorCell` (int) | Integer parameter | `"TheData.<Name>Cell"` |
| `<Name>` property returning an enum | Direct property (not via `_param_metadata`) | `self.TheData.<Name>` getter/setter |
| `<Name>Cell` property returning `IEditorCell` (string) | String parameter | `"TheData.<Name>Cell"` |
| `NumberOf<X>` property (int, non-cell) | Controls dynamic param count | Special handling |

**Property naming convention**: Convert ZOS-API PascalCase to snake_case for Python
field names (e.g. `MaxAperture` → `max_aper` or a more Pythonic domain-specific
name). Use domain-appropriate names over literal translations where it improves
clarity.

---

### Step 1: Determine Object Category and Base Class

Before creating anything, decide which category the new NSC object falls into.
This determines the base class and affects inheritance of common parameters.

| If the object is a... | Inherit from | Common params inherited |
|-----------------------|-------------|------------------------|
| Standard optical component | `NscObject` | x, y, z, tx, ty, tz, material |
| Detector | `DetectorObject` | Above + pixel counts, data extraction |
| Source | `SourceObject` | x, y, z, tx, ty, tz (no material) + num rays, power, wave number |
| Plane geometry | `NscObject` | x, y, z, tx, ty, tz, material |
| Stop/aperture | `NscObject` | x, y, z, tx, ty, tz, material (default `"ABSORB"`) |

**For detectors**: Check if the detector is rectangular or polar in nature.
If rectangular, consider inheriting from `BaseDetectorRectangleObject` (in
`nsc_objects/detectors/rectangle.py`) which provides 14 shared parameters for
rectangular detectors (dimensions, angles, polarization, mirroring).

---

### Step 2: Identify Reusable Parameter Classes

Check whether existing `Parameter` subclasses already cover the properties of the
new object type.

**Existing parameter classes** (in `src/ansys/zemax/opticstudio/parameter/`):

| Module | Classes | Typical Use |
|--------|---------|-------------|
| `radius.py` | `NscRadiusOfCurvParameter`, `NscCurvatureAuxParameter`, `ConicParameter` | NSC radius, curvature, conic constant |
| `thickness.py` | `ThicknessParameter` | Thickness |
| `material.py` | `MaterialParameter` | Material string |
| `sdia.py` | `ClearSDIAParameter`, `MechSDIAParameter`, `MinApertureParameter`, `MaxApertureParameter`, `HalfWidthParameter`, `MinHalfWidthParameter`, `MaxHalfWidthParameter`, `ClearHalfWidthParameter`, `MechHalfWidthParameter`, `RadialSizeParameter` | Apertures, half-widths, radial sizes |
| `coord.py` | `PositionParameter`, `TiltParameter` | Position (x,y,z) and tilts (tx,ty,tz) |
| `sources.py` | `NumRaysParameter`, `PowerParameter`, `WavenumberParameter`, `ConeAngleParameter`, `CosineExponentParameter`, `GaussDistributionParameter`, `SourceDistanceParameter` | Source-specific params |
| `detectors.py` | `NumPixelsParameter`, `MinTransverseAngleParameter`, `MaxTransverseAngleParameter` | Detector-specific params |
| `diffraction.py` | `GratingFrequencyParameter`, `DiffractionOrderParameter` | Diffraction grating properties |
| `asphere_coeff.py` | `SurfaceRadialPowerCoeffParameter`, `NormalizationRadiusParameter`, `NumPolynomialTermsParameter` | Aspheric coefficients |

**Base classes for new parameters** (in `parameter/base.py`):

| Base Class | Use For |
|------------|---------|
| `LensQuantityParameter` | Values in lens units (mm typically) |
| `QuantityParameter` | Values with a specific unit |
| `DimensionlessFloatParameter` | Unitless float values |
| `IntegerParameter` | Integer values |
| `StringParameter` | String values |

If a property matches an existing parameter class semantically and in terms of
units/behavior, re-use it. Otherwise, create a new parameter subclass (see Step 3).

---

### Step 3: Create New Parameter Subclasses (If Needed)

If the object has properties with no matching existing parameter class, create new
ones. Place them in the most appropriate module under
`src/ansys/zemax/opticstudio/parameter/`, or create a new module if the parameter
is domain-specific.

**Pattern to follow** (example: a simple quantity parameter):

```python
"""<Domain>-related parameters."""

from pint.facets.plain import PlainQuantity

from .. import Unit
from .base import QuantityParameter
from .solvers.base import CommonParameterSolver


class MyNewParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A <description> type parameter."""

    _name = "Human-Readable Name"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("<unit>"), *args, **kwargs)
```

**For integer parameters:**

```python
from .base import IntegerParameter
from .solvers.base import CommonParameterSolver


class MyIntParam(IntegerParameter[CommonParameterSolver[int]]):
    """A <description> type parameter."""

    _name = "Human-Readable Name"

    _solver_class_type = CommonParameterSolver[int]
```

**For axis-variant parameters** (like `half_width_x` / `half_width_y`), accept an
`axis` kwarg and append it to `_name_suffix`. See `parameter/sdia.py` for the
`HalfWidthParameter` pattern.

**For parameters with custom validators**, pass `vmin`/`vmax` or a `_BoundsValidator`
to the base class. See `nsc_objects/detectors/polar.py` for an example with angular
pixel count validation.

---

### Step 4: Create the NscObjectData Subclass

Create a new file under the appropriate subdirectory of
`src/ansys/zemax/opticstudio/nsc_objects/`, or add to an existing module if the
object is closely related to one already there.

**File placement:**

| Object Category | Place in |
|----------------|----------|
| Standard optical | `nsc_objects/standard.py` or new file in `nsc_objects/` |
| Plane geometry | `nsc_objects/plane_geometries.py` or new file |
| Stop | `nsc_objects/stops.py` or new file |
| Detector | `nsc_objects/detectors/` (new file) |
| Source | `nsc_objects/sources/` (new file) |

Follow this template for a **standard/geometry object**:

```python
"""<Object type name> NSC object types and associated logic."""

from dataclasses import dataclass

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.base import _ParameterInfo
# Import relevant parameter classes
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import lens_quantity, to_quantity
from .nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class MyNewObjectData(NscObjectData):
    """Data associated with a <object type> NSC object."""

    # Object-specific fields with defaults
    my_param: RealQuantityTy = Quantity(0.0, "mm")

    # Link to the NscObjectType enum
    _obj_type = NscObjectType.MyType

    # Optional: exclude irrelevant inherited fields from auto-str
    _exclude_from_auto_str = ()

    # Optional: custom name formatting for data display
    _name_formatter = {
        **NscObjectData._name_formatter,
        "my_param": "My Parameter",
    }

    def __init__(
        self,
        # Include base params that are relevant
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        # Object-specific params
        my_param: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the <object type> NSC object data."""
        super().__init__(
            x=x, y=y, z=z,
            tx=tx, ty=ty, tz=tz,
            material=material,
        )
        object.__setattr__(self, "my_param", lens_quantity(my_param))
```

**For source objects**, inherit from `SourceObjectData` and include source base
params (`num_analysis_rays`, `num_layout_rays`, `power`, `wave_number`) instead of
`material`:

```python
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class MySourceObjectData(SourceObjectData):
    _obj_type = NscObjectType.MySourceType

    def __init__(
        self,
        x=0.0, y=0.0, z=0.0,
        tx=0.0, ty=0.0, tz=0.0,
        num_analysis_rays: int = 100000,
        num_layout_rays: int = 100,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        # Source-specific params
        my_param=0.0,
    ):
        super().__init__(
            x=x, y=y, z=z,
            tx=tx, ty=ty, tz=tz,
            num_analysis_rays=num_analysis_rays,
            num_layout_rays=num_layout_rays,
            power=power,
            wave_number=wave_number,
        )
        object.__setattr__(self, "my_param", lens_quantity(my_param))
```

**For detector objects**, inherit from `DetectorObjectData`.

**Key conventions:**

- Use `@dataclass(init=False, frozen=True)` — always provide a custom `__init__`.
- Use `object.__setattr__` for setting fields in `__init__` (required by `frozen=True`).
- Set `_obj_type` to the corresponding `NscObjectType` enum member.
- Use `_exclude_from_auto_str` to hide base-class fields that are irrelevant.
- Call `super().__init__()` passing through all relevant base-class parameters.
- For stop objects, set default `material="ABSORB"`.

---

### Step 5: Create the NSC Object Wrapper Class

In the same file as the data class, create the wrapper class:

```python
class MyNewObject(NscObject[MyNewObjectData]):
    """A <object type> NSC object."""

    data_class_type = MyNewObjectData

    _api_data_name = "IObjectMyType"  # ZOS-API interface name

    _param_metadata = {
        **NscObject._param_metadata,
        "my_param": _ParameterInfo(MyParamClass, "TheData.MyCellAccessor"),
    }

    @property
    def my_param(self) -> MyParamClass:
        """Description of the parameter."""
        return self._my_param

    @my_param.setter
    def my_param(self, value: ConvertableToRealScalarQuantityTy):
        self._my_param.value = value
```

**For source objects**, inherit from `SourceObject` and extend its
`_param_metadata`:

```python
class MySourceObject(SourceObject[MySourceObjectData]):
    data_class_type = MySourceObjectData
    _api_data_name = "IObjectMySourceType"

    _param_metadata = {
        **SourceObject._param_metadata,
        "my_param": _ParameterInfo(MyParamClass, "TheData.MyCellAccessor"),
    }
```

**For detector objects**, inherit from `DetectorObject` or
`BaseDetectorRectangleObject` and extend accordingly.

**Key conventions:**

- Generic type parameter: `NscObject[MyNewObjectData]` (or `SourceObject[...]`,
  `DetectorObject[...]`).
- Set `data_class_type` to the data class.
- Set `_api_data_name` to the ZOS-API interface name string
  (e.g. `"IObjectStandardSurface"`).
- Extend `_param_metadata` from the appropriate base class with object-specific entries.
- Each entry in `_param_metadata` maps a field name to a
  `_ParameterInfo(ParamClass, "CellPath")`.
  - Cell paths starting with `"TheData."` reference the object-specific data interface.
  - Cell paths without a prefix reference standard NCE row cells.
- For each field in the data class, expose a property that returns
  `self._<field_name>` (the parameter is auto-created from `_param_metadata` during
  `__init__`).
- The property getter return type should be the Parameter class type.
- The property setter delegates to `self._<field_name>.value = value`.

**For non-parameter properties** (like enum-valued properties), implement the
getter/setter directly using `self.TheData.<accessor>`.

**For auxiliary/reciprocal parameters** (like curvature as reciprocal of radius),
the auxiliary parameter points to the same cell path as the primary. See
`NscCurvatureAuxParameter` in `standard.py` — both `radius` and `curv` reference
`"TheData.RadiusCell"`.

---

### Step 6: Register in All Required Locations

This is the most critical step — missing any location will cause type-checking issues
or prevent the object from being instantiated correctly.

#### 6a. Object Mapper (`nsc_objects/_mapper.py`)

Add a new `case` to the `get_nsc_object_class()` match statement and import at the
top:

```python
from .mynewmodule import MyNewObject

# In get_nsc_object_class():
    case NscObjectType.MyType:
        return MyNewObject
```

This must be added **before** the `case _: return ProxyNscObject` fallback.

#### 6b. NSC Objects `__init__.py` (`nsc_objects/__init__.py`)

Export the new Data class and Object class:

```python
from .mynewmodule import MyNewObject, MyNewObjectData
```

For objects in subdirectories (detectors, sources), also ensure the subdirectory
`__init__.py` exports the new classes.

#### 6c. Typing Module (`typing.py`)

Export the object class for use in type hints:

```python
from .nsc_objects.standard import MyNewObject  # or .nsc_objects.detectors.<module> / .nsc_objects.sources.<module>
```

#### 6d. Object Type Overloads — `NscObject.infer_as()` (`nsc_objects/nscobj.py`)

Add a new `@overload` in the `infer_as()` overload block (before the `ProxyNscObject`
fallback overload):

```python
@overload
def infer_as(self, obj_type: Literal[NscObjectType.MyType, "MyType"]) -> "MyNewObject": ...
```

Also add a `TYPE_CHECKING` import for the new class at the top of the file.

#### 6e. Object Type Overloads — `NscObject.change_type()` (`nsc_objects/nscobj.py`)

Add a matching `@overload`:

```python
@overload
def change_type(self, new_type: Literal[NscObjectType.MyType, "MyType"]) -> "MyNewObject": ...
```

#### 6f. Object Type Overloads — `NscObject.temp_change_type()` (`nsc_objects/nscobj.py`)

Add a matching `@overload`:

```python
@overload
@contextmanager
def temp_change_type(self, new_type: Literal[NscObjectType.MyType, "MyType"]) -> Generator["MyNewObject", None, None]: ...
```

#### 6g. NscSystem Overloads — `NscSystem.append()` (`opsys/nsc.py`)

Add two new overloads for `append()` — one keyed on the `NscObjectType` enum, one on
the data class. These go in the existing overload block, before the `ProxyNscObject` /
generic fallback overloads:

```python
@overload
def append(self, obj_type: Literal[NscObjectType.MyType, "MyType"], *, data: None = ..., key: str | None = ..., **kwargs) -> "MyNewObject": ...

# In the data-keyed section:
@overload
def append(self, *, data: "MyNewObjectData", key: str | None = ..., **kwargs) -> "MyNewObject": ...
```

Also add `TYPE_CHECKING` imports for both the object class and data class.

#### 6h. NscSystem Overloads — `NscSystem.insert()` (`opsys/nsc.py`)

Same pattern as `append()`, but with `index: int` as the first parameter:

```python
@overload
def insert(self, index: int, obj_type: Literal[NscObjectType.MyType, "MyType"], *, data: None = ..., key: str | None = ..., **kwargs) -> "MyNewObject": ...

# In the data-keyed section:
@overload
def insert(self, index: int, *, data: "MyNewObjectData", key: str | None = ..., **kwargs) -> "MyNewObject": ...
```

#### 6i. NscSystem Overloads — `NscSystem.find_type()` (`opsys/nsc.py`)

Add a matching `@overload`:

```python
@overload
def find_type(self, obj_type: Literal[NscObjectType.MyType, "MyType"]) -> "MyNewObject": ...
```

#### 6j. NscSystem Overloads — `NscSystem.filter_type()` (`opsys/nsc.py`)

Add a matching `@overload`:

```python
@overload
def filter_type(self, obj_type: Literal[NscObjectType.MyType, "MyType"]) -> Generator["MyNewObject", None, None]: ...
```

#### 6k. Remove from Proxy Object Types Union (`enums/nscobjects.py`)

Remove `NscObjectType.MyType, "MyType"` from the `_Ty_ProxyNscObjectTypes` Literal
union. This ensures the new type no longer falls through to `ProxyNscObject`.

---

### Step 7: Verify Completeness

Run through this checklist to confirm nothing was missed:

- [ ] New object module file created (or existing one extended)
- [ ] `NscObjectData` subclass with `_obj_type`, fields, and custom `__init__`
- [ ] Object wrapper class with `data_class_type`, `_api_data_name`, `_param_metadata`
- [ ] Property getter/setter pairs for every field in the data class
- [ ] Correct base class used (`NscObject`, `SourceObject`, `DetectorObject`, etc.)
- [ ] Any new `Parameter` subclasses created and importable
- [ ] `nsc_objects/_mapper.py` — new case added to `get_nsc_object_class()`
- [ ] `nsc_objects/__init__.py` — data and object classes exported
- [ ] `typing.py` — object class exported
- [ ] `nsc_objects/nscobj.py` — overloads added for `infer_as`, `change_type`, `temp_change_type`
- [ ] `nsc_objects/nscobj.py` — `TYPE_CHECKING` import for the new object class added
- [ ] `opsys/nsc.py` — overloads added for `append` (enum + data variants)
- [ ] `opsys/nsc.py` — overloads added for `insert` (enum + data variants)
- [ ] `opsys/nsc.py` — overloads added for `find_type`
- [ ] `opsys/nsc.py` — overloads added for `filter_type`
- [ ] `opsys/nsc.py` — `TYPE_CHECKING` imports for new object and data classes added
- [ ] `enums/nscobjects.py` — removed from `_Ty_ProxyNscObjectTypes`
- [ ] No circular imports introduced (use `TYPE_CHECKING` for forward references)
- [ ] Test entries added to `test_nsc_object_type_objects` parametrize list in `tests/nsc/test_nsc_object_types.py`

---

### Step 8: Update Tests

The NSC object type test suite is in `tests/nsc/test_nsc_object_types.py`. Add entries
to the existing parametrized `test_nsc_object_type_objects` test to cover the new
object type. Two entries are needed — one for the `NscObjectType` enum and one for the
data class:

```python
@pytest.mark.parametrize(
    "type_info",
    (
        # ... existing entries ...
        (zmx.NscObjectType.MyType, zmx.typing.MyNewObject),
        (zmx.nsc_objects.MyNewObjectData, zmx.typing.MyNewObject),
    ),
)
def test_nsc_object_type_objects(default_nsc_sys, type_info):
```

This test automatically validates:
- The object is instantiated as the correct wrapper class
- `data_type` and `obj_type` match the expected enum
- All data class fields are accessible as parameters on the live object
- Disabled parameters return `NaN` / empty string and show `[DISABLED]`
- The object data string representation contains expected entries
- Stop objects verify `is_stop_object` and default `"ABSORB"` material
- Non-stop objects verify `not is_stop_object`

**If the object has custom behavior** beyond what the parametrized test covers
(e.g. detector data extraction, dual-surface properties like `StandardLensObject`,
geometric computations), add a dedicated test function in the same file or in a new
test file under `tests/nsc/`.

---

## Differences from Surface Wrapping

Key differences between NSC object and sequential surface wrapping:

| Aspect | Surfaces | NSC Objects |
|--------|----------|-------------|
| Base data class | `SurfaceData` | `NscObjectData` |
| Base wrapper class | `Surface` | `NscObject` (or `SourceObject`, `DetectorObject`) |
| Editor | LDE (Lens Data Editor) | NCE (Non-sequential Component Editor) |
| Type enum | `SurfaceType` | `NscObjectType` |
| API interface prefix | `ISurface<Name>` | `IObject<Name>` |
| API data name field | `_api_data_name` | `_api_data_name` (same) |
| Type field | `_surf_type` | `_obj_type` |
| System class | `SeqSystem` (`opsys/seq.py`) | `NscSystem` (`opsys/nsc.py`) |
| System methods | `append`, `insert`, `find_type`, `filter_type` | `append`, `insert`, `find_type`, `filter_type` |
| Proxy type union | `_Ty_ProxySurfaceTypes` | `_Ty_ProxyNscObjectTypes` |
| Common base params | radius, thickness, material, coating, sdia, tce, conic | x, y, z, tx, ty, tz, material |
| Sag methods | `sag()`, `sag_mask()` | Not applicable |
| Category hierarchy | Flat (all inherit `Surface`) | Layered (`NscObject` → `SourceObject`, `DetectorObject`) |

---

## Reference Files

When implementing, refer to these concrete examples for each pattern:

| Pattern | Example File | Notes |
|---------|-------------|-------|
| Simple object (geometry) | `nsc_objects/plane_geometries.py` → `EllipseObject` | Minimal with half-widths |
| Object with radius/conic | `nsc_objects/standard.py` → `StandardSurfaceObject` | Standard surface params, auxiliary curvature |
| Dual-surface object | `nsc_objects/standard.py` → `StandardLensObject` | Front/back params, multiple auxiliary parameters |
| Stop object | `nsc_objects/stops.py` → `StopEllipticalObject` | Default `"ABSORB"` material, axis-specific SDIAs |
| Null object | `nsc_objects/nullobj.py` → `NullObject` | Minimal placeholder |
| Source (simple) | `nsc_objects/sources/point.py` → `SourcePointObject` | Single extra param (cone angle) |
| Source (complex) | `nsc_objects/sources/ellipse.py` → `SourceEllipseObject` | Many distribution params |
| Source (volume) | `nsc_objects/sources/volume.py` → `SourceVolumeEllipseObject` | 3D extent half-widths |
| Detector (rectangle) | `nsc_objects/detectors/rectangle.py` → `DetectorRectangleObject` | Full rectangular detector with extraction |
| Detector (color) | `nsc_objects/detectors/rectangle.py` → `DetectorColorObject` | Extends rectangle with color data extraction |
| Detector (polar) | `nsc_objects/detectors/polar.py` → `DetectorPolarObject` | Custom validators, angular/radial pixels |
| Geometry with vertices | `nsc_objects/plane_geometries.py` → `TriangleObject` | `number` kwarg in metadata for vertex distinction |
| Custom Parameter (quantity) | `parameter/sources.py` → `PowerParameter` | Unit-based quantity parameter |
| Custom Parameter (integer) | `parameter/sources.py` → `NumRaysParameter` | Integer param with `rays_type` kwarg |
| Custom Parameter (axis) | `parameter/sdia.py` → `HalfWidthParameter` | Axis-aware parameter |
| Custom Parameter (validated) | `parameter/detectors.py` → `NumPixelsParameter` | Axis-specific pixel count |
| Overload registration | `opsys/nsc.py` | `append`, `find_type`, `filter_type` overloads |
| Mapper registration | `nsc_objects/_mapper.py` | `get_nsc_object_class()` |
| Proxy type union | `enums/nscobjects.py` | `_Ty_ProxyNscObjectTypes` |
