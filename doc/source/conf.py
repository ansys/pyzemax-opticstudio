"""Sphinx documentation configuration file."""

from datetime import datetime
import os
from pathlib import Path

os.environ["COLUMNS"] = "220"
os.environ["PYVISTA_OFF_SCREEN"] = "true"
os.environ["PYZEMAX_THEME"] = "dark"  # use dark theme for gallery examples

from ansys_sphinx_theme import ansys_favicon, get_version_match
import pyvista
from sphinx_gallery.sorting import FileNameSortKey

from ansys.zemax.opticstudio import __version__

SOURCE_PATH = Path(__file__).parent.resolve().absolute()
pyansys_light_mode_logo = SOURCE_PATH / "_static" / "pyansys-logo-light_mode.png"

# Project information
project = "ansys-zemax-opticstudio"
author = "Synopsys, Inc. and ANSYS, Inc."
copyright = f"(c) {datetime.now().year} {author} All rights reserved"
release = version = __version__
switcher_version = get_version_match(version)
cname = os.getenv("DOCUMENTATION_CNAME", "docs.pyansys.com")

pyvista.BUILDING_GALLERY = True

# Select desired logo, theme, and declare the html title
html_theme = "ansys_sphinx_theme"
html_favicon = ansys_favicon
html_short_title = html_title = "pyzemax-opticstudio"

# specify the location of your github repo
html_theme_options = {
    "logo": "pyansys",
    "github_url": "https://github.com/ansys/pyzemax-opticstudio",
    "show_prev_next": False,
    "show_breadcrumbs": True,
    "additional_breadcrumbs": [
        ("PyAnsys", "https://docs.pyansys.com/"),
    ],
    "switcher": {
        "json_url": f"https://{cname}/versions.json",
        "version_match": switcher_version,
    },
    "check_switcher": False,
    "ansys_sphinx_theme_autoapi": {
        "project": project,
    },
}

# Sphinx extensions
extensions = [
    "sphinx.ext.autodoc",
    "sphinx_jinja",
    "ansys_sphinx_theme.extension.autoapi",
    "numpydoc",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
    "sphinx_design",
    "jupyter_sphinx",
    "sphinx_gallery.gen_gallery",
]

# Intersphinx mapping
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
    "matplotlib": ("https://matplotlib.org/stable", None),
    "scipy": ("http://docs.scipy.org/doc/scipy/reference", None),
    "pint": ("https://pint.readthedocs.io/en/stable/", None),
    "rich": ("https://rich.readthedocs.io/en/stable/", None),
}

# numpydoc configuration
numpydoc_show_class_members = False
numpydoc_xref_param_type = True
# "placeholder" is emitted by AutoAPI for generic/inherited attributes with no resolvable type.
numpydoc_xref_ignore = {"placeholder"}

# Consider enabling numpydoc validation. See:
# https://numpydoc.readthedocs.io/en/latest/validation.html#
numpydoc_validate = True
# Dunder methods are documented once per inheriting subclass by AutoAPI, which strips their
# docstring and trips SS01 (no summary found); skip validation for them.
numpydoc_validation_exclude = {r"\.__\w+__$"}
numpydoc_validation_checks = {
    "GL06",  # Found unknown section
    "GL07",  # Sections are in the wrong order.
    # "GL08",  # The object does not have a docstring
    "GL09",  # Deprecation warning should precede extended summary
    "GL10",  # reST directives {directives} must be followed by two colons
    "SS01",  # No summary found
    "SS02",  # Summary does not start with a capital letter
    # "SS03", # Summary does not end with a period
    "SS04",  # Summary contains heading whitespaces
    # "SS05", # Summary must start with infinitive verb, not third person
    "RT02",  # The first line of the Returns section should contain only the
    # type, unless multiple values are being returned"
}


# Example gallery generation
sphinx_gallery_conf = {
    # Use Sphinx-Gallery's built-in conversion for notebook markdown cells.
    # This avoids a hard dependency on pypandoc for local and CI doc builds.
    "pypandoc": False,
    # path to your examples scripts
    "examples_dirs": ["../../examples/"],
    # path where to save gallery generated examples
    "gallery_dirs": ["examples/gallery_examples"],
    "filename_pattern": r"\.py",
    # Remove the "Download all examples" button from the top level gallery
    "download_all_examples": False,
    # Sort gallery example by file name instead of number of lines (default)
    "within_subsection_order": FileNameSortKey,
    # Directory where function granular galleries are stored
    "backreferences_dir": None,
    # Modules for which function level galleries are created.  In
    "doc_module": "ansys-zemax-opticstudio",
    "image_scrapers": ("matplotlib", "pyvista"),
    "thumbnail_size": (350, 350),
    "remove_config_comments": True,
    "default_thumb_file": str(pyansys_light_mode_logo),
    # "matplotlib_animations": True,
}
# static path
html_static_path = ["_static"]
html_css_files = ["pyzos.css"]

# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# The suffix(es) of source filenames.
source_suffix = ".rst"

# The master toctree document.
master_doc = "index"

suppress_warnings = ["autoapi"]
# Note: Uncomment the following line to exclude type-hints from the signatures
#       of documented symbols.
# autodoc_typehints = "description"


# Broken anchors:
linkcheck_ignore = []

# If we are on a release, we have to ignore the "release" URLs, since it is not
# available until the release is published.
if switcher_version != "dev":
    linkcheck_ignore.append(f"https://github.com/ansys/pyzemax-opticstudio/releases/tag/v{__version__}")
