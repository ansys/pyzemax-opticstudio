import pytest

import ansys.zemax.opticstudio as zmx


@pytest.fixture(
    scope="package",
    params=(
        "Sequential/Objectives/Double Gauss 28 degree field.zmx",
        "Non-sequential/Miscellaneous/Lens in lens.zmx",
    ),
)
def sys_for_tools(zos_conn, request):
    """Fixture yielding a system loaded from a sample file.

    This has a "package" level scope meaning it can be shared across any tool
    test in this directory. A sequence of sample files is provided in the params
    of the fixture, resulting in any tool test (which uses this fixture) being
    executed for each sample file automatically.
    """
    zos_conn.load_sample(request.param)
    opsys: zmx.typing.SeqSystem | zmx.typing.NscSystem = zos_conn.primary_system

    yield opsys
