# PyZemax / `ansys-zemax-opticstudio`

A prototype Python package wrapping the existing (.NET based) ZOS-API.

## Installation

### Pre-requisites

- A Python version: `>= 3.10`, `< 3.14`
- Ansys Zemax OpticStudio with a license that supports ZOS-API usage

### Quick install

If you just want to start trying out the package, and have no intention of contributing to the development
at this stage, then you can simply run the `quick_install.bat` script from the command line to automatically install
PyZemax locally in editable mode. This script automates the steps outlined below, and should result in the same
installation state as if you had followed these steps manually.


#### In-brief

Simply run the following command using the terminal application of your choice (for example, PowerShell, Command Prompt, etc.):

```bash
.\quick_install.bat
```

Then activate the installed virtual environment with, for example:

```bash
.\.venv\Scripts\activate
```

Check that the installation was successful by running one of the example scripts:

```bash
python examples\cooke_mtf.py
```

*Note that the first-time use (i.e., package import) of PyZemax may be a bit slow, as the package needs to do some initial setup work on first launch. However, subsequent imports should be much faster.*

#### Steps

These steps are intended for users who do not have much familiarity with Git and / or Python:

0. Open the terminal application of your choice (for example, PowerShell, Command Prompt, etc.). You can do this by searching for "terminal" in the Windows Start menu.

1. Ensure that you have Python installed, and that it is added to your system PATH. You can check this by running `python --version` in the terminal, which should print the version of Python that is installed. If you do not have Python installed, you can download it from the [official Python website](https://www.python.org/downloads/). Also ensure that you have a Python version which is compatible with the package, i.e. `>= 3.10` and `< 3.14`.

2. Ensure that you have Git installed, and that it is added to your system PATH. You can check this by running `git --version` in the terminal, which should print the version of Git that is installed. If you do not have Git installed, you can download it from the [Git for Windows website](https://gitforwindows.org/).

3. Clone this repository in the directory where you want your local copy to live. for example, via HTTPS:

   ```bash
   git clone https://github.com/ansys-internal/pyzemax-opticstudio.git
   ```

   Then change directory to this:

   ```bash
   cd pyzemax-opticstudio
   ```

4. Run the `quick_install.bat` script:

   ```bash
   .\quick_install.bat
   ```

5. After this script has finished running, you should have a new virtual environment with PyZemax installed in editable mode. You can activate this virtual environment with, for example:

   ```bash
   .\.venv\Scripts\activate
   ```

   Then you can quickly check that this was successful by running one of the example scripts:

   ```bash
   python examples\cooke_mtf.py
   ```

   *Note that the first-time use (i.e., package import) of PyZemax may be a bit slow, as the package needs to do some initial setup work on first launch. However, subsequent imports should be much faster.*

### Detailed manual install instructions

These instructions are intended for users who are familiar with Git and Python, and / or who want to have more control over the installation process. If you just want to quickly get started with using the package, then you can simply run the `quick_install.bat` script as described in the previous section.

1. Install the dependency-management package [Poetry](https://python-poetry.org/). Instructions for the
   recommended ways of installing this can be found in the [official documentation here](https://python-poetry.org/docs/#installation).
   The simplest option is via [pipx](https://pypa.github.io/pipx/):

   ```bash
   pipx install poetry
   ```

2. Clone this repository in the directory where you want your local copy to live. for example, via SSH:

   ```bash
   git clone git@github.com:ansys-internal/pyzemax-opticstudio.git
   ```

   Then change directory to this:

   ```bash
   cd pyzemax-opticstudio
   ```

3. (Optional) If you’d prefer that the virtual environment, which Poetry makes when installing this package, is
   created within the project root, then run:

    ```bash
    poetry config virtualenvs.in-project true
    ```

    This would then result in a `.venv/` folder, containing the virtual environment, appearing within this directory
    after the next step.

4. Run the following command in this directory:

    ```bash
    poetry install --all-extras
    ```

    This will use the `poetry.lock` file to first install all the dependencies of PyZemax in a new virtual
    environment, then the package itself will be installed in editable mode (meaning if you make changes
    to your local source code, then these will automatically be used without needing to re-install the
    package).

    If you want to be able to run the tests, build the documentation, and contribute to the development
    then you will need to also install the packages defined in the optional `tests`, `doc`, `dev` groups,
    respectively. Here is how you can install all the packages required:

    ```bash
    poetry install --all-groups --all-extras
    ```

5. You can quickly check that this was successful by activating the virtual environment (see [Poetry: Activating the environment](https://python-poetry.org/docs/managing-environments/#activating-the-environment), as the command needed for this will depend on the console application that you are using) then running one of the example scripts:

    ```bash
    python examples\cooke_mtf.py
    ```

    If this succeeds, then you are ready to start using PyZemax!

### How it would work for users

If this package is approved, and made available to end-users, then it will be added to PyPI so that they can
simply run:

```bash
pip install ansys-zemax-opticstudio
```

to install it. The process of building and uploading the package to PyPI will be automated via GitHub Actions (see
other PyAnsys packages for possible details that we could copy for this process).

## Getting Started

The following import alias is used for all examples shown here:

```python
import ansys.zemax.opticstudio as zmx
```

After importing, you will typically want to call:

```python
zmx.auto_configure()
```

to configure some useful run-time environment defaults. This will set up stream-based logging
for the package (streaming to stdout by default), setting the log-level to INFO (which can
be changed via the `log_level` argument to this function). It also selects the "pyzemax-default"
matplotlib style sheet to use for plotting; this is a file included in the assets of PyZemax. One
could also set `plot_style="pyzemax-dark"` to use a dark-theme for plotting instead.

If you prefer to carefully customize the logging and plotting configuration yourself, then you
can also use `zmx.configure()` with the relevant arguments (this function does not do any
auto-configuration without explicitly setting these arguments).

<details>
<summary>Launching</summary>

### In standalone mode

To launch ZOS in Standalone Application mode:

```python
zos = zmx.launch_zos() # Use default (latest stable release) version for OpticStudio
zos = zmx.launch_zos(version="25R1.01") # Or specify an OpticStudio version to use

# We can close the application with
zos.close()
# or
zmx.close_zos()
# alternatively:

# Launch ZOS within a managed block, automatically closing the application (and connection
# to it) on exit from the context
with zmx.launch_zos() as zos:
    # Do stuff with zos...
```

### In interactive mode

Alternatively, you can connect to an OpticStudio instance which is already running (i.e.,
Interactive Application mode) via the `zmx.link_zos` function:

```python
zos = zmx.link_zos()
zos = zmx.link_zos(version="24R2") # Again, can specify a version override if needed

# And, as before, close the API connection (but not the application itself this time) with
zos.close()
# or
zmx.close_zos()

# Context-managed support for this also works:
with zmx.link_zos() as zos:
    # Do stuff with zos...
```
</details>

<details>
<summary>Loading a lens file</summary>

```python
zos.load("lenses.zmx") # Load a file from the current working directory
zos.load("path/to/lens_file") # Load a file specifying a path (absolute or relative)
```

A convenience method for loading sample files also exists:

```python
# Loads the file <ZemaxData>/Samples/Sequential/Objectives/Doublet.zmx
zos.load_sample("Sequential/Objectives/Doublet.zmx")
```

You can also load a file immediately after launching:

```python
# If the root of the path given to load arg is "Samples", then
# the file will be loaded from <ZemaxData>/Samples
with zmx.launch_zos(load="Samples/Sequential/Objectives/Doublet.zmx") as zos:
    # Do stuff with zos...
```

</details>

<details>
<summary>Working with the optical system</summary>

An instance of a class wrapping the primary optical system is accessed via the `ZOS.primary_system` property. This will
return a `SeqSystem` object if the system is in sequential mode, or a `NscSystem` object if it is in non-sequential
mode.

```python
opsys = zos.primary_system

# This class has string representation support, so the below can be used to
# get a convenient, compact report on all the surface data:
print(opsys)

# Or, for rich text highlighting support, preferably use:
opsys.print()
```

The optical system class has dict-like lookup enabled, so that you can easily retrieve
a surface (for a `SeqSystem`) or object (for a `NscSystem`):

```python
surf = opsys[1] # by surface number
rear_surf = opsys["back of lens"] # by a Comment string or alias

# Alias a surface with a name...
opsys[3].name = "LensA"
# ... so that it can be looked up with this name. Also the name
# will automatically be used instead of the default S<n> format
# in automated plot labels, and string reports.
lens_a = opsys["LensA"]

# Like with dicts, there is also a get method defined which will
# return None if key not found instead of raising an exception:
lens_a = opsys.get("LensA") # equivalent to opsys["LensA"]
lens_b = opsys.get("LensB") # will return None if no alias "LensB" exists
```

### Iterating over optical systems

Optical system class instances are iterable, with each surface (`SeqSystem`) or object (`NscSystem`)
defined in the underlying LDE / NDE being yielded at each iteration. This enables powerful Pythonic
style programming patterns when working with optical systems.

```python
for surf in opsys: # Iterate over each surface in the system
    # and do something with the surface, for example flatten all Standard surfaces:
    if surf.surf_type == zmx.SurfaceType.Standard:
        surf.flatten()

# Native support for built-in functions which expects iterables is also implicitly enabled:

# we can use next with any condition on the surface:
first_lens = next((surf for surf in opsys if not surf.is_flat)) # get first curved surface
# (there is also a convenience method in OpticalSystem for this:)
first_lens = opsys.find(lambda surf: not surf.is_flat)

# use list-comprehension to filter surfaces:
conc_lenses = [surf for surf in opsys if surf.radius.value > 0 and not surf.is_flat]

# other functions such as sorted can be used:
asc_gaps = sorted( # make list of materials with no surface, sorted by increasing thickness
    filter(lambda surf: not surf.has_material, opsys),
    key=lambda surf: surf.thickness.value
)
```

### Copying the optical system

A copy of the optical system can be constructed via:

```python
from copy import deepcopy

opsys_copy = deepcopy(opsys)
```

or

```python
opsys_copy = opsys.make_copy(opsys)
```

If you just want a temporary copy, which will be closed automatically when you are finished
with it, you can use a context-managed scope:

```python
with opsys.make_copy(opsys) as temp_opsys_copy:
    # Do stuff with temp copy

# temp_opsys_copy will be closed on exit from the with block
```
</details>

<details>
<summary>Working with surfaces</summary>

In a `SeqSystem`, retrieving a surface (with `opsys[key]` or `opsys.get(key)`, or iterating over the system)
will return an object of base type `Surface`. This is a wrapper around the underlying LDE row, with convenience
methods and properties for performing common operations and accessing data.

### Surface properties as `Parameter` objects

Any data which has an underlying cell in the row of the LDE will be represented as a `Parameter` object. More on
this later, as these are powerful types with lots of utility. For now, the most important point is that these
have a `value` property which can be used to get / set the underlying cell value. If the parameter represents a
physical quantity, for example a radius or thickness, then its `value` will return a [`pint.Quantity`](https://pint.readthedocs.io/en/stable/api/base.html#pint.Quantity)
object which stores the magnitude and the units - you can also set `value` to a `Quantity` object, with conversion
to the correct units which the underlying code expects taking place automatically. Here are some examples:

```python
front_lens = opsys.find(lambda surf: not surf.is_flat)

# Here fl_r will be of type RadiusOfCurvParameter (ultimately deriving from base Parameter)
fl_r = front_lens.radius
# this gets us the Quantity which stores the value and its units (which will be the system lens units in this case)
fl_r.value
# if we just want the numeric magnitude itself:
fl_r.value.m # or fl_r.value.magnitude
# to get a new Quantity object converted to specific units:
fl_r.value.to("cm")

# To change the radius of this lens we could do:
front_lens.radius = 10 # will be set to magnitude of 10 in system lens units
front_lens.radius = zmx.Quantity(10, "mm") # set to a Quantity, which will be auto-converted to system lens units
front_lens.radius = "0.5 in" # can also use a str, which is used to make a Quantity - again getting auto-converted
```

### Retrieving the surface data

One can obtain a `dataclass` object which consists of all the surface data using `Surface.getdata`:

```python
front_lens_data = front_lens.getdata()

# Can then access each member as with standard dataclass attributes:
front_lens_data.radius # again will be a Quantity in system lens units
front_lens_data.material # this will be a str

# You can construct a dict (mapping parameter name to value) from these data too:
fl_data_dict = front_lens_data.asdict()
```

Note that the surface `dataclass` object represents a "frozen" copy of the *current* surface data. It will
not be updated if any of the surface data changes - just use the properties of the `Surface` object itself
if you need views (which is what the `Parameter` objects are, in-essence) of the underlying data.

The surface data can be an easy and convenient way to copy the data of an existing surface when adding a new
one to the system:

```python
# This will add a new surface, of the same type as front_lens and with the same surface data (i.e. a copy)
opsys.append(data=front_lens_data)
```

### Changing a surface type

One can easily change the type of a surface with the `Surface.change_type` method. For example:

```python
front_lens.change_type(zmx.SurfaceType.EvenAspheric)

# The first_lens object will now be of type EvenAsphere, so we can
# use it as expected - for example, get all the aspheric coefficients:
front_lens_terms = front_lens.coeffs # np.array of the parameters
```
</details>

<details>
<summary>Running analyses</summary>

See the notebook `examples/RunningAnalyses_DoubleGauss.ipynb` for a more complete picture of
using the PyZemax analyses framework.

### Using the tailored, analysis-specific APIs

If the analysis type has a specialized wrapper class implemented (WIP), then you should use the
relevant method to get a more tailored API for that analysis, for example execute analyses with
specified settings:

```python
# Run FFT-MTF with custom sampling, and with polarization enabled
out_mtf = opsys.analyses.run_fft_mtf(sampling="256x256", use_pol=True)

# Run FFT-PSF with field set to one aliased as "onax", and with phase calculations performed
out_psf = opsys.analyses.run_huygens_psf(field=opsys.get_field("onax"), psf_type="phase")

# Run RMS vs. Field on primary wavelength, and with custom ray_density
out_rms_field = opsys.analyses.run_rms_field(wave=opsys.primary_wavelength, ray_density=15)

# Most analysis output objects have automated plotting implemented:
out_mtf.plot() # plot the FFT-MTF results with default plot args
out_psf.plot(plot_type="surface") # plot the Huygens PSF results as a surface on 3D axes
out_rms_field.plot(cmap="plasma") # plot the RMS vs Field results using specific colormap

# And they can also be saved in JSON or Pickle (binary) formats:
out_mtf.save("mtf_results.pkl") # save FFT-MTF results to a pickle file
out_rms_field.save("rms_field_results.json") # save RMS vs Field results to a JSON file
```

or, for example, open analyses and execute multiple times:

```python
import matplotlib.pyplot as plt

# Define our plotting space: a figure with number of columns equal to number of system fields
fig, axes = plt.subplots(ncols=len(opsys.system_data.fields))

# Open a wavefront map analysis, auto-closing it on exit from the context scope
with opsys.analyses.open_wavefront_map() as an:
    # Set some settings to use for all executions below
    an.settings(sampling="512x512", remove_tilt=True)

    # Execute wavefront map analysis for each field in the system...
    for ax, field in zip(axes, opsys.system_data.fields):
        out = an.run(field=field)

        # ... and add plotted results to figure. This results in a neat figure displaying
        # the wavefront map results for each field defined in the system data.
        fig.sca(ax)
        out.plot(fig=fig, show=False)

# Some adjustments for making resulting figure nicer
w, h = fig.get_size_inches()
fig.set_size_inches(3 * w, 1.25 * h)
fig.tight_layout()
fig.subplots_adjust(wspace=0.5)
fig.suptitle(f"Lens File: {opsys.filepath}")

plt.show()
```

### Using generic analysis open and run methods

Otherwise, if an analysis doesn't yet have a specialized method, you can still use `.analyses.open`
and `.analyses.run` as a generic method, for example:

```python
# Open a relative illumination analysis
with zos.analyses.open(zmx.AnalysisType.RelativeIllumination) as rel_im_an:
    # These settings will be used in any subsequent use of rel_im_an,
    # except for if they are overridden in a run call or otherwise
    rel_im_an.settings(RayDensity=25, FieldDensity=30)

    # Two different executions of the analysis with different settings
    out_x = rel_im_an.run(ScanType="Plus_X")
    out_y = rel_im_an.run(ScanType="Plus_Y")
```

### Aside: one-liner script to run and plot analysis results!

If you have a very basic workflow in which you simply want to execute an analysis on a lens file and plot the
results, then you can achieve this with one line of code (excluding the package import):

```python
zmx.launch_zos(load="lens_file.zmx").analyses.seq.run_fft_mtf().plot()

# or, equivalently:
zmx.launch_zos(load="lens_file.zmx").primary_system.analyses.run_fft_mtf().plot()
```

</details>

<details>
<summary>Using type hints</summary>

Overload stubs of many common methods also exist to enhance static type annotations. This can be incredibly
useful to improve auto-complete suggestions, enable better static analysis of your code, and provide more
informative docstrings without needing to execute the code. As an example, if you load a file and know that
this is a non-sequential system then you can use the `infer_as` method to easily inform the type-system of this:

```python
zos = zmx.launch_zos(load="Samples/Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
# Using this method does not do anything at run-time, except for returning the object itself
opsys = zos.primary_system.infer_as("nsc")
```

Now the variable `opsys` will be assumed to be of type `NscSystem` in the Python session, and so you
will get auto-complete (such as via Intellisense if you are using vscode) suggestions based on this.

This pattern is recommended whenever calling any function in PyZemax which returns a "base" class, or union
of types, *and* you know a-priori what the returned object actually will be for your use-case.

An example of where PyZemax automatically infers the type for you is shown below:

```python
source = opsys.find_type("SourceEllipse")
# or equivalently:
source = opsys.find_type(zmx.NscObjectType.SourceEllipse)
```

This will find the first object of the specified type in the system, and the returned object will be type-annotated
to the class corresponding to that type (the `SourceEllipseObject` class in this case).

Finally, a sub-module, `zmx.typing`, is also provided for convenience when "declaring" variable types. The types
from this module can be used if any automatic type-inference methods for some specific part of PyZemax have not
yet been implemented.

</details>

<details>
<summary>Executing a NSC ray trace and reading the ZRD file</summary>

See the notebook `examples/NSCRayTrace_ZRDRead.ipynb` for a more detailed picture of these features.

### Execute a NSC ray trace

```python
# Run a ray trace with default args
out = opsys.tools.run_nsc_ray_trace()

# Run a ray trace with custom args
out = opsys.tools.run_nsc_ray_trace(use_pol=True, split_rays=True, ray_filter="H9")

```

### Read all rays from ZRD file

```python
# Passing rayfile=True automatically generates a ZRD with same name as lens file,
# and gives us a NscRayTraceZRDOutput object back with convenience methods for
# reading the data from this ZRD file.
out = opsys.tools.run_nsc_ray_trace(rayfile=True)

# ... on which we can then call read_all_rays to read all the rays from the
# generated ZRD file into a StructuredZRDRayData object.
rays = out.read_all_rays()

# Calling .data on this gets us the structured numpy array for all segment data
# of all rays...
segments = rays.data

# ... which then lets us use, for example, boolean masking. For example, we could
# retrieve all the segments which hit a detector object via:
segments_at_detector = segments[segments.hit_obj == detector.number]

# then get x, y coordinates from these simply via:
x_detector = segments_at_detector.x
y_detector = segments_at_detector.y
```

### Read rays from ZRD file in chunks

```python
num_rays_per_block = int(25e3) # read this many rays at a time
with out.open_zrd() as zrd_handler:
    # The ray_block object here is same type as rays from above, i.e. a StructuredZRDRayData
    # object, only this time it covers 25E3 rays instead of all the rays in the file
    while ray_block := zrd_handler.read(block_size=num_rays_per_block):
        segments = ray_block.data
        segments_at_detector = segments[segments.hit_obj == detector.number]

        # Call .gather to append the filtered segment data to an internal list...
        zrd_handler.gather(segments_at_detector)

    # ... then combine these into a single structured segment array. This will then
    # be exactly equivalent to the segments_at_detector object from the previous code block.
    segments_at_detector = zrd_handler.combine_gathered()

# then get x, y coordinates from these simply via:
x_detector = segments_at_detector.x
y_detector = segments_at_detector.y
```

</details>

<details>
<summary>Access the underlying ZOS-API</summary>

Where possible, you should use the wrappers implemented in this package (once they are implemented), however access
to the underlying ZOS-API constructs is of course still possible.

```python
zos = zmx.launch_zos()

ZOSAPI = zos.ZOSAPI # the underlying ZOS-API namespace

TheSystem = zos.primary_system.TheSystem # the IOpticalSystem of the primary system

zos.primary_system.object_surface.TheLDERow # the ILDERow of the OBJECT surface
```

In general, any property, attribute or method (of any object in PyZemax) which is in `PascalCase` formatting, and
is named in the style `The<Thing>`, refers to an object / namespace from the underlying ZOS-API. All other members
will stick to the typical `snake_case` Pythonic formatting.

*Note: please be aware that, if you are modifying the system using the underlying ZOS-API objects instead of using
the recommended PyZemax wrappers, then you will probably end up breaking some of these high-level objects as they
may end up in an invalid state due to checks and updates being bypassed.*
</details>

## Running the examples

The `examples` directory contains Jupyter notebook files. To run these notebooks you will need to have the relevant
packages installed --- these are defined in the `dev` dependencies group of the `pyproject.toml` file, so they should
have already been installed for you when you ran `poetry install --with tests,doc,dev` earlier on.

When you open any of the example notebooks, you should ensure that the selected kernel corresponds to the virtual
environment created by Poetry. If you do not see this kernel as an option, then run:

```bash
poetry run python -m ipykernel install --user --name <kernel_name>
```

with `<kernel_name>` replaced with any name you want; "pyzemax" could be a good choice here for example. Then, when you
reload the notebook, you should see the kernel corresponding to your PyZemax virtual environment.

## Running the test suite

*Note: to run the tests you need to have the `tests` group of dependencies installed, see installation section above.*

The recommended way to execute the suite of tests is to use `tox`. A `tox.ini` file exists in this repo which defines
the available environments and configuration options for running the tests.

To run the test suite with the default Python environment simply execute:

```bash
tox -e py
```

on the command line. This will create a new, temporary virtual environment, install the package and dependencies within
this virtual environment, then run all the tests.

If you want to get a report on the code coverage from the test run, execute:

```bash
tox -e coverage
```

resulting in coverage reports being generated in terminal, in XML format (in `.cov/xml`), and in HTML format (in `.cov/html`).

Note, as mentioned above, `tox` will generate a virtual environment and install the package in this each time it runs. This
can be relatively slow, so if you are doing some quick testing runs (for example, when changing some small behavior in the code) then
you can just directly run:

```bash
pytests tests
```

instead of calling `tox`.

## Building the documentation

*Note: to build the documentation pages you need to have the `doc` group of dependencies installed, see installation section above.*

Simply run the following:

```bash
cd doc
make html
```

to build the HTML documentation pages. This may take a while to run, as the build uses the Jupyter Sphinx extension to execute
blocks of code inside the documentation.

On a successful build, you will find the documentation in `doc/_build/html`. Simply navigate to the `index.html` file in this
directory to view the docs in a web browser.
