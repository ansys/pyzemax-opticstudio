<p align="center">
   <picture>
       <source media="(prefers-color-scheme: dark)" srcset="https://github.com/ansys/pyzemax-opticstudio/blob/main/doc/source/_static/pyzos_logo_light.svg">
       <source media="(prefers-color-scheme: light)" srcset="https://github.com/ansys/pyzemax-opticstudio/blob/main/doc/source/_static/pyzos_logo_dark.svg">
       <img alt="PyZemax Logo" src="https://github.com/ansys/pyzemax-opticstudio/blob/main/doc/source/_static/pyzos_logo_dark.svg">
   </picture>
</p>

## What is PyZemax?

PyZemax is a Python library that wraps the underlying ZOS-API provided by Ansys Zemax OpticStudio, making scripting and automation of optical design tasks more
accessible from Python.

<picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/ansys/pyzemax-opticstudio/blob/main/doc/source/_static/landing_page_demo_dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="https://github.com/ansys/pyzemax-opticstudio/blob/main/doc/source/_static/landing_page_demo_light.gif">
    <img alt="PyZemax notebook demonstration" src="https://github.com/ansys/pyzemax-opticstudio/blob/main/doc/source/_static/landing_page_demo_light.gif">
</picture>

## Documentation and issues

Documentation for the latest stable release of PyZemax is hosted at [PyZemax Documentation](https://opticstudio.zemax.docs.pyansys.com/).

In the upper right corner of the documentation's title bar, there is an option
for switching from viewing the documentation for the latest stable release
to viewing the documentation for the development version or previously
released versions.

On the [PyZemax Issues](https://github.com/ansys/pyzemax-opticstudio/issues) page, you can create issues to report bugs and request new features. On the
[PyZemax Discussions](https://github.com/ansys/pyzemax-opticstudio/discussions) page, or the [Discussions](https://developerforum.synopsys.com/) on the
Ansys Developer portal, you can post questions, share ideas, and get community feedback.

For general PyAnsys support, email [pyansys-core@synopsys.com](mailto:pyansys-core@synopsys.com).

## Installation

### Prerequisites

- Use Python 3.12 through 3.14.
- Install Ansys Zemax OpticStudio with a license that supports ZOS-API use.

### From PyPI

You can install PyZemax, with all optional dependencies for the best experience, directly from PyPI using pip:

```bash
pip install ansys-zemax-opticstudio[all]
```

As always, it is recommended to use a suitable [virtual environment](https://docs.python.org/3/tutorial/venv.html) when installing Python packages.

### From source

To install PyZemax from source, first clone the repository:

```bash
git clone https://github.com/ansys/pyzemax-opticstudio.git
cd pyzemax-opticstudio
```

Then create a virtual environment and install the package using pip:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[all]"
```

To also install all developer dependencies, use the following command:

```bash
pip install -e ".[all-dev]"
```

Note that the `-e` flag in the pip install command stands for "editable", which allows you to make changes to the source code and have them
immediately reflected in your environment without needing to reinstall the package.
