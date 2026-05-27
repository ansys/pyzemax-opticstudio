---
name: surface-wrapping
description: 'Wrap a new sequential Surface type using the existing Surface class architecture. Use when: adding a new surface type wrapper, creating a SurfaceData subclass, registering surface type overloads, creating Parameter subclasses for surface properties.'
argument-hint: 'Name and properties of the sequential surface type to wrap (e.g. "Zernike Standard Sag with coefficients and extrapolation mode")'
---

# Wrapping a New Sequential Surface Type

This skill guides you through the complete workflow for wrapping a new sequential
surface type in the pyzemax-opticstudio codebase. It covers creating the data class,
the surface wrapper class, any new parameter classes needed, and registering the
surface in all required overload and mapper locations.

## When to Use

- Adding first-class support for a ZOS-API sequential surface type that currently
  falls back to `ProxySurface`
- The target surface type exists in the `SurfaceType` enum in
  `src/ansys/zemax/opticstudio/enums/surfaces.py`

## Prerequisites

Before starting, you need:

1. **The ZOS-API surface type name** (as it appears in the `SurfaceType` enum, e.g.
   `SurfaceType.ZernikeStandardSag`)

The remaining information (interface name, properties, cell accessors) should be
obtained automatically via Step 0 below.

## Procedure

Follow these steps in order. Each step references existing code patterns to follow.

---

### Step 0: Scrape the ZOS-API Surface Interface Definition

Before writing any code, fetch the ZOS-API documentation for the target surface's
interface to discover its properties, cell accessors, and data types. This enables
automated generation of the wrapper classes.

#### URL Construction

The ZOS-API reference docs live at:

```
https://developer.ansys.com/docs/zemax-opticstudio-zos-api-2026-r1/reference/
```

The ISurface subpage URL follows this pattern — the interface name
`ZOSAPI.Editors.LDE.ISurface<PascalCaseName>` maps to a URL slug of the form:

```
interface_z_o_s_a_p_i_1_1_editors_1_1_l_d_e_1_1_i_surface_<snake_case_name>.md
```

**Conversion rules** for the slug suffix (`<snake_case_name>`):
- Split the PascalCase surface type name into words at uppercase boundaries
- Lowercase everything and join with underscores
- Examples:
  - `DiffractionGrating` → `diffraction_grating`
  - `ZernikeStandardSag` → `zernike_standard_sag`
  - `EvenAspheric` → `even_aspheric`
  - `CoordinateBreak` → `coordinate_break`
  - `ParaxialXY` → `paraxial_x_y`

The **main ISurface page** (listing all surface interface links) is:

```
https://developer.ansys.com/docs/zemax-opticstudio-zos-api-2026-r1/reference/interface_z_o_s_a_p_i_1_1_editors_1_1_l_d_e_1_1_i_surface.md
```

#### Scraping Procedure

1. **Fetch the specific surface interface page** using the constructed URL. Use the
   `fetch_webpage` tool with a query like `"properties cells <SurfaceTypeName>"`.

2. **If the specific page fails** (403, 404, etc.), try fetching the main ISurface
   page instead and look for a link to the target interface.

3. **Extract from the page content:**
   - **Interface name**: Confirm the exact `ISurface<Name>` string (this becomes `_api_data_name`)
   - **Properties**: Each property listed corresponds to a cell accessor. Look for
     patterns like `<PropertyName>Cell` (e.g. `LinesPerMicroMeterCell`,
     `DiffractionOrderCell`, `ExtrapolateCell`)
   - **Property data types**: Determine whether each property is a `double`, `int`,
     `string`, or an enum from the return type in the documentation
   - **Inherited properties**: Note which properties come from the base `ISurface`
     interface (these are already handled by the base `Surface` class)

4. **If scraping fails entirely** (site unreachable), fall back to:
   - Ask the user for the interface name and property list
   - Infer the interface name from the `SurfaceType` enum name using the convention
     `ISurface<EnumName>` (e.g. `SurfaceType.ZernikeStandardSag` → `ISurfaceZernikeStandardSag`)
   - Check existing wrapped surfaces for naming pattern confirmation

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
field names (e.g. `LinesPerMicroMeter` → `lines_per_micrometer` or a more Pythonic
domain-specific name like `frequency`). Use domain-appropriate names over literal
translations where it improves clarity.

---

### Step 1: Identify Reusable Parameter Classes

Before creating anything, check whether existing `Parameter` subclasses already
cover the properties of the new surface type.

**Existing parameter classes** (in `src/ansys/zemax/opticstudio/parameter/`):

| Module | Classes | Typical Use |
|--------|---------|-------------|
| `radius.py` | `SeqRadiusOfCurvParameter`, `SeqCurvatureAuxParameter`, `ConicParameter`, `OpticalPowerParameter` | Radius, curvature, conic constant, optical power |
| `thickness.py` | `ThicknessParameter`, `FocalLengthParameter` | Thickness, focal length |
| `material.py` | `MaterialParameter` | Material string |
| `coating.py` | `CoatingParameter` | Coating string |
| `sdia.py` | `ClearSDIAParameter`, `MechSDIAParameter`, `ChipZoneParameter` | Semi-diameters |
| `tce.py` | `TCEParameter` | Thermal coefficient of expansion |
| `coord.py` | `DecenterParameter`, `TiltParameter` | Decenters and tilts |
| `diffraction.py` | `GratingFrequencyParameter`, `GratingSpacingAuxParameter`, `DiffractionOrderParameter` | Diffraction grating properties |
| `asphere_coeff.py` | `SurfaceRadialPowerCoeffParameter`, `NormalizedSurfaceRadialPowerCoeffParameter`, `NormalizationRadiusParameter`, `NumPolynomialTermsParameter` | Aspheric coefficients |

**Base classes for new parameters** (in `parameter/base.py`):

| Base Class | Use For |
|------------|---------|
| `LensQuantityParameter` | Values in lens units (mm typically) |
| `QuantityParameter` | Values with a specific unit |
| `DimensionlessFloatParameter` | Unitless float values |
| `IntegerParameter` | Integer values |
| `StringParameter` | String values |

If a property matches an existing parameter class semantically and in terms of
units/behavior, re-use it. Otherwise, create a new parameter subclass (see Step 2).

---

### Step 2: Create New Parameter Subclasses (If Needed)

If the surface has properties with no matching existing parameter class, create new
ones. Place them in the most appropriate module under `src/ansys/zemax/opticstudio/parameter/`,
or create a new module if the parameter is domain-specific.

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

**For auxiliary/reciprocal parameters** (like curvature ↔ radius, or spacing ↔ frequency),
see `parameter/diffraction.py` for the `GratingSpacingAuxParameter` pattern: override
`_default_converter` and `_default_validator`, and set `_linked_name` to the primary
parameter's `_name`.

**For parameters with axis variants** (like `radius_x`/`radius_y`), accept an `axis`
kwarg and append it to `_name_suffix`. See `parameter/radius.py` for the pattern.

---

### Step 3: Create the SurfaceData Subclass

Create a new file under `src/ansys/zemax/opticstudio/surfaces/` (e.g. `zernike.py`),
or add to an existing module if the surface is closely related to one already there.

Follow this template:

```python
"""<Surface type name> surface types and associated logic."""

from dataclasses import dataclass
import math

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
# Import relevant parameter classes
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class MyNewSurfaceData(SurfaceData):
    """Data associated with a <surface type> surface."""

    # Surface-specific fields with defaults
    my_param: RealQuantityTy = Quantity(0.0, "mm")

    # Link to the SurfaceType enum
    _surf_type = SurfaceType.MyType

    # Optional: exclude irrelevant inherited fields from auto-str
    _exclude_from_auto_str = ("chip_zone", "mech_sdia")

    # Optional: custom name formatting for data display
    _name_formatter = {
        **SurfaceData._name_formatter,
        "my_param": "My Parameter",
    }

    def __init__(
        self,
        # Include base params that are relevant
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        conic: RealValueOrQuantityTy = 0.0,
        # Surface-specific params
        my_param: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the <surface type> surface data."""
        super().__init__(
            radius=radius,
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
            tce=tce,
            conic=conic,
        )
        object.__setattr__(self, "my_param", lens_quantity(my_param))
```

**Key conventions:**

- Use `@dataclass(init=False, frozen=True)` — always provide a custom `__init__`.
- Use `object.__setattr__` for setting fields in `__init__` (required by `frozen=True`).
- Set `_surf_type` to the corresponding `SurfaceType` enum member.
- Use `_exclude_from_auto_str` to hide base-class fields that are irrelevant
  (e.g. `"chip_zone"`, `"mech_sdia"`, `"radius"`, `"conic"` for a coordinate break).
- Call `super().__init__()` passing through all relevant base-class parameters.

---

### Step 4: Create the Surface Wrapper Class

In the same file as the data class, create the wrapper class:

```python
class MyNewSurface(Surface[MyNewSurfaceData]):
    """A <surface type> surface."""

    data_class_type = MyNewSurfaceData

    _api_data_name = "ISurfaceMyType"  # ZOS-API interface name

    _param_metadata = {
        **Surface._param_metadata,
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

**Key conventions:**

- Generic type parameter: `Surface[MyNewSurfaceData]`.
- Set `data_class_type` to the data class.
- Set `_api_data_name` to the ZOS-API interface name string (e.g. `"ISurfaceDiffractionGrating"`).
- Extend `_param_metadata` from `Surface._param_metadata` with surface-specific entries.
- Each entry in `_param_metadata` maps a field name to a `_ParameterInfo(ParamClass, "CellPath")`.
  - Cell paths starting with `"TheData."` reference the surface-specific data interface.
  - Cell paths without a prefix reference standard `TheRow` cells.
- For each field in the data class, expose a property that returns `self._<field_name>`
  (the parameter is auto-created from `_param_metadata` during `__init__`).
- The property getter return type should be the Parameter class type.
- The property setter delegates to `self._<field_name>.value = value`.

**For non-parameter properties** (like `CoordinateBreak.order` which maps to an enum
rather than a cell), implement the getter/setter directly using `self.TheData.<accessor>`.

**For `sag()` and `sag_mask()` methods**, implement these if the sag equation for the
surface type is known. Follow patterns in `standard.py` or `grating.py`. If the
standard sag equation applies, delegate to `self._std_sag(x, y)` and
`self._std_sag_mask(nx, ny)`.

---

### Step 5: Register in All Required Locations

This is the most critical step — missing any location will cause type-checking issues
or prevent the surface from being instantiated correctly.

#### 5a. Surface Mapper (`surfaces/_mapper.py`)

Add a new `case` to the `get_surface_class()` match statement and import at the top:

```python
from .mynewmodule import MyNewSurface

# In get_surface_class():
    case SurfaceType.MyType:
        return MyNewSurface
```

This must be added **before** the `case _: return ProxySurface` fallback.

#### 5b. Surfaces `__init__.py` (`surfaces/__init__.py`)

Export the new Data class and Surface class:

```python
from .mynewmodule import MyNewSurface, MyNewSurfaceData
```

#### 5c. Typing Module (`typing.py`)

Export the surface class for use in type hints:

```python
from .surfaces.mynewmodule import MyNewSurface
```

#### 5d. Surface Type Overloads — `Surface.infer_as()` (`surfaces/surface.py`)

Add a new `@overload` in the `infer_as()` overload block (before the `ProxySurface`
fallback overload):

```python
@overload
def infer_as(self, surf_type: Literal[SurfaceType.MyType, "MyType"]) -> "MyNewSurface": ...
```

Also add a `TYPE_CHECKING` import for the new class at the top of the file.

#### 5e. Surface Type Overloads — `Surface.change_type()` (`surfaces/surface.py`)

Add a matching `@overload`:

```python
@overload
def change_type(self, new_type: Literal[SurfaceType.MyType, "MyType"]) -> "MyNewSurface": ...
```

#### 5f. Surface Type Overloads — `Surface.temp_change_type()` (`surfaces/surface.py`)

Add a matching `@overload`:

```python
@overload
@contextmanager
def temp_change_type(self, new_type: Literal[SurfaceType.MyType, "MyType"]) -> Generator["MyNewSurface", None, None]: ...
```

#### 5g. SeqSystem Overloads — `SeqSystem.append()` (`opsys/seq.py`)

Add two new overloads for `append()` — one keyed on the `SurfaceType` enum, one on the
data class. These go in the existing `# fmt: off` block, before the `ProxySurface` /
generic fallback overloads:

```python
@overload
def append(self, surf_type: Literal[SurfaceType.MyType, "MyType"], *, data: None = ..., key: str | None = ..., **kwargs) -> "MyNewSurface": ...

# In the data-keyed section:
@overload
def append(self, *, data: "MyNewSurfaceData", key: str | None = ..., **kwargs) -> "MyNewSurface": ...
```

Also add `TYPE_CHECKING` imports for both the surface class and data class.

#### 5h. SeqSystem Overloads — `SeqSystem.insert()` (`opsys/seq.py`)

Same pattern as `append()`, but with `index: int` as the first parameter:

```python
@overload
def insert(self, index: int, surf_type: Literal[SurfaceType.MyType, "MyType"], *, data: None = ..., key: str | None = ..., **kwargs) -> "MyNewSurface": ...

# In the data-keyed section:
@overload
def insert(self, index: int, *, data: "MyNewSurfaceData", key: str | None = ..., **kwargs) -> "MyNewSurface": ...
```

#### 5i. SeqSystem Overloads — `SeqSystem.find_type()` (`opsys/seq.py`)

Add a matching `@overload`:

```python
@overload
def find_type(self, surf_type: Literal[SurfaceType.MyType, "MyType"]) -> "MyNewSurface": ...
```

#### 5j. SeqSystem Overloads — `SeqSystem.filter_type()` (`opsys/seq.py`)

Add a matching `@overload`:

```python
@overload
def filter_type(self, surf_type: Literal[SurfaceType.MyType, "MyType"]) -> Generator["MyNewSurface", None, None]: ...
```

#### 5k. Remove from Proxy Surface Types Union (`enums/surfaces.py`)

Remove `SurfaceType.MyType, "MyType"` from the `_Ty_ProxySurfaceTypes` Literal union.
This ensures the new type no longer falls through to `ProxySurface`.

---

### Step 6: Verify Completeness

Run through this checklist to confirm nothing was missed:

- [ ] New surface module file created (or existing one extended)
- [ ] `SurfaceData` subclass with `_surf_type`, fields, and custom `__init__`
- [ ] `Surface` subclass with `data_class_type`, `_api_data_name`, `_param_metadata`
- [ ] Property getter/setter pairs for every field in the data class
- [ ] Any new `Parameter` subclasses created and importable
- [ ] `surfaces/_mapper.py` — new case added to `get_surface_class()`
- [ ] `surfaces/__init__.py` — data and surface classes exported
- [ ] `typing.py` — surface class exported
- [ ] `surfaces/surface.py` — overloads added for `infer_as`, `change_type`, `temp_change_type`
- [ ] `surfaces/surface.py` — `TYPE_CHECKING` import for the new surface class added
- [ ] `opsys/seq.py` — overloads added for both `append` and `insert` (enum + data variants)
- [ ] `opsys/seq.py` — overloads added for `find_type`
- [ ] `opsys/seq.py` — overloads added for `filter_type`
- [ ] `opsys/seq.py` — `TYPE_CHECKING` imports for new surface and data classes added
- [ ] `enums/surfaces.py` — removed from `_Ty_ProxySurfaceTypes`
- [ ] No circular imports introduced (use `TYPE_CHECKING` for forward references)
- [ ] Test entries added to `test_surface_type_objects` parametrize list in `tests/seq/test_surface_types.py`

---

### Step 7: Update Tests

The surface type test suite is in `tests/seq/test_surface_types.py`. Add entries to
the existing parametrized `test_surface_type_objects` test to cover the new surface
type. Two entries are needed — one for the `SurfaceType` enum and one for the data
class:

```python
@pytest.mark.parametrize(
    "type_info",
    (
        # ... existing entries ...
        (zmx.SurfaceType.MyType, zmx.typing.MyNewSurface),
        (zmx.surfaces.MyNewSurfaceData, zmx.typing.MyNewSurface),
    ),
)
def test_surface_type_objects(default_seq_sys, type_info, tmp_path):
    ...
```

This test automatically validates:
- The surface is instantiated as the correct wrapper class
- `data_type` and `surf_type` match the expected enum
- All data class fields are accessible as parameters on the live surface
- Disabled parameters return `NaN` / empty string and show `[DISABLED]`
- The surface data string representation contains expected entries
- Sag plotting via PyVista works (for surfaces with a clear semi-diameter)

**If the surface has custom behavior** beyond what the parametrized test covers
(e.g. coefficient manipulation, enum properties, mode switching), add a dedicated
test function in the same file or in a new test file under `tests/seq/`.

---

## Reference Files

When implementing, refer to these concrete examples for each pattern:

| Pattern | Example File | Notes |
|---------|-------------|-------|
| Simple surface (just base params) | `surfaces/standard.py` → `Standard` | Minimal surface with sag |
| Surface with custom params | `surfaces/grating.py` → `DiffractionGratingSurface` | Custom parameter classes, auxiliary param |
| Surface with excluded base params | `surfaces/coordbrk.py` → `CoordinateBreak` | Heavy `_exclude_from_auto_str`, non-param property |
| Surface with axis-split params | `surfaces/standard.py` → `BiconicSurface` | `radius_x`/`radius_y` via `axis` kwarg |
| Surface with coefficient arrays | `surfaces/asphere.py` → `EvenAsphere` | Dynamic param count, array coefficients |
| Custom Parameter (quantity) | `parameter/diffraction.py` → `GratingFrequencyParameter` | Unit-based quantity parameter |
| Custom Parameter (integer) | `parameter/diffraction.py` → `DiffractionOrderParameter` | Integer parameter |
| Custom Parameter (auxiliary) | `parameter/diffraction.py` → `GratingSpacingAuxParameter` | Reciprocal/linked parameter |
| Custom Parameter (with axis) | `parameter/radius.py` → `RadiusOfCurvParameter` | Axis-aware parameter |
| Overload registration | `opsys/seq.py` lines 571–627 | `append` overloads |
| Mapper registration | `surfaces/_mapper.py` | `get_surface_class()` |
| Proxy type union | `enums/surfaces.py` | `_Ty_ProxySurfaceTypes` |
