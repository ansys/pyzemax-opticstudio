# PyZemax: `ansys-zemax-opticstudio`

This prototype Python package wraps the .NET-based ZOS-API.

## Installation

### Prerequisites

- Use Python 3.12 through 3.14.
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

   If Python is not installed, download it from the [official Python website](https://www.python.org/downloads/). Use Python 3.12 through 3.14.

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

## Documentation

Documentation for the latest stable release of PyZemax is hosted at [PyZemax Documentation](https://opticstudio.zemax.docs.pyansys.com/).

## Run the examples

The `examples` directory contains Jupyter notebooks. To run these notebooks, install the relevant packages from the `dev` dependency group in `pyproject.toml`. These dependencies are usually installed when you run `pip install -e ".[all-dev]"`.

When you open an example notebook, make sure the selected kernel matches the virtual environment, `.venv`. If you do not see the kernel as an option, run:

```bash
python -m ipykernel install --user --name <kernel_name>
```

Replace `<kernel_name>` with any name you want. For example, `pyzemax` works well. After you reload the notebook, you can select the kernel for your PyZemax virtual environment.
