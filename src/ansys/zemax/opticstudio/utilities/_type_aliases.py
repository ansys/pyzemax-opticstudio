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

"""Common type aliases for internal use."""

# NOTE: This module is used extensively in type annotations throughout the package,
#       so never import anything from other modules within the package here to avoid
#       circular import issues!

import numpy as np
import numpy.typing as npt
from pint.facets.plain import PlainQuantity

### Plain NumPy array type aliases ###

AnyArrayTy = npt.NDArray
Int32ArrayTy = npt.NDArray[np.int32]
Int64ArrayTy = npt.NDArray[np.int64]
UInt8ArrayTy = npt.NDArray[np.uint8]
IntArrayTy = npt.NDArray[np.intp]
FloatArrayTy = npt.NDArray[np.float32]
DoubleArrayTy = npt.NDArray[np.float64]
ComplexFloatArrayTy = npt.NDArray[np.complex64]
ComplexArrayTy = npt.NDArray[np.complex128]
BooleanArrayTy = npt.NDArray[np.bool_]

RealArrayTy = DoubleArrayTy | FloatArrayTy | IntArrayTy

### Non-quantity type aliases ###

RealMaybeArrayTy = float | int | FloatArrayTy | DoubleArrayTy | IntArrayTy
ComplexMaybeArrayTy = complex | ComplexFloatArrayTy | ComplexArrayTy

### Structured NumPy array type aliases ###

StructArrayTy = npt.NDArray[np.void]

DoubleOrStructArrayTy = DoubleArrayTy | StructArrayTy

### Physical quantity type aliases ###

QuantityTy = PlainQuantity[float] | PlainQuantity[int] | PlainQuantity[np.complex128]
RealQuantityTy = PlainQuantity[float] | PlainQuantity[int]
IntQuantityTy = PlainQuantity[int]
FloatQuantityTy = PlainQuantity[np.float32]
DoubleQuantityTy = PlainQuantity[np.float64]
FloatPQuantityTy = PlainQuantity[float | np.float32 | np.float64]
RealValueOrQuantityTy = float | int | RealQuantityTy

ConvertableToRealScalarQuantityTy = RealValueOrQuantityTy | str

ParameterValueTy = RealValueOrQuantityTy | str

### Array-like physical quantity type aliases ###

DoubleArrayQuantityTy = PlainQuantity[DoubleArrayTy]
FloatArrayQuantityTy = PlainQuantity[FloatArrayTy]
IntArrayQuantityTy = PlainQuantity[IntArrayTy]
ComplexArrayQuantityTy = PlainQuantity[ComplexArrayTy]

RealArrayQuantityTy = DoubleArrayQuantityTy | FloatArrayQuantityTy | IntArrayQuantityTy

StructArrayQuantityTy = PlainQuantity[StructArrayTy]

DoubleOrStructArrayQuantityTy = PlainQuantity[DoubleOrStructArrayTy]

### Flexible numeric, quantity, and array type aliases ###

QuantityMaybeArrayTy = QuantityTy | DoubleArrayQuantityTy | ComplexArrayQuantityTy
RealQuantityMaybeArrayTy = RealQuantityTy | DoubleArrayQuantityTy
RealFlexTy = float | FloatArrayTy | DoubleArrayTy | int | IntArrayTy | RealQuantityMaybeArrayTy
