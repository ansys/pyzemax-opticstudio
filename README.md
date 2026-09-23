# PyZemax: `ansys-zemax-opticstudio`

This prototype Python package wraps the .NET-based ZOS-API.

## Installation

### Prerequisites

- Use Python 3.10 through 3.14.
- Install Ansys Zemax OpticStudio with a license that supports ZOS-API use.

### Quick install

If you want to try the package without contributing, run the `quick_install.bat` script from your terminal. Run the script to install PyZemax in editable mode. Then complete the following steps.

#### In brief

1. Open PowerShell or Command Prompt.
2. Run the following command:

   ```bash
   .\quick_install.bat
   ```

3. Activate the virtual environment:

   ```bash
   .\.venv\Scripts\activate
   ```

4. Verify the installation by running an example script:

   ```bash
   python examples\cooke_mtf.py
   ```

> Note: When you import PyZemax for the first time, the package performs setup work. That startup step takes longer than later imports.

#### Steps

Use these steps if you are new to Git and Python.

1. Open a terminal. You can search for "terminal" in the Windows Start menu.
2. Check whether Python is installed and available on your system path:

   ```bash
   python --version
   ```

   If Python is not installed, download it from the [official Python website](https://www.python.org/downloads/). Use Python 3.10 through 3.14.

3. Check whether Git is installed and available on your system path:

   ```bash
   git --version
   ```

   If Git is not installed, download it from the [Git for Windows website](https://gitforwindows.org/).

4. Clone the repository to the directory where you want to keep your local copy:

   ```bash
   git clone https://github.com/ansys/pyzemax-opticstudio.git
   ```

5. Change to the repository directory:

   ```bash
   cd pyzemax-opticstudio
   ```

6. Run the `quick_install.bat` script:

   ```bash
   .\quick_install.bat
   ```

7. Activate the virtual environment:

   ```bash
   .\.venv\Scripts\activate
   ```

8. Verify the installation by running an example script:

   ```bash
   python examples\cooke_mtf.py
   ```

> Note: When you import PyZemax for the first time, the package performs setup work. That startup step takes longer than later imports.

### Manual installation instructions

Follow these steps if you are familiar with Git and Python or if you want more control over the installation process. If you want a quick start, see the steps in the previous section for running the `quick_install.bat` script.

1. Clone the repository to the directory where you want to keep your local copy:

   ```bash
   git clone git@github.com:ansys/pyzemax-opticstudio.git
   ```

2. Change to the repository directory:

   ```bash
   cd pyzemax-opticstudio
   ```

3. Create a virtual environment in the project root:

   ```bash
   python -m venv .venv
   ```

4. Activate the virtual environment:

   ```bash
   .venv\Scripts\activate
   ```

   On Linux or macOS, use `.venv/bin/activate` instead.

5. Install PyZemax in editable mode:

   ```bash
   pip install -e .
   ```

   This command installs the core dependencies and the package itself in editable mode. When you change local source code, Python uses your updates without a reinstall.

6. Install the optional dependencies if you want the full development environment:

   ```bash
   pip install -e ".[all-dev]"
   ```

7. Verify the installation by running an example script with the virtual environment activated:

   ```bash
   python examples\cooke_mtf.py
   ```

   If this command succeeds, you are ready to start using PyZemax.

### How it works for users

If this package is approved and published to end users, you can install it from PyPI:

```bash
pip install ansys-zemax-opticstudio[all]
```

You can automate the package build and upload process with GitHub Actions. You can use other PyAnsys packages as a reference when you set up this workflow.

## Getting started

Use the following import alias in the examples in this README:

```python
import ansys.zemax.opticstudio as zmx
```

After importing the package, run this command:

```python
zmx.auto_configure()
```

This command configures useful runtime defaults, including stream-based logging to stdout and the default log level of INFO. It also sets the plotting theme based on the current Windows theme.

If you want to configure logging and plotting settings manually, use the `zmx.configure()` function with the relevant arguments. This function does not set defaults unless you pass them explicitly.

<details>
<summary>Launch Ansys Zemax OpticStudio</summary>

### Standalone mode

To launch OpticStudio in standalone mode, run:

```python
zos = zmx.launch_zos()  # Use the default, latest stable OpticStudio release
zos = zmx.launch_zos(version="25R1.01")  # Or specify an OpticStudio version

# Close the application
zos.close()
# or
zmx.close_zos()

# Launch OpticStudio in a managed block so it closes automatically when the block exits
with zmx.launch_zos() as zos:
    # Do work with zos...
```

### Interactive mode

To connect to an OpticStudio instance that is already running, use the `zmx.link_zos()` function:

```python
zos = zmx.link_zos()
zos = zmx.link_zos(version="24R2")  # Override the version if needed

# Close the API connection without closing the app itself
zos.close()
# or
zmx.close_zos()

# Context-managed support also works
with zmx.link_zos() as zos:
    # Do work with zos...
```
</details>

<details>
<summary>Load a lens file</summary>

```python
zos.load("lenses.zmx")  # Load a file from the current working directory
zos.load("path/to/lens_file")  # Load a file by using an absolute or relative path
```

You can also load a sample file:

```python
# Load <ZemaxData>/Samples/Sequential/Objectives/Doublet.zmx
zos.load_sample("Sequential/Objectives/Doublet.zmx")
```

You can load a file immediately after launching:

```python
# If the root of the path is ``Samples``, then the file loads from ``<ZemaxData>/Samples``
with zmx.launch_zos(load="Samples/Sequential/Objectives/Doublet.zmx") as zos:
    # Do work with zos...
```
</details>

<details>
<summary>Work with the optical system</summary>

Access the primary optical system through the `ZOS.primary_system` property. This property returns a `SeqSystem` object for sequential mode and a `NscSystem` object for non-sequential mode.

```python
opsys = zos.primary_system

# Get a compact report on all surfaces
print(opsys)

# Or use rich text highlighting for a clearer report
opsys.print()
```

The optical system class supports dictionary-like lookup, so you can retrieve a surface or object directly:

```python
surf = opsys[1]  # By surface number
rear_surf = opsys["back of lens"]  # By a comment string or alias

# Alias a surface with a name
opsys[3].name = "LensA"
# You can use the alias for lookup and in generated labels and reports
lens_a = opsys["LensA"]

# Like a dictionary, get() returns None when a key is not found instead of raising an exception
lens_a = opsys.get("LensA")  # Equivalent to opsys["LensA"]
lens_b = opsys.get("LensB")  # Returns None if no alias named "LensB" exists
```

### Iterate over optical systems

Optical system instances are iterable. Each iteration yields a surface in a `SeqSystem` object or an object in an `NscSystem` object, which makes Pythonic workflows straightforward.

```python
for surf in opsys:  # Iterate over each surface in the system
    # Do something with each surface. For example, flatten all standard surfaces.
    if surf.surf_type == zmx.SurfaceType.Standard:
        surf.flatten()

# You can use built-in functions that expect iterables

# Get the first curved surface
first_lens = next((surf for surf in opsys if not surf.is_flat))
# Or use the convenience method on OpticalSystem
first_lens = opsys.find(lambda surf: not surf.is_flat)

# Use a list comprehension to filter surfaces
conc_lenses = [surf for surf in opsys if surf.radius.value > 0 and not surf.is_flat]

# You can also sort surfaces or other iterables
asc_gaps = sorted(
    filter(lambda surf: not surf.has_material, opsys),
    key=lambda surf: surf.thickness.value,
)
```

### Copy the optical system

Create a copy of the optical system with the `deepcopy()` function:

```python
from copy import deepcopy

opsys_copy = deepcopy(opsys)
```

Or use this method:

```python
opsys_copy = opsys.make_copy(opsys)
```

If you want a temporary copy that closes automatically, use a context-managed scope:

```python
with opsys.make_copy(opsys) as temp_opsys_copy:
    # Do work with the temporary copy

# temp_opsys_copy closes when the with block exits
```
</details>

<details>
<summary>Work with surfaces</summary>

In a `SeqSystem` object, you retrieve a surface by using the `opsys[key]` lookup, the `opsys.get(key)` method, or iteration. The wrapper provides properties and methods for common operations and data access.

### Surface properties as `Parameter` objects

The API represents data from an underlying LDE cell as a `Parameter` object. This object exposes a `value` property for getting and setting the underlying cell value. If a parameter represents a physical quantity, such as a radius or thickness, its `value` is a [`pint.Quantity`](https://pint.readthedocs.io/en/stable/api/base.html#pint.Quantity) object that stores the magnitude and units. You can also set the `value` property to a `Quantity` object, and the underlying code converts the value to the expected units automatically.

```python
front_lens = opsys.find(lambda surf: not surf.is_flat)

# fl_r is a RadiusOfCurvParameter, which derives from Parameter
fl_r = front_lens.radius
# This gets the Quantity that stores the value and units for the system lens units
fl_r.value
# If you want only the numeric magnitude
fl_r.value.m  # or fl_r.value.magnitude
# Get a new Quantity object converted to specific units
fl_r.value.to("cm")

# Change the radius of the lens
front_lens.radius = 10  # Sets a magnitude of 10 in the system lens units
front_lens.radius = zmx.Quantity(10, "mm")  # Converts the value to the system lens units automatically
front_lens.radius = "0.5 in"  # A string is converted to a Quantity automatically
```

### Retrieve surface data

Use the `Surface.getdata()` method to get a surface data object:

```python
front_lens_data = front_lens.getdata()

# Access members like normal dataclass attributes
front_lens_data.radius  # A Quantity in the system lens units
front_lens_data.material  # A string

# Convert the data into a dictionary
fl_data_dict = front_lens_data.asdict()
```

The surface data object represents a frozen copy of the current surface data. It does not update when the surface changes. Use the properties of the `Surface` object itself when you need a live view of the underlying data.

You can use the surface data to copy an existing surface when you add a new one to the system:

```python
# Add a new surface with the same type and data as front_lens
opsys.append(data=front_lens_data)
```

### Change a surface type

Use the `Surface.change_type()` method to change the type of a surface:

```python
front_lens.change_type(zmx.SurfaceType.EvenAspheric)

# The object now behaves like an EvenAsphere, so you can access its aspheric coefficients
front_lens_terms = front_lens.coeffs  # NumPy array of the parameters
```
</details>

<details>
<summary>Run analyses</summary>

See the notebook `examples/RunningAnalyses_DoubleGauss.ipynb` for a more complete example of the PyZemax analysis framework.

### Use analysis-specific APIs

If an analysis has a specialized wrapper class, use that wrapper to access a more tailored API and to run analyses with custom settings:

```python
# Run FFT-MTF with custom sampling and polarization enabled
out_mtf = opsys.analyses.run_fft_mtf(sampling="256x256", use_pol=True)

# Run FFT-PSF with the field set to an aliased value named "onax"
out_psf = opsys.analyses.run_huygens_psf(field=opsys.get_field("onax"), psf_type="phase")

# Run RMS vs. field on the primary wavelength with custom ray density
out_rms_field = opsys.analyses.run_rms_field(wave=opsys.primary_wavelength, ray_density=15)

# Most analysis output objects support plotting
out_mtf.plot()  # Plot the FFT-MTF results with default settings
out_psf.plot(plot_type="surface")  # Plot the Huygens PSF results as a surface on 3D axes
out_rms_field.plot(cmap="plasma")  # Plot the RMS vs. field results using a specific colormap

# Save results as JSON or pickle files
out_mtf.save("mtf_results.pkl")
out_rms_field.save("rms_field_results.json")
```

You can also open an analysis and run it multiple times:

```python
import matplotlib.pyplot as plt

# Create a figure with one column for each system field
fig, axes = plt.subplots(ncols=len(opsys.system_data.fields))

# Open a wavefront map analysis and close it automatically when the block exits
with opsys.analyses.open_wavefront_map() as an:
    # Set settings to use for every execution below
    an.settings(sampling="512x512", remove_tilt=True)

    # Run the analysis for each field in the system
    for ax, field in zip(axes, opsys.system_data.fields):
        out = an.run(field=field)

        # ... and add plotted results to figure. This results in a neat figure displaying
        # the wavefront map results for each field defined in the system data.
        fig.sca(ax)
        out.plot(fig=fig, show=False)

# Adjust the figure layout for a cleaner result
w, h = fig.get_size_inches()
fig.set_size_inches(3 * w, 1.25 * h)
fig.tight_layout()
fig.subplots_adjust(wspace=0.5)
fig.suptitle(f"Lens File: {opsys.filepath}")

plt.show()
```

### Use generic analysis open and run methods

If an analysis does not yet have a specialized method, use the `.analyses.open()` and `.analyses.run()` methods as a generic interface:

```python
# Open a relative illumination analysis
with zos.analyses.open(zmx.AnalysisType.RelativeIllumination) as rel_im_an:
    # These settings apply to later runs unless you override them
    rel_im_an.settings(RayDensity=25, FieldDensity=30)

    # Run the analysis with different settings
    out_x = rel_im_an.run(ScanType="Plus_X")
    out_y = rel_im_an.run(ScanType="Plus_Y")
```

### Run and plot analysis results with a one-line script

If you want a simple workflow, you can run and plot an analysis in one line of Python:

```python
zmx.launch_zos(load="lens_file.zmx").analyses.seq.run_fft_mtf().plot()

# Or, equivalently:
zmx.launch_zos(load="lens_file.zmx").primary_system.analyses.run_fft_mtf().plot()
```
</details>

<details>
<summary>Use type hints</summary>

PyZemax includes overload stubs for many common methods. These stubs improve autocomplete, static analysis, and docstrings without running the code. For example, if you load a file and know that the system is non-sequential, use the `infer_as()` method to help the type system understand your code:

```python
zos = zmx.launch_zos(load="Samples/Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
# This does not affect runtime behavior. It only returns the object itself.
opsys = zos.primary_system.infer_as("nsc")
```

Now you can treat `opsys` as an `NscSystem` object in your Python session, so IDEs can provide better completions and type information.

Use this pattern whenever you call a function that returns a base class or a union of types and you already know the concrete type you expect.

```python
source = opsys.find_type("SourceEllipse")
# Equivalent to:
source = opsys.find_type(zmx.NscObjectType.SourceEllipse)
```

This returns the first object of the specified type, and the type system annotates it to the matching `SourceEllipseObject` class.

Use the `zmx.typing` module when you want to declare variable types and the automatic inference is not yet implemented.
</details>

<details>
<summary>Run an NSC ray trace and read the ZRD file</summary>

See the notebook `examples/NSCRayTrace_ZRDRead.ipynb` for a more detailed example of these features.

### Run an NSC ray trace

```python
# Run a ray trace with default arguments
out = opsys.tools.run_nsc_ray_trace()

# Run a ray trace with custom arguments
out = opsys.tools.run_nsc_ray_trace(use_pol=True, split_rays=True, ray_filter="H9")
```

### Read all rays from a ZRD file

```python
# Passing rayfile=True generates a ZRD file with the same name as the lens file
# and returns an NscRayTraceZRDOutput object
out = opsys.tools.run_nsc_ray_trace(rayfile=True)

# Read all rays from the generated ZRD file into a StructuredZRDRayData object
rays = out.read_all_rays()

# Access the structured NumPy array for all ray segment data
segments = rays.data

# Use Boolean masking to filter the segment data
segments_at_detector = segments[segments.hit_obj == detector.number]

# Get x and y coordinates from the filtered data
x_detector = segments_at_detector.x
y_detector = segments_at_detector.y
```

### Read rays from a ZRD file in chunks

```python
num_rays_per_block = int(25e3)  # Read this many rays at a time
with out.open_zrd() as zrd_handler:
    # ray_block is the same type as rays from the previous example
    while ray_block := zrd_handler.read(block_size=num_rays_per_block):
        segments = ray_block.data
        segments_at_detector = segments[segments.hit_obj == detector.number]

        # Gather the filtered segment data into an internal list
        zrd_handler.gather(segments_at_detector)

    # Combine the gathered data into a single structured array
    segments_at_detector = zrd_handler.combine_gathered()

# Get x and y coordinates from the combined data
x_detector = segments_at_detector.x
y_detector = segments_at_detector.y
```
</details>

<details>
<summary>Access the underlying ZOS-API</summary>

Use the wrapper classes in this package whenever possible. However, you can still access the underlying ZOS-API constructs when you need them.

```python
zos = zmx.launch_zos()

ZOSAPI = zos.ZOSAPI  # The underlying ZOS-API namespace
TheSystem = zos.primary_system.TheSystem  # The IOpticalSystem of the primary system

zos.primary_system.object_surface.TheLDERow  # The ILDERow of the OBJECT surface
```

In PyZemax, a property, attribute, or method named `The<Thing>` and written in `PascalCase` refers to an object or namespace from the underlying ZOS-API. All other members use the typical `snake_case` Python style.

> Important: If you modify the system by using the underlying ZOS-API objects instead of the recommended PyZemax wrappers, you can break the high-level objects because checks and updates are bypassed.
</details>

## Run the examples

The `examples` directory contains Jupyter notebooks. To run these notebooks, install the relevant packages from the `dev` dependency group in `pyproject.toml`. These dependencies are usually installed when you run `pip install -e ".[all-dev]"`.

When you open an example notebook, make sure the selected kernel matches the virtual environment, `.venv`. If you do not see the kernel as an option, run:

```bash
python -m ipykernel install --user --name <kernel_name>
```

Replace `<kernel_name>` with any name you want. For example, `pyzemax` works well. After you reload the notebook, you can select the kernel for your PyZemax virtual environment.

## Run the test suite

> Note: To run the tests, install the dependencies in the `tests` group. See the installation section above.

Run the full test suite with `tox`. A `tox.ini` file in this repository defines the available environments and configuration options.

Run the default environment:

```bash
tox -e py
```

This command creates a temporary virtual environment, installs the package and dependencies, and then runs all tests.

If you want a coverage report, run:

```bash
tox -e coverage
```

The command generates coverage reports in the terminal, XML format in `.cov/xml`, and HTML format in `.cov/html`.

`tox` creates a virtual environment and reinstalls the package each time it runs, which can be slow. For quick local checks during development, run:

```bash
pytest tests
```

## Build the documentation

> Note: To build the documentation, install the dependencies in the `doc` group. See the earlier installation section.

Run the following commands:

```bash
cd doc
make html
```

The build takes time because Jupyter Sphinx executes the documentation's code blocks.

When the build succeeds, the generated documentation is in the `doc/_build/html` directory. Open the `index.html` file in this directory to view the documentation in a browser.
