---
name: analysis-wrapping
description: 'Wrap a new analysis and its results using the existing Analysis and analysis-output framework. Use when: adding first-class support for a ZOS-API analysis, mapping IAS_ settings into _setting_metadata, creating dedicated analysis result output classes, and registering typed open/run analysis helpers.'
argument-hint: 'Analysis type to wrap and any known settings or result shape (e.g. "RMS Field Map with sampling, field density, and grid output")'
---

# Wrapping a New Analysis and Its Results

This skill guides you through adding first-class support for a ZOS-API analysis in
the pyzemax-opticstudio codebase. It covers discovering the underlying settings
interface, probing the raw result shape, creating or extending the analysis wrapper,
creating a dedicated results output class for the analysis, registering the
analysis in all required dispatch locations, and updating the tests.

## When to Use

- Adding first-class support for a `zmx.AnalysisType.*` entry that currently falls
  back to the base `Analysis` class
- Promoting an analysis that currently only uses generic CFG-backed settings into a
  dedicated wrapper with typed settings and a tailored result object
- Replacing the temporary generic output fallback with a permanent specialized
  output class deriving from `AnalysisOutput`

## Prerequisites

Before starting, you need:

1. The target `AnalysisType` enum member from
   `src/ansys/zemax/opticstudio/enums/analyses.py`
2. Whether the analysis is sequential-only, non-sequential-only, or available in
   both modes
3. A representative optical system or example file if live probing will be needed

The remaining information should be obtained automatically via the steps below.

## Architecture Overview

These files control analysis wrapping in this repository:

| Concern | Primary file(s) | Notes |
|--------|------------------|-------|
| Base analysis wrapper | `src/ansys/zemax/opticstudio/analyses/analysis.py` | Opens `New_Analysis_SettingsFirst`, binds a specific settings interface when one exists, and falls back to generic outputs otherwise |
| Settings plumbing | `src/ansys/zemax/opticstudio/task.py` | `SettingsView` uses `_setting_metadata`; when no settings interface exists it writes settings through a temporary CFG file |
| Existing-handle mapping | `src/ansys/zemax/opticstudio/analyses/_mapper.py` | Controls wrapping of already-open ZOS analyses |
| Generic open/run specialization | `src/ansys/zemax/opticstudio/analyses/ops/base.py` | `Analyses.__specialized` controls whether `opsys.analyses.open/run(...)` redirect to a specialized wrapper |
| Typed sequential helpers | `src/ansys/zemax/opticstudio/analyses/ops/seq.py` | Adds public `open_*` and `run_*` helpers |
| Typed NSC helpers | `src/ansys/zemax/opticstudio/analyses/ops/nsc.py` | Adds public `open_*` and `run_*` helpers |
| Generic result classification | `src/ansys/zemax/opticstudio/results/outputs/analyses/generic.py` | Useful for probing raw result shape and borrowing container patterns, but not as the final public output type of a wrapped analysis |
| Public output typing | `src/ansys/zemax/opticstudio/typing.py` | Export dedicated output classes when they become part of the public typing surface |

Two repo-specific rules matter here:

1. Generic `open()` / `run()` dispatch is controlled by `analyses/ops/base.py`, not
   by `analyses/_mapper.py`.
2. Analyses without a specific ZOS settings interface can still be wrapped, because
   `task.py` already supports CFG-backed settings via `ModifySettings()` and
   `LoadFrom()`.

## Procedure

Follow these steps in order.

---

### Step 0: Pick the Nearest Existing Family Example

Before writing code, choose the closest existing analysis family and use that as the
main structural template.

| Analysis family | Wrapper file | Output file | Typical traits |
|----------------|--------------|-------------|----------------|
| Aberration fans | `analyses/fans.py` | `results/outputs/analyses/fans.py` | Shared settings helpers, custom parsed series output |
| Field curvature | `analyses/fieldcur.py` | `results/outputs/analyses/fieldcur.py` | Typed settings, custom metadata, custom result parsing |
| MTF | `analyses/mtf.py` | `results/outputs/analyses/mtf.py` | Large typed settings surface, custom output hierarchy |
| PSF | `analyses/psf.py` | `results/outputs/analyses/psf.py` | Grid outputs, optional custom text parsing |
| Surface analyses | `analyses/surface.py` | `results/outputs/analyses/surface.py` | Large setting surfaces, cross-section variants |
| Wavefront map | `analyses/wavefront.py` | `results/outputs/analyses/wavefront.py` | Grid-heavy results with metadata |
| Minimal specialized wrapper | `analyses/longitudinal.py` | `results/outputs/analyses/longitudinal.py` | Very small wrapper with custom output |
| No settings interface fallback | `tests/seq/analyses/test_no_settings_interface_analyses.py` | Generic outputs only | CFG-backed settings, no dedicated interface |

Prefer extending an existing family module over creating a brand-new module when the
new analysis belongs beside a related one.

---

### Step 1: Discover the Underlying IAS Settings Interface via `fetch_webpage`

Before writing code, inspect the ZOS-API settings interface for the target analysis.
Do this automatically using the `fetch_webpage` tool.

Start from the base page:

```
https://developer.ansys.com/docs/zemax-opticstudio-zos-api-2026-r1/reference/interface_z_o_s_a_p_i_1_1_analysis_1_1_settings_1_1_i_a_s__.md#interface_z_o_s_a_p_i_1_1_analysis_1_1_settings_1_1_i_a_s__
```

#### Discovery procedure

1. Fetch the base `IAS_` page and search for `IAS_<AnalysisTypeName>`.
   Example query: `"IAS_FftPsf implementing interface link"`.

2. From that page, identify the specific derived interface link for the analysis.
   Do not assume the namespace in advance. Different analyses live under different
   families such as `Settings.Mtf`, `Settings.Psf`, `Settings.Wavefront`,
   `Settings.Surface`, `Settings.Aberrations`, or `Analysis.RayTracing`.

3. Fetch the specific derived interface page and extract:
   - The exact interface name, e.g. `IAS_FftPsf`
   - The public properties and methods exposed on that interface
   - Setting names that correspond to ZOS properties, enum values, booleans,
     sample-size fields, surfaces, fields, wavelengths, file paths, or numeric
     values
   - Whether the page exposes analysis-specific properties at all, or only the base
     `IAS_` methods such as `Load`, `LoadFrom`, `ModifySettings`, `Reset`, `Save`,
     `SaveTo`, and `Verify`

4. If the specific derived page is sparse or unavailable, keep the base `IAS_` page
   result and use the live probe in Step 2 to confirm the real behavior.

#### What to map from the page into code

| ZOS-API property shape | Typical Python mapping |
|------------------------|------------------------|
| `bool` property | `_SettingInfo("<COMName>")` directly |
| `double` or `int` property | `_SettingInfo("<COMName>")`, with validator/converter if units or bounds matter |
| Enum property | `_SettingInfo("<COMName>", validator=..., converter=...)` mapping Python-friendly strings to COM enum names |
| Surface / Field / Wavelength selector | Reuse the generic conversions already implemented by `SettingsView` |
| Sampling or sample-size enum | Local validator/converter pair returning the COM enum string such as `S_256x256` |
| File path / output file | `_SettingInfo("<COMName>")`, often with path normalization |

If the documentation only shows the base `IAS_` methods and no analysis-specific
properties, treat that as a strong signal that the analysis may need CFG-backed
settings rather than a true typed settings interface.

---

### Step 2: Probe the Live Analysis Through the Generic Interface

The documentation tells you what the API claims to expose. The live probe tells you
what the wrapper must actually support.

Where appropriate, automatically execute a short code snippet against the repo's
environment and a live OpticStudio session. Prefer the repository virtual
environment if running via terminal.

Use the generic analysis interface first, because it shows the baseline behavior that
the specialized wrapper must improve upon.

#### Settings probe snippet

```python
import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.launcher import get_zos

zos = get_zos()
opsys = zos.primary_system

with opsys.analyses.open(zmx.AnalysisType.MyAnalysis) as an:
    print(type(an).__name__)
    print(an.TheAnalysis.HasAnalysisSpecificSettings)
    print(type(an.TheSettings).__name__)
    print(an.settings_view.names)
```

Record:

- Whether `HasAnalysisSpecificSettings` is true
- The concrete settings type name reported by `type(an.TheSettings).__name__`
- Which setting names are visible via `settings_view.names`
- Whether reading an unset setting raises `AttributeError`, which is expected for
  CFG-backed analyses until values are written

#### Results probe snippet

Run the underlying analysis generically when it is safe to do so:

```python
import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.launcher import get_zos

zos = get_zos()
opsys = zos.primary_system

out = opsys.analyses.run(zmx.AnalysisType.MyAnalysis, **minimal_settings)
print(type(out).__name__)
print(out.analysis_type)
```

If you need to inspect the underlying `TheResults` object in more detail, keep the
analysis open while executing, because one-shot `opsys.analyses.run(...)` closes the
analysis after execution:

```python
with opsys.analyses.open(zmx.AnalysisType.MyAnalysis) as an:
    out = an.run(**minimal_settings)
    raw = out.TheResults
    print(raw.NumberOfDataSeries)
    print(raw.NumberOfDataGrids)
    print(raw.NumberOfDataScatterPoints)
    print(raw.NumberOfRayData)
    print(raw.NumberOfMessages)
```

Use this probe to determine:

- Whether the result is fundamentally series-based, grid-based, text-heavy, or a
  mixed structure
- Which existing generic containers or family-specific outputs provide the best
  implementation pattern for the new specialized output class
- Which metadata, parsed structures, and convenience accessors the dedicated output
  class should expose

If the analysis requires non-obvious mandatory settings, look at the nearest family
test file first and reuse the smallest working input pattern.

---

### Step 3: Choose the Smallest Correct Wrapping Strategy

Use the probe results to choose one of these branches.

#### Branch A: True settings interface

Create a dedicated `Analysis` subclass for typed settings and a dedicated output
class deriving from `AnalysisOutput`.

If the probe shows a clean single-series or single-grid result, the specialized
output class can reuse the same `DataSeries` and `DataGrid` container patterns used
by the generic outputs, but it must still be a distinct public output class for the
analysis.

#### Branch B: No true settings interface, but dedicated wrapping is still valuable

Create a dedicated `Analysis` subclass and a dedicated output class anyway.

Use this when:

- Aliased, typed public settings names
- Dedicated validation/conversion logic
- A permanent first-class output type is wanted instead of a temporary generic one
- Public `open_*` / `run_*` helpers so users do not need to call generic
  `open()` / `run()` directly

In this branch, rely on the CFG-backed fallback already implemented in `task.py`.

#### Branch C: Use generic outputs only as scaffolding during implementation

During development, it is fine to probe the analysis through `_make_generic_output()`
or to temporarily mirror `SingleSeriesOutput`, `MultiSeriesOutput`,
`SingleGridOutput`, or `MultiGridOutput` behavior while learning the raw result
shape.

However, once the analysis is considered wrapped, finish by creating a dedicated
output subclass for it. The generic output classes are only for analyses that have
not been wrapped yet.

---

### Step 4: Implement the Analysis Wrapper

Add the new class to the nearest analysis family module, or create a new module under
`src/ansys/zemax/opticstudio/analyses/` if no close family exists.

Use this template as the starting point:

```python
from .._setting_info import _SettingInfo
from ..enums.analyses import AnalysisType
from ..task import Task
from .analysis import Analysis


class MyAnalysis(Analysis[MyOutput]):
    """A <description> analysis."""

    _setting_metadata = {
        "my_setting": _SettingInfo("MySetting"),
    }

    _only_enabled_for = "seq"  # or "nsc"

    def __init__(self, opsys=None, **kwargs):
        super().__init__(AnalysisType.MyAnalysis, opsys, **kwargs)

    @property
    def my_setting(self):
        return self.settings_view.my_setting

    @my_setting.setter
    def my_setting(self, value):
        self.settings_view.my_setting = value
```

#### Conventions to follow

- Put Python-facing setting aliases in `_setting_metadata`
- Reuse shared validators/converters from `_setting_info.py` when possible
- For local enum or sampling translations, define private helper functions in the
  same module, following patterns in `analyses/nscsurf.py` and other family modules
- Expose property getter/setter pairs for all important public settings
- Set `_only_enabled_for` when the analysis is mode-specific

#### `settings()` and `temp_settings()`

For analyses with a meaningful public settings surface, add typed `settings()` and
`temp_settings()` methods following the nearest family example. This preserves:

- Better auto-complete
- Clear docstrings for the public API
- Stable keyword names used by tests and examples

Do not blindly copy every setting from the ZOS page. Only expose settings that are:

- Actually supported by the live interface
- Stable across the repo's supported versions
- Worth presenting as first-class Python API

#### `run()`

Choose one of these implementation styles:

1. Dedicated output with minimal custom logic:

```python
@Task._wraps_run
def run(self, name: str | None = None, *, show_progress: bool = False, **kwargs) -> MyOutput:
    TheResults, base_meta = self._base_run(show_progress=show_progress, **kwargs)
    meta = MyExecMetadata(**base_meta.asdict())
    return MyOutput(TheResults, meta, name=name)
```

2. Dedicated output with richer metadata:

```python
@Task._wraps_run
def run(self, name: str | None = None, *, show_progress: bool = False, **kwargs) -> MyOutput:
    TheResults, base_meta = self._base_run(show_progress=show_progress, **kwargs)
    meta = MyExecMetadata(**base_meta.asdict(), ...)
    return MyOutput(TheResults, meta, name=name)
```

In both cases, the final returned object should be the analysis-specific output
class, not a generic output specialization.

---

### Step 5: Implement a Dedicated Output Class for Every Wrapped Analysis

Add a result class under `src/ansys/zemax/opticstudio/results/outputs/analyses/` in
the nearest family file, or create a new one.

Every wrapped analysis should have its own output class deriving from
`AnalysisOutput`, even if the initial implementation is thin.

#### Generic output options are implementation references, not final API types

`_make_generic_output()` in `results/outputs/analyses/generic.py` already handles:

- `SingleSeriesOutput`
- `MultiSeriesOutput`
- `SingleGridOutput`
- `MultiGridOutput`
- Fallback `AnalysisOutput`

Use these as references for internal structure, parsing, and container reuse, but do
not expose them as the final output type of a wrapped analysis.

#### Minimum expectation for the dedicated output

At minimum, the specialized output class should:

- Derive from `AnalysisOutput`
- Accept `TheResults` and analysis-specific execution metadata
- Expose the primary parsed structure of the analysis using stable, named
  properties
- Provide a clear type identity for tests, typing, and user code

#### When the dedicated output should go beyond a thin wrapper

- You need extra metadata beyond `BaseExecMetadata`
- You need to parse multiple related series/grids into named containers
- You need domain-specific labels, units, plotting helpers, or convenience methods
- The raw ZOS results need text parsing or special handling not captured by the
  generic wrappers

#### Dedicated output pattern

Follow the family-specific output modules. Typical pieces are:

- An `ExecMetadata` dataclass derived from the base metadata pattern
- A concrete output class derived from `AnalysisOutput`
- Cached `DataSeries` / `DataGrid` containers or custom parsed data structures
- Domain-specific properties and plot helpers

If the output becomes part of the public typing surface, export it from
`src/ansys/zemax/opticstudio/typing.py`.

---

### Step 6: Register in All Required Locations

This is the critical step. Missing any of these can leave the new wrapper partially
reachable or only reachable through one code path.

#### 6a. Existing-handle mapper (`analyses/_mapper.py`)

Import the new analysis class and return it from `_get_analysis_cls_from_type()`.

This controls wrapping of analyses that already exist in ZOS.

#### 6b. Generic dispatch specialization (`analyses/ops/base.py`)

Add the analysis to `Analyses.__specialized`.

This is what makes generic calls such as:

```python
opsys.analyses.open(zmx.AnalysisType.MyAnalysis)
opsys.analyses.run(zmx.AnalysisType.MyAnalysis)
```

redirect to the specialized wrapper instead of staying on base `Analysis`.

#### 6c. Typed helper methods (`analyses/ops/seq.py` or `analyses/ops/nsc.py`)

Add:

- A static/class-level `open_<name>()`
- A static/class-level `run_<name>()`
- Matching instance methods on `SeqSystemAnalyses` or `NscSystemAnalyses`

Choose the file based on the analysis mode.

#### 6d. Public typing surface (`typing.py`)

If you added a dedicated output class that should be imported as part of the public
API, export it from `src/ansys/zemax/opticstudio/typing.py`.

#### 6e. Family module imports

If you created a new family output module or a new analysis module, make sure the
existing imports in the consuming modules point to it correctly.

---

### Step 7: Update Tests

Use the existing analysis test layout rather than inventing a new one.

#### Test locations

- Sequential analyses: `tests/seq/analyses/`
- NSC analyses: place new analysis tests alongside the relevant NSC test area, and
  add a dedicated analyses directory if one is introduced for that family later

#### Minimum validation to add

1. A family-specific execution test in the nearest analysis test file, or a new file
   if none exists yet
2. Assertion that the returned output type is the specialized analysis-specific
  output class
3. Shape/data sanity checks such as no `NaN`/`Inf`, expected series/grid counts, or
   expected parsed container sizes
4. Settings round-trip or alias tests when the wrapper introduces typed settings
5. Registration coverage by exercising the public `open_*` or `run_*` helper

#### Common shared tests to update

Check `tests/seq/analyses/test_common_ops.py` and add parametrized entries where the
new analysis fits existing common behaviors, especially:

- Export/import of settings JSON
- Output serialization
- Plot generation
- Metadata string formatting

#### If the analysis previously lived in the no-settings fallback tests

Update `tests/seq/analyses/test_no_settings_interface_analyses.py` accordingly.
That file explicitly notes that once a derived analysis/results class is added, its
tests should be adjusted.

---

### Step 8: Verify Completeness

Run through this checklist before considering the wrapper complete:

- [ ] Nearest family example chosen and followed
- [ ] Base `IAS_` page fetched with `fetch_webpage`
- [ ] Specific `IAS_<AnalysisName>` page fetched when available
- [ ] Live settings probe completed
- [ ] Live result probe completed using generic `opsys.analyses.run(...)` where safe
- [ ] Dedicated output design chosen, using generic outputs only as implementation reference material where helpful
- [ ] Analysis wrapper added or extended in the correct family module
- [ ] `_setting_metadata` added only for genuinely supported settings
- [ ] Public property accessors added for important settings
- [ ] `run()` returns the right output shape
- [ ] A dedicated output subclass exists for the analysis and is the final public return type from `run()`
- [ ] `analyses/_mapper.py` updated
- [ ] `analyses/ops/base.py` updated
- [ ] `analyses/ops/seq.py` or `analyses/ops/nsc.py` updated
- [ ] `typing.py` updated if a new public output class was introduced
- [ ] Family-specific tests added or updated
- [ ] `test_common_ops.py` reviewed for shared coverage updates
- [ ] `test_no_settings_interface_analyses.py` reviewed if this analysis used to live there

---

## Reference Files

Use these concrete files as patterns while implementing:

- Base analysis lifecycle: `src/ansys/zemax/opticstudio/analyses/analysis.py`
- Settings interface and CFG fallback behavior: `src/ansys/zemax/opticstudio/task.py`
- Generic dispatch registration: `src/ansys/zemax/opticstudio/analyses/ops/base.py`
- Existing-handle mapper: `src/ansys/zemax/opticstudio/analyses/_mapper.py`
- Minimal specialized wrapper: `src/ansys/zemax/opticstudio/analyses/longitudinal.py`
- Large typed settings example: `src/ansys/zemax/opticstudio/analyses/nscsurf.py`
- Generic output inference: `src/ansys/zemax/opticstudio/results/outputs/analyses/generic.py`
- Example no-settings fallback tests: `tests/seq/analyses/test_no_settings_interface_analyses.py`
- Shared analysis behavior tests: `tests/seq/analyses/test_common_ops.py`

## Notes

- Prefer the smallest wrapper that produces a coherent public API.
- Trust live behavior over documentation if the two disagree, but document the
  discrepancy in code comments or tests when it affects the wrapper.
- If the analysis only needs a better typed settings surface and the generic output
  looks close to correct, still create a dedicated output class and use the generic
  containers only as implementation material.
