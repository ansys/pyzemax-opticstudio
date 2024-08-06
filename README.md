# PyZOS (ansys-zos-com)

A prototype Python package wrapping the existing (COM-based) ZOS-API.

*Note: This is just a "stop-gap" package, as we will (almost inevitably) be implementing a new gRPC-based
API for OpticStudio eventually. Most other PyAnsys packages rely on gRPC interfaces to their underlying
products, so we should be consistent with that strategy and use the same technology when developing our
fully-fledged PyZOS package*.

## Installation

### Pre-requisites

- A minimum Python version of 3.10
- Ansys Zemax OpticStudio with a license that supports ZOS-API usage

### Steps

1. Install the dependency-management package [Poetry](https://python-poetry.org/). Instructions for the
   recommended ways of installing this can be found in the [official documentation here](https://python-poetry.org/docs/#installation).
   One simple option is to install via [pipx](https://pypa.github.io/pipx/) with: `pipx install poetry`.

2. (Optional) If you’d prefer that the virtual environment, which Poetry makes when installing this package, is
   created within the project root, then run:

    ```bash
    poetry config virtualenvs.in-project true
    ```

    This would then result in a `.venv/` folder, containing the virtual environment, appearing within this directory
    after the next step.

3. Run the following command in this directory:

    ```bash
    poetry install --with tests,doc,dev
    ```

    This will use the `poetry.lock` file to first install all the dependencies of PyZOS in a new virtual
    environment, then the package itself will be installed in editable mode (meaning if you make changes
    to your local source code, then these will automatically be used without needing to re-install the
    package).

4. You can check that this was successful by running:

    ```bash
    poetry shell
    ```

    to spawn a new shell, within your terminal, with the new virtual environment activated. Then simply
    enter a Python environment and try:

    ```python
    import ansys.zos.com as pyzos
    ```

    If this succeeds, then you should be ready to start using PyZOS!

### How it would work for users

If this package is approved, and made available to end-users, then it will be added to PyPI so that they can
simply run `pip install ansys-zos-com` to install it.

The process of building and uploading the package to PyPI will be automated via GitHub Actions (see other PyAnsys
packages for possible details that we could copy for this process).

## Running the examples

The `examples` directory contains Jupyter notebook files. To run these notebooks you will need to have the relevant
packages installed --- these are defined in the `dev` dependencies group of the `pyproject.toml` file, so they should
have already been installed for you when you ran `poetry install --with tests,doc,dev` earlier on.

When you open any of the example notebooks, you should ensure that the selected kernel corresponds to the virtual
environment created by Poetry. If you do not see this kernel as an option, then run:

```bash
poetry run python -m ipykernel install --user --name <kernel_name>
```

with `<kernel_name>` replaced with any name you want; "pyzos-com" could be a good choice here for example. Then, when you
reload the notebook, you should see the kernel corresponding to your PyZOS virtual environment.

## Basic usage

The following import alias is used for all examples shown here:

```python
import ansys.zos.com as pyzos
```

### Setting up environment settings

After importing, you will typically want to call:

```python
pyzos.configure()
```

to set-up some useful environment defaults. Currently this just sets up the logging to use
`logging.INFO` as the level (but can be changed with relevant arg to `configure`) and sets
a default format for the log message entries. In the future this function will probably also
set up some other useful things like using a custom (PyAnsys) style-sheet for `matplotlib`.

### Launching

To launch ZOS in Standalone Application mode:

```python
zos = pyzos.launch_zos() # Use default (installation) path for DLLs
zos = pyzos.launch_zos(dll_path="path/to/ZOSAPI_DLLs") # Or, specify an override path for these

# We can close the application with
pyzos.close_zos()
# or

# Launch ZOS within a managed block, automatically closing the application (and connection
# to it) on exit from the context
with pyzos.launch_zos() as zos:
    # Do stuff with zos...
```

Alternatively, you can connect to an OpticStudio instance which is already running (i.e.,
Interactive Application mode) via the `pyzos.link_zos` function:

```python
zos = pyzos.link_zos() # Again, can specify dll_path override to this

# And, as before, close the API connection (but not the application this time) with
pyzos.close_zos()

# Context-managed support for this also works:
with pyzos.link_zos() as zos:
    # Do stuff with zos...
```

### Load a `.zmx` file

```python
zos.load("lenses.zmx") # Load a file from the current working directory
zos.load("path/to/lens_file") # Load a file specifying an absolute path
```

A convenience method for loading sample files also exists:

```python
# Loads the file <ZemaxData>/Samples/Sequential/Objectives/Doublet.zmx
zos.load_sample("Sequential/Objectives/Doublet.zmx")
```

### Accessing the optical system

An instance of a class wrapping the optical system is accessed via the `ZOS.primary_system` property. This will
return a `SeqSystem` object if the system is in sequential mode, or a `NsqSystem` object if it is in non-sequential
mode.

```python
opsys = zos.primary_system

# This class has string representation support, so the below can be used to
# get a convenient, compact report on all the surface data:
print(opsys)

# It also has [] operator support, so you can get a surface (for a SeqSystem)
# by its number, comment, or by a user-defined alias:
second_surface = opsys[1] # surface number
rear_surface = opsys["back of lens"] # by a comment string
opsys.alias_surface("A1", 5) # alias 6th surface with a key...
# ... can now access this with:
A1 = opsys["A1"]
```

The optical system class is iterable, allowing for powerful Pythonic style programming:

```python
for surf in opsys: # Iterate over each surface in the system
    # do something with the surface, e,g. flatten all Standard surfaces:
    if surf.surf_type == pyzos.SurfaceType.Standard:
        surf.flatten()

# Allows for rich filtering, e.g.:

# find the first curved surface in the system
first_lens = next((surf for surf in opsys if not surf.is_flat))
# (could also do this with find method:)
first_lens = opsys.find(lambda surf: not surf.is_flat)

# get a list of all surfaces with positive radii of curvature
conc_lenses = [surf for surf in opsys if surf.radius > 0 and not surf.is_flat]

# make a list of all surfaces with no material, sorted by increasing thickness
asc_gaps = sorted(
    filter(lambda surf: not surf.has_material, opsys),
    key=lambda surf: surf.thickness
)
```

### Changing a surface type

One can easily change the type of a sequential surface with the `Surface.change_type` method. For example:

```python
first_lens.change_type(pyzos.SurfaceType.EvenAspheric)

# The first_lens object will now be of type EvenAsphere, so we can
# use it as expected - e.g., get all the aspheric coefficients:
first_lens_asph_terms = first_lens.coeffs # np.array of the parameters
```

### Running an analysis

Convenient way to open an analysis, run it once with a given set of settings, then close it:

```python
# Run the FFT Surface MTF analysis on Field 2
out = zos.analyses.run("FftSurfaceMtf", field=2)

# Can then access data (as NumPy arrays) via, e.g:
mtf_data = out.get().Z # the MTF results (2D array)
freq_mesh = out.get().mesh # the mesh grid of spatial frequency values over which MTF was computed (2D array)
```

Make a managed analysis, run it with different settings:

```python
# Open the analysis, and automatically close it on exit from the context-managed block
with zos.analyses.open(pyzos.AnalysisType.RelativeIllumination) as rel_im_an:
    # These settings will be used in any subsequent use of rel_im_an,
    # except for if they are overridden in a run call or otherwise
    rel_im_an.settings(ray_density=25, field_density=30)

    # Two different executions of the analysis with different settings
    out_x = rel_im_an.run(scan_type="Plus_X")
    out_y = rel_im_an.run(scan_type="Plus_Y")
```

If the analysis type has a specialized wrapper class implemented (WIP), then you can use the
relevant method to get a more tailored API for that analysis, e.g.:

```python
# Open a FFT-MTF analysis
with opsys.analyses.open_fft_mtf() as mtf_an:
    # set some common settings to be used for below executions, these are explicitly
    # named arguments in the settings method for this class instead of just being kwargs
    mtf_an.settings(wave=opsys.primary_wavelength, sampling="512x512")

    # this analysis object also has implicit knowledge of the underlying
    # settings, so can access / set these via properties, e.g.:
    mtf_an.use_pol = True

    # run the analysis individually on each system field:
    mtf_results = {}
    for fld in opsys.system_data.fields:
        mtf_results[fld] = mtf_an.run(field=fld)
```

See the notebooks in `examples/` for more complete workflows of interacting with the PyZOS analysis
framework; including usage of `Analysis.temp_settings`, locking settings, and using `Solution` objects
to store multiple output results.

## Accessing the underlying API

Where possible, you should use the wrappers implemented in this package (once they are implemented), however access
to the underlying COM API constructs is of course still possible. For example, you can get a handle to the
`IOpticalSystem` object via `ZOS.TheSystem`:

```python
zos = pyzos.launch_zos()
zos.load("lenses.zmx")

TheSystem = zos.TheSystem # access the IOpticalSystem
ZOSAPI = zos.ZOSAPI # access the underlying ZOSAPI namespace
```

In general, any property, attribute or method (of any object in PyZOS) which is in `PascalCase` formatting, and
is named in the style `The<Thing>`, refers to an object / namespace from the underlying COM API. All other members
will stick to the typical `snake_case` Pythonic formatting.
