"""Base output object and associated logic."""

from dataclasses import dataclass
import json
import logging
from pathlib import Path
import pickle

from ... import Quantity
from ...utilities.data import BaseFrozenData
from ...utilities.json import CustomEncoder, custom_object_hook
from ...utilities.misc import PrintableBase
from ...utilities.strings import indent, quoted

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BaseExecMetadata(BaseFrozenData):
    """Base class for task execution meta-data."""

    zos_version: str
    zos_license: str
    lens_file: Path
    system_descr: str
    exec_time: Quantity

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "zos_version": "OpticStudio Version",
        "zos_license": "OpticStudio License",
        "system_descr": "System Description",
        "exec_time": "Time to Execute",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "zos_license": lambda v: v.replace("Edition", " Edition"),
        "lens_file": quoted,
        "system_descr": quoted,
        "exec_time": ".3f~#P",
    }


class Output(PrintableBase):
    """Base class for storing any kind of results."""

    def __init__(self, meta: BaseExecMetadata, key: str = None, label: str = None):
        """Construct the output."""
        self._meta = meta

        if key is None and label:
            key = label
        elif label is None and key:
            label = key

        self.__key = key
        self.__label = label

    def __str__(self) -> str:
        """Make a string representation of the output."""
        meta_str = str(self.metadata)
        if descr := self.description:
            return descr + "\n" + indent(meta_str)
        return meta_str

    def __getstate__(self):
        """Copy object state with underlying API attributes removed."""
        state = self.__dict__.copy()

        api_attrs = tuple(filter(lambda name: "The" in name, state.keys()))
        for attr_name in api_attrs:
            del state[attr_name]

        return state

    def __setstate__(self, state):
        """Restore instance attributes."""
        self.__dict__.update(state)

        # Here is where we do any "fix-up" operations to automatically restore
        # the correct types from generic deserialization routines.
        if not isinstance(self.metadata.lens_file, Path):
            object.__setattr__(self.metadata, "lens_file", Path(self.metadata.lens_file))

    @property
    def metadata(self) -> BaseExecMetadata:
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
        return f"""Ansys Zemax OpticStudio {meta.zos_license.replace("Edition", "")} {meta.zos_version}
Lens File: {meta.lens_file.name}"""

    @property
    def title(self) -> str:
        """Title of the analysis output, used for Axes title in automated plots."""
        pre_str = ""
        if descr := self.description:
            pre_str += descr + "\n"

        meta = self.metadata
        levels = getattr(meta, "_title_base_levels", 0)
        exclude = getattr(meta, "_exclude_from_title", ())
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
    def key(self) -> str | None:
        """The key that was given to the output object on creation."""
        return self.__key

    @property
    def label(self) -> str | None:
        """The label that was given to the output object on creation."""
        return self.__label

    def save(self, filename: str | Path, **kwargs):
        """Save the output to a file with a format selected based on `filename` extension.

        Parameters
        ----------
        filename : str | Path
            Name, optionally including path, of file to save to. The extension
            of this filename will be used to determine the format in which the
            output will be saved (see above).
        """
        filename = Path(filename).resolve()
        if filename.is_file():
            logger.warning("The file '%s' already exists, and will be overwritten.", filename)

        match filename.suffix.casefold():
            case ".json":
                with open(filename, "w") as f:
                    json.dump(self, f, cls=CustomEncoder, **kwargs)
            case ".pkl" | "":
                filename = filename.with_suffix(".pkl")

                # TODO (sjr) Sign the output data with a secure key, e.g. using HMAC, before writing it.

                with open(filename, "wb") as f:
                    pickle.dump(self, f, pickle.HIGHEST_PROTOCOL)
            case _:
                raise ValueError(f"Unrecognized file extension '{filename.suffix}', cannot save!")

        logger.info("Successfully saved %s to: '%s'", type(self).__name__, filename)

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
            fig, _ = res
            fig.savefig(filename, bbox_inches="tight")
            logger.info("Saved %s figure to: '%s'", type(self).__name__, Path(filename).resolve())
            plt.close(fig)

    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        **kwargs,
    ):
        """Plot the results.

        .. warning::

            Calling this method will only issue a log error, stating that no plotting functionality
            has been defined for the output, if the method has not been overridden in a sub-class.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`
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


def load_output(filename: str | Path):
    """Load a pickled binary file containing an output object.

    Parameters
    ----------
    filename : str | Path
        Name, optionally including path, of file to load from.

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
                output = json.load(f, object_hook=custom_object_hook)
        case ".pkl" | "":
            # TODO (sjr) Once output signing implemented, check the signature of loaded
            #            data here, e.g. using hmac.compare_digest, and raise exception
            #            if this integrity check fails.
            with open(filename, "rb") as f:
                output = pickle.load(f)

                logger.info("Successfully loaded %s from: '%s'", type(output).__name__, filename)
        case _:
            raise ValueError(f"Unrecognized file extension '{filename.suffix}', cannot load!")

    if not isinstance(output, Output):
        raise TypeError(f"Unrecognized serialized object in: {filename}")

    return output
