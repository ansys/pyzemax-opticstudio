"""Common type aliases for internal use."""

import numpy as np
import numpy.typing as npt
from pint.facets.plain import PlainQuantity

RealQuantityTy = PlainQuantity[float]

AnyArrayTy = npt.NDArray
Int32ArrayTy = npt.NDArray[np.int32]
FloatArrayTy = npt.NDArray[np.float32]
DoubleArrayTy = npt.NDArray[np.float64]
ComplexFloatArrayTy = npt.NDArray[np.complex64]
ComplexArrayTy = npt.NDArray[np.complex128]

StructArrayTy = npt.NDArray[np.void]

DoubleOrStructArrayTy = DoubleArrayTy | StructArrayTy

DoubleArrayQuantityTy = PlainQuantity[DoubleArrayTy]
FloatArrayQuantityTy = PlainQuantity[FloatArrayTy]

StructArrayQuantityTy = PlainQuantity[StructArrayTy]

DoubleOrStructArrayQuantityTy = PlainQuantity[DoubleOrStructArrayTy]
