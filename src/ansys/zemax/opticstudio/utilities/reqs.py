# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Helper decorator functions for checking various requirements."""

from functools import wraps
import importlib
import logging
from typing import TYPE_CHECKING, Optional

from ..utilities.strings import quoted
from ..versioning import AZOSVersion

if TYPE_CHECKING:
    from ..enums.conn import LicenseType

logger = logging.getLogger(__name__)


def requires_package(pkg_name: str, opt_group: str | None = None, feature_name: str | None = None):
    """Check if `pkg_name` is installed in the current environment.

    Parameters
    ----------
    pkg_name : str
        Name of the package.

    opt_group : str
        Name of the optional group that the package belongs to as
        defined in the ansys-zemax-opticstudio package dependencies.

    feature_name : str
        Name of the feature.

        Default: None, such that the decorated function name is used in the error message instead.
    """

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            try:
                importlib.import_module(pkg_name)
                return function(*args, **kwargs)
            except ModuleNotFoundError:
                if feature_name is not None:
                    feature_str = f"the {feature_name} feature"
                else:
                    feature_str = f"the {function.__name__} method"

                msg = (
                    f"To use {feature_str}, "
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


def suggest_package(pkg_name: str, reason: str | None = None):
    """Suggest that `pkg_name` is installed in the current environment.

    Parameters
    ----------
    pkg_name : str
        Name of the package.

    reason : str
        Optional reason to give for why the package is suggested.

        Default: None
    """

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            try:
                importlib.import_module(pkg_name)
            except ModuleNotFoundError:
                from ..env import logdetail

                msg = f"Hint: Consider installing the package '{pkg_name}'."
                if reason:
                    msg += f" {reason}"
                logdetail(logger, msg)

            return function(*args, **kwargs)

        return wrapper

    return decorator


def requires_zos(version: str | None = None, license: Optional["LicenseType"] = None, feature_name: str | None = None):
    """Check if AZOS application instance version and license level are satisfied.

    Parameters
    ----------
    version : str
        Required OpticStudio version, in a format compatible with :class:`.AZOSVersion`.

        Default: None, such that no version check is performed.

    license : LicenseType
        Required OpticStudio license level.

        Default: None, such that no license check is performed.

    feature_name : str
        Name of the feature.

        Default: None, such that the decorated function name is used in the error message instead.
    """

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            if version:
                requires_zos_version(version=version, feature_name=feature_name)(lambda: None)()

            if license:
                requires_zos_license(license=license, feature_name=feature_name)(lambda: None)()

            return function(*args, **kwargs)

        return wrapper

    return decorator


def requires_zos_version(version: str, feature_name: str | None = None):
    """Check if AZOS application instance version is satisfied.

    Parameters
    ----------
    version : str
        Required OpticStudio version, in a format compatible with :class:`.AZOSVersion`.

    feature_name : str
        Name of the feature.

        Default: None, such that the decorated function name is used in the error message instead.
    """
    req_version = AZOSVersion(version)

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            from ..launcher import get_zos

            actual_ver = get_zos().version
            if actual_ver >= req_version:
                return function(*args, **kwargs)

            msg = "To use "
            if feature_name:
                msg += "the feature " + quoted(feature_name)
            else:
                msg += "the method " + quoted(function.__name__)
            msg += (
                f", a minimum Ansys Zemax OpticStudio version of '{str(req_version.info)}' is "
                f"required. The version of the current application instance is '{str(actual_ver.info)}'."
            )

            logger.error(msg)
            raise RuntimeError(msg)

        return wrapper

    return decorator


def requires_zos_license(license: "LicenseType", feature_name: str | None = None):
    """Check if AZOS license level is sufficient.

    Parameters
    ----------
    license : "LicenseType"
        Required OpticStudio license level.

    feature_name : str
        Name of the feature.

        Default: None, such that the decorated function name is used in the error message instead.
    """

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            from ..launcher import get_zos

            curr_license = get_zos().license_type
            if curr_license.is_sufficient_for(license):
                return function(*args, **kwargs)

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


def deprecated_from_zos_version(version: str, feature_name: str | None = None):
    """Check if AZOS application instance version is greater than or equal to deprecated version.

    Parameters
    ----------
    version : str
        OpticStudio version from which this feature was deprecated / removed, in a format compatible
        with :class:`.AZOSVersion`.

    feature_name : str
        Name of the feature.

        Default: None, such that the decorated function name is used in the error message instead.
    """
    dep_version = AZOSVersion(version)

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            from ..launcher import get_zos

            actual_ver = get_zos().version
            if actual_ver < dep_version:
                return function(*args, **kwargs)

            if feature_name:
                msg = "The feature " + quoted(feature_name)
            else:
                msg = "The method " + quoted(function.__name__)
            msg += f" was deprecated in {dep_version}."

            logger.error(msg)
            raise RuntimeError(msg)

        return wrapper

    return decorator


def unavailable_in_zos_version(*args: str, feature_name: str | None = None, reason: str | dict[str, str] | None = None):
    """Check if AZOS application instance version is in the sequence of version arguments.

    This can be used to decorate methods of features which cannot be used for specific AZOS
    versions for any reason; e.g, typically due to a bug in that version creating a limitation.

    Parameters
    ----------
    args : tuple[str]
        Sequence of AZOS version strings to limit.

    feature_name : str
        Name of the feature.

        Default: None, such that the decorated function name is used in the error message instead.

    reason : str
        Optional reason to give for why the feature cannot be used for this version.

        This can be given as a single string, or a dict mapping versions to their reasons if there
        are different reasons for restricting the feature for different versions.

        Default: None
    """
    unavail_versions = [AZOSVersion(v) for v in args]

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            from .. import where_zos_versions
            from ..launcher import get_zos

            actual_ver = get_zos().version
            if actual_ver not in unavail_versions:
                return function(*args, **kwargs)

            if feature_name:
                msg = "The feature " + quoted(feature_name)
            else:
                msg = "The method " + quoted(function.__name__)
            msg += f" is not available in {actual_ver}. "
            if reason:
                msg += (
                    "This limitation is due to "
                    + (reason.get(actual_ver.base_version, "<unknown>") if isinstance(reason, dict) else reason)
                    + " in this version."
                )
            else:
                msg += "Please see the OpticStudio release notes for a possible " "explanation for this limitation."

            installed_versions = tuple(where_zos_versions().keys())
            if suggest := next((v for v in installed_versions if v not in unavail_versions), None):
                msg += f"\n\nTry using {suggest} which was detected as being installed on this machine."

            logger.error(msg)
            raise RuntimeError(msg)

        return wrapper

    return decorator
