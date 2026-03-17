"""Base parameter solver types."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Generic
import weakref

from pint.facets.plain import PlainQuantity

from ..._typing import Self, TypeVar
from ...env import logdetail
from ...utilities._type_aliases import RealQuantityTy
from ...utilities.data import BaseFrozenData
from ...utilities.misc import timed_op
from ...utilities.net import get_zosapi_symbol

if TYPE_CHECKING:
    from ..base import Parameter
    from .settings.base import BaseParameterSolveSettings

logger = logging.getLogger(__name__)

T_ParValueType = TypeVar("T_ParValueType", float, int, PlainQuantity[float], PlainQuantity[int], str)


@dataclass(frozen=True)
class ParameterSolveResults(BaseFrozenData, Generic[T_ParValueType]):
    """Base parameter solve results."""

    old_value: T_ParValueType
    new_value: T_ParValueType
    exec_time: RealQuantityTy

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "exec_time": "Time to Execute",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "exec_time": ".3f~#P",
    }


class BaseParameterSolver(Generic[T_ParValueType]):
    """Base parameter solver."""

    def __init__(self, owner: "Parameter[T_ParValueType, Self]"):
        """Construct from the owning parameter."""
        from .settings._mapper import _wrap_solve_settings

        self.__owner = weakref.ref(owner)
        self.__settings = _wrap_solve_settings(self.owner.TheCell.GetSolveData(), owner=owner)

    @property
    def owner(self) -> "Parameter[T_ParValueType, Self]":
        """The parameter that owns this solver."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def settings(self) -> "BaseParameterSolveSettings":
        """The parameter solve settings."""
        return self.__settings

    def solve(self, solve_type: str, **kwargs) -> ParameterSolveResults[T_ParValueType]:
        """Solve the parameter."""
        from .settings._mapper import _wrap_solve_settings

        TheCell = self.owner.TheCell
        assert TheCell is not None

        TheSolveType = _map_solve_type(solve_type)
        if not TheCell.IsSolveTypeSupported(TheSolveType):
            raise ValueError(f"Solve type '{solve_type}' is not supported for parameter '{self.owner.name}'.")

        old_value = self.owner.value

        SolveData = TheCell.CreateSolveType(TheSolveType)
        self.__settings = _wrap_solve_settings(SolveData, owner=self.owner, as_new=True)
        for key, value in kwargs.items():
            setattr(self.__settings, key, value)

        dur, status = timed_op(lambda: TheCell.SetSolveData(self.__settings.TheSolveData))
        if status != get_zosapi_symbol("Editors.SolveStatus.Success"):
            raise RuntimeError(
                f"Failed to solve parameter '{self.owner.name}' with solve type '{solve_type}'. "
                f"Solve status: {status}"
            )

        new_value = self.owner.value
        logdetail(
            logger,
            f"Solved parameter '{self.owner.name}' with solve type '{solve_type}' in {dur:.3f~#P}. "
            f"Value changed from {old_value} to {new_value}.",
        )
        return ParameterSolveResults(old_value=old_value, new_value=new_value, exec_time=dur)


def _map_solve_type(solve_type: str):
    ZST = get_zosapi_symbol("Editors.SolveType")
    match solve_type.casefold().replace(" ", ""):
        case "fixed":
            return ZST.Fixed
        case "variable":
            return ZST.Variable
        case "surfacepickup":
            return ZST.SurfacePickup
        case "objectpickup":
            return ZST.ObjectPickup
        case "zplmacro" | "zpl" | "macro":
            return ZST.ZPLMacro
        case "marginalrayangle":
            return ZST.MarginalRayAngle
        case "chiefrayangle":
            return ZST.ChiefRayAngle
        case "marginalraynormal":
            return ZST.MarginalRayNormal
        case "chiefraynormal":
            return ZST.ChiefRayNormal
        case "aplanatic":
            return ZST.Aplanatic
        case "elementpower" | "power":
            return ZST.ElementPower
        case "concentricsurface":
            return ZST.ConcentricSurface
        case "concentricradius":
            return ZST.ConcentricRadius
        case "f/#" | "fnumber":
            return ZST.FNumber

    return getattr(ZST, "None")
