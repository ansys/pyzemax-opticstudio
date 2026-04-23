"""Tests for ownership reference helpers."""

import pytest

from ansys.zemax.opticstudio.utilities.refs import get_owning_opsys


class _RecursiveStringObject:
    def __str__(self):
        # Intentionally call get_owning_opsys again to emulate recursive formatting hazards.
        return str(get_owning_opsys(self))


def test_get_owning_opsys_error_message_avoids_recursive_stringification():
    obj = _RecursiveStringObject()

    with pytest.raises(AttributeError, match=r"Could not find an 'opsys' attribute on object of type"):
        get_owning_opsys(obj)
