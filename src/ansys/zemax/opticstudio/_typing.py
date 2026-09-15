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

"""Internal typing extensions for help with backwards compatibility."""

try:
    # Prefer stdlib when available
    from typing import Self
except ImportError:  # python < 3.11
    from typing_extensions import Self

try:
    # Use backport implementation to support TypeVar(default=...) consistently
    from typing_extensions import TypeVar
except ImportError:
    from typing import TypeVar

__all__ = ["Self", "TypeVar"]
