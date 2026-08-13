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

"""Base output object and associated logic."""

from dataclasses import dataclass
import logging
from pathlib import Path
import pickle
from typing import TYPE_CHECKING, Any, Generic, Iterable

import numpy as np

from ... import Quantity
from ..._typing import TypeVar
from ...utilities._type_aliases import RealQuantityTy
from ...utilities.arrays import check_arrays_match
from ...utilities.data import BaseFrozenData
from ...utilities.json import dump_with_metadata as _json_dump
from ...utilities.json import load as _json_load
from ...utilities.misc import PrintableBase, is_iterable
from ...utilities.reqs import requires_package
from ...utilities.strings import indent, quoted
from ...versioning import AZOSVersion

if TYPE_CHECKING:
    from pyvista import Plotter

logger = logging.getLogger(__name__)


class _StateBasedSerializationMixin:
    """Mixin class for providing state-based serialization and de-serialization methods."""

    def __getstate__(self):
        """Copy object state as dict."""
        return self.__dict__.copy()

    def __setstate__(self, state):
        """Restore instance attributes."""
        self.__dict__.update(state)


@dataclass(frozen=True, eq=False)
class BaseExecMetadata(BaseFrozenData):
    """Base class for task execution meta-data."""

    zos_version: AZOSVersion
    zos_license: str
    lens_file: Path
    system_title: str
    system_author: str
    system_descr: str
    exec_time: RealQuantityTy

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "zos_version": "OpticStudio Version",
        "zos_license": "OpticStudio License",
        "system_descr": "System Description",
        "exec_time": "Time to Execute",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "zos_version": lambda v: str(v.info),
        "zos_license": lambda v: v.replace("Edition", " Edition"),
        "lens_file": quoted,
        "system_title": quoted,
        "system_author": quoted,
        "system_descr": quoted,
        "exec_time": ".3f~#P",
    }


T_ExecMetaData = TypeVar("T_ExecMetaData", covariant=True, bound=BaseExecMetadata, default=BaseExecMetadata)


class Output(Generic[T_ExecMetaData], _StateBasedSerializationMixin, PrintableBase):
    """Base class for storing any kind of results."""

    def __init__(self, meta: T_ExecMetaData, name: str | None = None):
        """Construct the output."""
        self._meta = meta
        self.__name = str(name) if name else None

    def __str__(self) -> str:
        """Make a string representation of the output."""
        meta_str = str(self.metadata)
        if descr := self.description:
            return descr + "\n" + indent(meta_str)
        return meta_str

    def __eq__(self, other) -> bool:
        """Check equality of output objects."""
        if self is other:
            return True

        if type(self) == type(other):
            sstate = self.__getstate__()
            ostate = other.__getstate__()

            if len(sstate) != len(ostate):
                return False

            def _check_values_match(vs, vo):
                if type(vs) != type(vo):
                    return False

                if isinstance(vs, Quantity) and isinstance(vs.m, np.ndarray):
                    if vs.units != vo.units:
                        return False

                    vs = vs.m
                    vo = vo.m

                if isinstance(vs, np.ndarray):
                    vals_equal = check_arrays_match(vs, vo)
                else:
                    vals_equal = vs == vo
                    if is_iterable(vals_equal):
                        vals_equal = np.array(vals_equal).flatten().all()

                return vals_equal

            for (ks, vs), (ko, vo) in zip(sstate.items(), ostate.items()):
                if ks != ko:
                    return False

                if type(vs) != type(vo):
                    return False

                if isinstance(vs, dict):
                    if len(vs) != len(vo):
                        return False

                    for (ksub, vsub), (kosub, vosub) in zip(vs.items(), vo.items()):
                        if ksub != kosub:
                            return False
                        if not _check_values_match(vsub, vosub):
                            return False
                    continue

                if not _check_values_match(vs, vo):
                    return False

            return True

        return False

    def __getstate__(self):
        """Copy object state with underlying API attributes removed."""
        state = super().__getstate__()

        api_attrs = tuple(filter(lambda name: "The" in name, state.keys()))
        for attr_name in api_attrs:
            del state[attr_name]

        return state

    def __setstate__(self, state):
        """Restore instance attributes."""
        super().__setstate__(state)

        # Here is where we do any "fix-up" operations to automatically restore
        # the correct types from generic deserialization routines.
        if not isinstance(self.metadata.lens_file, Path):
            object.__setattr__(self.metadata, "lens_file", Path(self.metadata.lens_file))
        if not isinstance(self.metadata.zos_version, AZOSVersion):
            object.__setattr__(self.metadata, "zos_version", AZOSVersion(self.metadata.zos_version))

    @property
    def metadata(self) -> T_ExecMetaData:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief, one-liner description of what the output represents."""
        return ""

    @property
    def header(self) -> str:
        """Super title of the analysis output, used for Figure suptitle in automated plots."""
        meta = self.metadata
        nominal = (
            f"Ansys Zemax OpticStudio {meta.zos_license.replace('Edition', '')} {meta.zos_version.info}"
            f"\n{meta.lens_file.name}"
        )
        if title := meta.system_title:
            nominal += f"\n\n{title}"
        if author := meta.system_author:
            nominal += f"\nAuthor: {author}"
        return nominal

    @property
    def title(self) -> str:
        """Title of the analysis output, used for Axes title in automated plots."""
        pre_str = ""
        if descr := self.description:
            pre_str += descr + "\n"

        meta = self.metadata
        levels = getattr(meta, "_title_base_levels", 0)
        exclude = meta._exclude_from_auto_str + getattr(meta, "_exclude_from_title", ())
        s = ""
        for f in meta.only_class_fields(levels=levels):
            if f.name in exclude:
                continue

            name = meta.format_name(f.name)
            s += name + ": "
            s += meta.format_value(f.name)
            s += "\n"

        s = s.strip()
        if pre_str:
            s = indent(s)

        return pre_str + s

    @property
    def name(self) -> str | None:
        """The name that was assigned to this output object on creation (if any)."""
        return self.__name

    def save(self, filename: str | Path, **kwargs):
        """Save the output to a file with a format selected based on `filename` extension.

        The mappings for the extension of `filename` to the serialization format
        used are given here:

        - ".json": output saved in JSON representation
        - ".pkl" | "": output saved in pickle (binary) format

        Parameters
        ----------
        filename : str | Path
            Name, optionally including path, of file to save to. The extension
            of this filename will be used to determine the format in which the
            output will be saved (see above).

        kwargs : Keyword Arguments
            Arguments to forward to the relevant serialization function. The underlying
            serialization function is dependent on the extension of `filename`:

            - ".json": :func:`json.dump`
            - ".pkl" | "": :func:`pickle.dump`
        """
        filename = Path(filename).resolve()
        if filename.is_file():
            logger.warning("The file '%s' already exists, and will be overwritten.", filename)

        match filename.suffix.casefold():
            case ".json":
                with open(filename, "w") as f:
                    _json_dump({"output": self}, f, **kwargs)
            case ".pkl" | "":
                filename = filename.with_suffix(".pkl")

                # TODO (sjr) Sign the output data with a secure key, e.g. using HMAC, before writing it.

                with open(filename, "wb") as f:
                    pickle.dump(self, f, pickle.HIGHEST_PROTOCOL, **kwargs)
            case _:
                raise ValueError(f"Unrecognized file extension '{filename.suffix}', cannot save!")

        logger.info("Successfully saved %s to: '%s'", type(self).__name__, filename)

    @requires_package("matplotlib", opt_group="graphics")
    def save_plot(self, filename: str | Path, **kwargs):
        """Save the resulting figure from a :meth:`.Output.plot` call to `filename`.

        If the output does not have plotting functionality defined, then this method
        will log an error and do nothing else.

        Parameters
        ----------
        filename : str | Path
            File to save the generated figure image to.

        kwargs : Keyword Arguments
            Arguments to forward to :meth:`.Output.plot`.
        """
        import matplotlib.pyplot as plt

        if kwargs.pop("show", False):
            logger.warning(
                "Ignoring keyword argument 'show=True' in save_plot call, the figure "
                "will only be saved not displayed."
            )
        res = self.plot(show=False, **kwargs)
        if res is None:
            logger.error("Nothing to save - no plot has been generated!")
        else:
            fig, *_ = res
            fig.savefig(filename, bbox_inches="tight")
            logger.info("Saved %s figure to: '%s'", type(self).__name__, Path(filename).resolve())
            plt.close(fig)

    @requires_package("pyvista", opt_group="graphics")
    def save_pvplot(self, filepath: str | Path, **kwargs):
        """Save a PyVista plot of the wavefront map results to a file.

        Parameters
        ----------
        filepath : Path
            The file path to save the plot to. The file format is inferred from the file extension.

        kwargs : Keyword Arguments
            Additional keyword arguments passed to the ``pvplot`` method of the output.
        """
        if not hasattr(self, "pvplot"):
            logger.error(
                "Output class %s has no PyVista plotting functionality defined, cannot save plot.",
                type(self).__name__,
            )
            return

        filepath = Path(filepath)
        plotter: "Plotter" = self.pvplot(show=False, off_screen=True, **kwargs)  # type: ignore
        plotter.show(screenshot=filepath)
        if filepath.is_file():
            logger.info("Saved %s PyVista figure to: %s", type(self).__name__, filepath.resolve())

    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        **kwargs,
    ) -> Any:
        """Plot the results.

        .. warning::

            Calling this method will only issue a log error, stating that no plotting functionality
            has been defined for the output, if the method has not been overridden in a sub-class.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        logger.error("Output class %s has no plotting functionality defined.", type(self).__name__)


def export_json_outputs(
    filename: str | Path,
    outputs: Iterable[Output] | dict[str, Output],
    **kwargs,
):
    """Export a sequence of :class:`.Output` objects to a file in JSON format.

    Parameters
    ----------
    filename : str | Path
        Name, optionally including path, of file to save to. If the filename
        does not have the extension ".json", then this will automatically be
        added to it.

    outputs : Iterable[:class:`.Output`] | dict[str, :class:`.Output`]
        A sequence of output objects to serialize to JSON format. If a dict
        is given, then the keys will be the names of each output entry in
        the resulting JSON file; otherwise, the :attr:`.Output.name` of each
        output object will be used for these.

    kwargs : Keyword Arguments
        Arguments to forward to :func:`json.dump`.
    """
    if not isinstance(outputs, dict):
        outputs = {str(out.name): out for out in outputs}

    filename = Path(filename).with_suffix(".json").resolve()
    if filename.is_file():
        logger.warning("The file '%s' already exists, and will be overwritten.", filename)

    with open(filename, "w") as f:
        _json_dump(outputs, f, **kwargs)  # pyright: ignore[reportArgumentType]

    logger.info(
        "Successfully saved %s to: '%s'",
        ", ".join(outputs.keys()),  # pyright: ignore[reportCallIssue, reportArgumentType]
        filename,
    )


def import_json_outputs(filename: str | Path) -> list[Output]:
    """Load a JSON file potentially containing multiple output objects.

    All objects loaded from `filename` which are of type :class:`.Output` will
    be present in the list returned from this function. Any other data in the
    file will be effectively ignored.

    .. hint::

        Use :class:`.OutputSolution` on the result of this function call to
        generate a :class:`.OutputSolution` object containing all the loaded
        outputs categorized by their types.

    Parameters
    ----------
    filename : str | Path
        Name, optionally including path, of file to load from. If the filename
        does not have the extension ".json", then this will automatically be
        added to it.

    Returns
    -------
    outs : list[:class:`.Output`]
        The output objects loaded from the file.
    """
    filename = Path(filename).with_suffix(".json").resolve()
    if not filename.is_file():
        raise FileNotFoundError(f"The file '{filename}' could not be found.")

    with open(filename, "r") as f:
        data = _json_load(f)
        if isinstance(data, dict):
            outs = tuple(data.values())
        else:
            outs = (data,)

    outputs = [obj for obj in outs if isinstance(obj, Output)]
    logger.info("Successfully loaded %d output objects from: '%s'", len(outputs), filename)
    return outputs


def load_output(filename: str | Path, searchname: str | None = None) -> Output:
    """Load a file containing an output object.

    The mappings for the extension of `filename` to the de-serialization format
    used are given here:

    - ".json": output loaded from JSON representation
    - ".pkl" | "": output loaded from pickle (binary) format

    Parameters
    ----------
    filename : str | Path
        Name, optionally including path, of file to load from.

    searchname : str | None
        Optional output name to search for if the file contains multiple
        output objects.

        Default: None

    Returns
    -------
    out : :class:`.Output`
        The output object loaded from the file.
    """
    filename = Path(filename).resolve()
    if not filename.is_file():
        raise FileNotFoundError(f"The file '{filename}' could not be found.")

    match filename.suffix.casefold():
        case ".json":
            with open(filename, "r") as f:
                data = _json_load(f)
                if isinstance(data, dict):
                    if not searchname:
                        raise ValueError(
                            f"The file '{filename}' contains multiple objects, so the argument "
                            "searchname needs to be specified to look-up the desired output by "
                            "its name. Alternatively, use import_json_outputs to load all the "
                            "output objects, from this JSON file, into a list."
                        )

                    output = data.get(searchname)
                    if output is None:
                        raise KeyError(
                            f"No output entry with name '{searchname}' is present in the file "
                            f"'{filename}'. The following keys were found: {data.keys()}"
                        )
                else:
                    output = data
        case ".pkl" | "":
            # TODO (sjr) Once output signing implemented, check the signature of loaded
            #            data here, e.g. using hmac.compare_digest, and raise exception
            #            if this integrity check fails.
            with open(filename, "rb") as f:
                output = pickle.load(f)
        case _:
            raise ValueError(f"Unrecognized file extension '{filename.suffix}', cannot load!")

    if not isinstance(output, Output):
        raise TypeError(f"Unrecognized serialized object in: {filename}")

    logger.info("Successfully loaded %s from: '%s'", type(output).__name__, filename)
    return output
