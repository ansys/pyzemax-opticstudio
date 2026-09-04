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

"""Null non-sequential object type."""

from dataclasses import dataclass

from ..enums import NscObjectType
from .nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class NullObjectData(NscObjectData):
    """Data associated with a null non-sequential object."""

    _obj_type = NscObjectType.NullObject

    _exclude_from_auto_str = ("material",)


class NullObject(NscObject[NullObjectData]):
    """A null non-sequential object type."""

    data_class_type = NullObjectData

    _api_data_name = "NullObject"
