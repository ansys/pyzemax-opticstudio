"""Helper decorator functions for checking various requirements."""

from functools import wraps
import importlib
import logging
import re

from ..enums.conn import LicenseType
from ..utilities.strings import quoted

logger = logging.getLogger(__name__)


def requires_package(pkg_name: str, opt_group: str = None):
    """Check if `pkg_name` is installed in the current environment.

    Parameters
    ----------
    pkg_name : str
        Name of the package.

    opt_group : str
        Name of the optional group that the package belongs to as
        defined in the ansys-zemax-opticstudio package dependencies.
    """

    def decorator(function):
        @wraps(function)
        def wrapper(self, *args, **kwargs):
            try:
                importlib.import_module(pkg_name)
                return function(self, *args, **kwargs)
            except ModuleNotFoundError:
                msg = (
                    f"To use the method '{function.__name__}', "
                    f"the package '{pkg_name}' is required.\n"
                    f"Install '{pkg_name}' with:\n"
                    f"    pip install {pkg_name.replace('.', '-')}"
                )
                if opt_group:
                    msg += (
                        "\n\nNote that you can also auto-install this "
                        "package alongside 'ansys-zemax-opticstudio' via:\n"
                        f"    pip install ansys-zemax-opticstudio[{opt_group}]"
                    )

                logger.error(msg)
                raise ModuleNotFoundError(msg)

        return wrapper

    return decorator


def requires_zos_version(version: str, feature_name: str = None):
    """Check if AZOS application instance version is satisfied.

    Parameters
    ----------
    version : str
        Required OpticStudio version, formatted as "<YY>R<M>.<nm>".
    """
    pattern = re.compile(r"(\d+)R(\d+)\.(\d{2})")
    if reqs_m := pattern.match(version):
        reqs_major = int(reqs_m.group(1))
        reqs_minor = int(reqs_m.group(2))
        reqs_patch = int(reqs_m.group(3))
    else:
        raise ValueError(f"Badly formatted version string: '{version}'")

    def decorator(function):
        @wraps(function)
        def wrapper(self, *args, **kwargs):
            from ..launcher import get_zos

            actual_ver = get_zos().version
            if m := pattern.match(actual_ver):
                major = int(m.group(1))
                minor = int(m.group(2))
                patch = int(m.group(3))

                if major >= reqs_major and minor >= reqs_minor and patch >= reqs_patch:
                    return function(self, *args, **kwargs)

            msg = "To use "
            if feature_name:
                msg += "the feature " + quoted(feature_name)
            else:
                msg += "the method " + quoted(function.__name__)
            msg += (
                f", a minimum Ansys Zemax OpticStudio version of '{version}' is required. "
                f"The version of the current application instance is '{actual_ver}'."
            )

            logger.error(msg)
            raise RuntimeError(msg)

        return wrapper

    return decorator


def requires_zos_license(license: LicenseType, feature_name: str = None):
    """Check if AZOS license level is sufficient.

    Parameters
    ----------
    license : str
        Required OpticStudio license level.
    """

    def decorator(function):
        @wraps(function)
        def wrapper(self, *args, **kwargs):
            from ..launcher import get_zos

            curr_license = get_zos().license_type
            if curr_license.is_sufficient_for(license):
                return function(self, *args, **kwargs)

            msg = "To use "
            if feature_name:
                msg += "the feature " + quoted(feature_name)
            else:
                msg += "the method " + quoted(function.__name__)
            msg += (
                f"a minimum Ansys Zemax OpticStudio license of '{license.name}' is required. "
                f"The current license level is '{curr_license.name}'."
            )

            logger.error(msg)
            raise RuntimeError(msg)

        return wrapper

    return decorator
