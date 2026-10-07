# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
