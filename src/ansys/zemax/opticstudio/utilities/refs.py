"""Helpful tools for ownership references."""

from typing import Any, cast


def _get_owning_opsys_base(obj: Any):
    from ..opsys import OpticalSystem

    if opsys := getattr(obj, "opsys", None):
        if not isinstance(opsys, OpticalSystem):
            raise RuntimeError(f"Found an 'opsys' attribute on {obj} but this is not an OpticalSystem")

        return opsys

    if owner := getattr(obj, "owner", None):
        return _get_owning_opsys_base(owner)

    return None


def get_owning_opsys(obj: Any):
    """Get the :class:`.OpticalSystem` which ultimately owns `obj`, recursively.

    This will recursively process the ``owner`` attribute of `obj` until an attribute
    ``opsys`` (which must be of type :class:`.OpticalSystem`) is found. If there are
    no more owners and an ``opsys` attribute hasn't been found, an ``AttributeError``
    is raised.

    Parameters
    ----------
    obj : Any
        The object to retrieve the optical system owner for.

    Returns
    -------
    opsys : :class:`.OpticalSystem`
        The owning optical system of `obj`.
    """
    from ..opsys import NscSystem, SeqSystem

    if opsys := _get_owning_opsys_base(obj):
        return cast(SeqSystem | NscSystem, opsys)

    raise AttributeError(f"Could not find an 'opsys' attribute on {obj} or " "any of its nested 'owner' attributes.")
