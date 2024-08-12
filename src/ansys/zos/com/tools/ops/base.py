"""Generic tools launchers and executors."""

from ...enums.tools import ToolType
from ...opsys import NsqSystem, SeqSystem
from ..tool import Tool


class Tools:
    """An interface through which to open and run tools on an optical system."""

    # TODO (sjr) Add a constructor which takes opsys as an argument, then implement overloads
    #            for open, run which are non-static and will use self.opsys.

    @staticmethod
    def open(tool_type: ToolType | str, opsys: SeqSystem | NsqSystem | str = None):
        """Open a new tool of the specified type.

        Use :meth:`.Tool.close` to close the returned tool object once you
        are finished with it. Alternatively, and the recommended way, call this
        method in a context-managed scope to do this automatically, e.g.:

        .. code:: python

            with opsys.tools.open("NSCRayTrace") as tracer:
                out_no_pol = tracer.run(rayfile=f"{opsys.name}_no_pol", use_pol=False)
                out_pol = tracer.run(rayfile=f"{opsys.name}_pol", use_pol=True)

            # On exit from the with block, the NSC Ray Trace tool will
            # automatically be closed and resources cleaned up

        .. note::

            This is a generic, catch-all method for opening any tool type; returning
            a base :class:`.Tool` instance. If a specific method exists for the tool
            type you need, then you may prefer to use that as you will then get a more
            tailored API for that tool. For example, to open a NSC Ray Trace tool you
            could call :meth:`.ZOS.tools.open_nsc_ray_trace` instead of calling this method
            with the corresponding type specified.

        Parameters
        ----------
        tool_type : :class:`.ToolType` | str
            The type of tool to open.

        opsys : :class:`.SeqSystem` | :class:`.NsqSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.Tool`
            The newly instantiated tool object.
        """
        return Tool(tool_type, opsys=opsys)

    @classmethod
    def run(cls, tool_type: ToolType | str, opsys: SeqSystem | NsqSystem | str = None, **kwargs):
        """Execute a new tool of the specified type, with settings given via keyword arguments.

        .. note::

            This is a generic, catch-all method for running any tool type. If a specific method
            exists for the tool type you need, then you may prefer to use that as you will then
            get a more tailored API for that tool. For example, to run a NSC Ray Trace tool you
            could call :meth:`.ZOS.tools.run_nsc_ray_trace` instead of calling this method with the
            corresponding type specified.

        Parameters
        ----------
        tool_type : :class:`.ToolType` | str
            The type of tool to open.

        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        kwargs : Keyword Arguments
            Settings to pass to the tool before execution.
        """
        return cls.open(tool_type, opsys=opsys).run(**kwargs)
