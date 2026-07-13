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

"""JSON encoding and decoding helper utilities."""

import importlib
import json
import logging
from pathlib import Path
import re
from typing import IO, Any
import warnings

import numpy as np
from packaging.version import Version

from .. import Quantity, Unit, __version__
from ..versioning import AZOSVersion
from ._type_aliases import AnyArrayTy, StructArrayTy

logger = logging.getLogger(__name__)


def array_to_dict(arr: AnyArrayTy):
    """Construct a JSON-serializable dict from a :mod:`numpy` array."""
    if arr.dtype.names is None:
        return non_struct_array_to_dict(arr)
    return struct_array_to_dict(arr)


def non_struct_array_to_dict(arr: AnyArrayTy):
    """Construct a JSON-serializable dict from a non-structured :mod:`numpy` array."""
    if arr.dtype.names is not None:
        raise ValueError("arr is a structured array, use struct_array_to_dict instead")

    return {
        "data": arr.tolist(),
        "dtype": str(arr.dtype),
        "shape": arr.shape,
    }


def struct_array_to_dict(arr: StructArrayTy):
    """Construct a JSON-serializable dict from a structured :mod:`numpy` array."""
    names: tuple[str, ...] = arr.dtype.names  # pyright: ignore[reportAssignmentType]
    if names is None:
        raise ValueError("arr is not a structured array, use non_struct_array_to_dict instead")

    d = {
        "__struct_dtype__": arr.dtype.descr,
        "__struct_arr_shape__": arr.shape,
    }
    for name in names:
        obj = arr[name]
        if isinstance(obj, Quantity):
            d[name] = {"magnitude": non_struct_array_to_dict(obj.m), "units": str(obj.u)}
        else:
            d[name] = non_struct_array_to_dict(obj)

    return d


class CustomEncoder(json.JSONEncoder):
    """A custom JSON encoder for PyZemax types and their dependencies."""

    def default(self, obj):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Convert `obj` to serializable format for JSON encoding."""
        from ..results.outputs.base import _StateBasedSerializationMixin

        if isinstance(obj, _StateBasedSerializationMixin):

            def _clean_key(key: str):
                if m := re.search("^(_.*__)", key):  # remove name-mangling
                    key = key.replace(m.group(1), "")
                return key.removeprefix("_")

            state = obj.__getstate__()
            # For portability, clean-up the key strings: removing prefixed
            # underscores and any name-mangling for "private" attributes
            cleaned_state = {_clean_key(k): v for k, v in state.items()}
            # Maintain map of cleaned keys (in the JSON repr of these data)
            # to the actual attribute names so that we can easily restore
            # an Output object from the JSON repr later on
            attr_name_map = {k1: k2 for k1, k2 in zip(cleaned_state, state)}
            return {
                "__type__": f"{obj.__class__.__module__}.{obj.__class__.__name__}",
                "__attr_names__": attr_name_map,
                **cleaned_state,
            }
        if asdict_method := getattr(obj, "asdict", None):
            if callable(asdict_method):
                return {
                    "__type__": f"{obj.__class__.__module__}.{obj.__class__.__name__}",
                    **obj.asdict(),
                }
        if isinstance(obj, Quantity):
            return {"magnitude": obj.m, "units": str(obj.u)}
        if isinstance(obj, Unit):
            return {"units": str(obj)}
        if isinstance(obj, np.ndarray):
            return array_to_dict(obj)
        if isinstance(obj, (AZOSVersion, Version)):
            return str(obj)
        if isinstance(obj, Path):
            return str(obj.as_posix())
        if hasattr(obj, "number"):
            return obj.number
        if name := getattr(obj, "name", None):
            return name

        return super().default(obj)


def custom_object_hook(dct: dict):
    """Convert deserialized JSON objects to appropriate types."""
    if "__type__" in dct:
        type_name: str = dct.pop("__type__")
        mod_name, class_name = type_name.rsplit(".", 1)
        if not mod_name.startswith("ansys"):
            raise ValueError(f"Type '{type_name}' is outside the 'ansys' package scope.")

        module = importlib.import_module(mod_name)
        cls = getattr(module, class_name)

        if "__attr_names__" in dct:
            attr_name_map: dict[str, str] = dct.pop("__attr_names__")
            state = {attr_name_map[k]: v for k, v in dct.items()}

            instance = cls.__new__(cls)
            instance.__setstate__(state)
        else:
            instance = cls(**dct)

        return instance
    if "magnitude" in dct and "units" in dct:
        return Quantity(dct["magnitude"], dct["units"])
    if "units" in dct:
        return Unit(dct["units"])
    if "__struct_dtype__" in dct and "__struct_arr_shape__" in dct:
        dtype = [tuple(entry) for entry in dct["__struct_dtype__"]]
        struct_arr = np.zeros(dct["__struct_arr_shape__"], dtype=dtype)
        for name in struct_arr.dtype.names:  # pyright: ignore[reportOptionalIterable]
            struct_arr[name] = dct[name]

        return struct_arr
    if "data" in dct and "dtype" in dct and "shape" in dct:
        return np.array(dct["data"], dtype=dct["dtype"]).reshape(dct["shape"])

    return dct


def _warn_on_cls_specified(kwargs: dict[str, type]):
    if kcls := kwargs.pop("cls", None):
        warnings.warn(
            f"Ignoring keyword argument 'cls={kcls}' as {CustomEncoder} is already " "being used as a JSON encoder."
        )


def dump(obj, fp: IO[str], **kwargs):
    """Serialize `obj` as a JSON formatted stream to `fp`.

    This overload uses :class:`.CustomEncoder` as the JSON encoder class.
    """
    _warn_on_cls_specified(kwargs)
    return json.dump(obj, fp, cls=CustomEncoder, **kwargs)


def dump_with_metadata(obj: dict[str, Any], fp: IO[str], **kwargs):
    """Serialize `obj`, alongside package metadata, as a JSON formatted stream to `fp`."""
    from .. import _SESSION

    return dump(
        {
            "metadata": _SESSION.metadata,
            **obj,
        },
        fp,
        **kwargs,
    )


def dumps(obj, **kwargs):
    """Serialize `obj` to a JSON formatted str.

    This overload uses :class:`.CustomEncoder` as the JSON encoder class.
    """
    _warn_on_cls_specified(kwargs)
    return json.dumps(obj, **kwargs)


def dumps_with_metadata(obj: dict[str, Any], **kwargs):
    """Serialize `obj`, alongside package metadata, to a JSON formatted str."""
    from .. import _SESSION

    return dumps(
        {
            "metadata": _SESSION.metadata,
            **obj,
        },
        **kwargs,
    )


def _warn_on_object_hook_specified(kwargs: dict[str, Any]):
    if hook := kwargs.pop("object_hook", None):
        warnings.warn(
            f"Ignoring keyword argument 'object_hook={hook}' as {custom_object_hook} is already "
            "being used as a decoding hook."
        )


def _strip_metadata_from_loaded_json(data, filename: str | None = None):
    if isinstance(data, dict):
        if metadata := data.pop("metadata", None):
            if str(metadata.pyzemax_version) != __version__:
                if filename:
                    pre_msg = f"The file '{filename}'"
                else:
                    pre_msg = "The JSON document"

                logger.warning(
                    pre_msg + " was generated using PyZemax version '%s', which is "
                    "different to the current PyZemax version '%s'. You may encounter "
                    "errors, or otherwise experience difficulties, with the loaded data.",
                    metadata.pyzemax_version,
                    __version__,
                )

            if len(data) == 1:
                data = next(obj for obj in data.values())

    return data


def load(fp: IO[str], strip_metadata: bool = True, **kwargs):
    """Deserialize a file containing a JSON document to a Python object.

    This overload uses :func:`.custom_object_hook` as the JSON object decoding hook function.
    """
    _warn_on_object_hook_specified(kwargs)
    data = json.load(fp, object_hook=custom_object_hook, **kwargs)
    if strip_metadata:
        data = _strip_metadata_from_loaded_json(data, filename=fp.name)

    return data


def loads(s: str, strip_metadata: bool = True, **kwargs):
    """Deserialize a string containing a JSON document to a Python object.

    This overload uses :func:`.custom_object_hook` as the JSON object decoding hook function.
    """
    _warn_on_object_hook_specified(kwargs)
    data = json.loads(s, object_hook=custom_object_hook, **kwargs)
    if strip_metadata:
        data = _strip_metadata_from_loaded_json(data)

    return data
