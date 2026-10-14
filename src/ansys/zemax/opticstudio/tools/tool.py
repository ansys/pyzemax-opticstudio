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

"""Base tool object and associated logic."""

from functools import reduce
import logging
from threading import Event, Thread
import time
from typing import ClassVar

from rich.progress import Progress

from .. import Quantity
from ..enums.logs import ActionSystemStatusLogVerbosity
from ..enums.tools import ToolType
from ..results.outputs.base import BaseExecMetadata
from ..results.outputs.tools import ToolOutput
from ..task import Task
from ..utilities import net
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import timed_op
from ..utilities.net import get_zosapi_symbol
from ..utilities.strings import indent
from ..utilities.units import to_quantity

logger = logging.getLogger(__name__)


class Tool(Task):
    """A representation of a tool from the ZOS-API."""

    _action_severity: ClassVar[ActionSystemStatusLogVerbosity] = ActionSystemStatusLogVerbosity.MajorValueChanges

    def __init__(self, tool_type: ToolType, opsys=None, defer_sview_init=False):
        """Initialize the tool.

        Parameters
        ----------
        tool_type : :class:`.ToolType`
            The type of tool to initialize.

        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to associate with this tool.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        defer_sview_init : bool
            Whether to defer the initialization of the settings view.

            Default: False
        """
        tool_type.verify_version()
        super().__init__(opsys=opsys)

        self.__tool_type = tool_type
        interface = self.opsys.TheSystem.Tools
        if nested_interface := tool_type.nested_tools_interface:
            interface = reduce(getattr, nested_interface.split("."), interface)
        self.__TheTool = getattr(interface, tool_type.opener_method)()
        if not self.TheTool:
            raise RuntimeError(
                f"Unable to open a new '{self.tool_type.name}' instance. Ensure you have closed "
                "any other tools which may be blocking this one before continuing."
            )

        if not defer_sview_init:
            self._initialize(self.TheTool, has_interface=True)

    @property
    def default_name(self) -> str:
        """Default name of the tool."""
        return self.tool_type.name

    @property
    def tool_type(self) -> ToolType:
        """The tool type."""
        return self.__tool_type

    @property
    @net.raise_if_disconnected
    def TheTool(self):
        """The underlying ZOS-API tool object.

        Type: Derivative of base ``ZOSAPI.Tools.ISystemTool``
        """
        return self.__TheTool

    def close(self):
        """Close the tool instance."""
        super().close()
        if self.is_open:
            self.TheTool.Close()
            self.settings_view._cleanup()
            self._is_open = False

    def _run_with_timeout_progress(self, timeout: RealQuantityTy) -> tuple[RealQuantityTy, object]:
        start_time = time.time()
        execution_complete = Event()
        duration: RealQuantityTy | None = None
        rstat: object | None = None
        error: BaseException | None = None

        def run_tool():
            nonlocal duration, error, rstat

            try:
                rstat = self.TheTool.RunAndWaitWithTimeout(timeout.m)
            except BaseException as exc:
                error = exc
            finally:
                duration = Quantity(time.time() - start_time, "s")
                execution_complete.set()

        def show_countdown():
            with Progress(transient=True) as bar:
                prog_task = bar.add_task(f"Running {self.tool_type.name}", total=timeout.m)

                while True:
                    elapsed = min(time.time() - start_time, timeout.m)
                    bar.update(
                        prog_task,
                        completed=elapsed,
                        description=f"Running {self.tool_type.name}",
                        refresh=True,
                    )

                    if execution_complete.wait(0.5) or elapsed >= timeout.m:
                        break

                elapsed = min(time.time() - start_time, timeout.m)
                bar.update(
                    prog_task,
                    completed=elapsed,
                    description=f"Running {self.tool_type.name}",
                    refresh=True,
                )

        tool_thread = Thread(target=run_tool, name=f"{self.tool_type.name}-tool-runner")
        progress_thread = Thread(target=show_countdown, name=f"{self.tool_type.name}-progress")

        tool_thread.start()
        progress_thread.start()

        tool_thread.join()
        progress_thread.join()

        if error is not None:
            raise error

        if duration is None or rstat is None:
            raise RuntimeError(f"Execution of {self.tool_type.name} tool did not return a valid timeout status.")

        return duration, rstat

    def _base_run(self, show_progress: bool, **kwargs) -> BaseExecMetadata:
        from ..launcher import get_zos

        opsys_name = self.opsys.name
        with self.temp_settings(lock=True, **kwargs):
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug(
                    "Running a %s on system '%s', with the following settings:\n%s",
                    self.name,
                    opsys_name,
                    indent(self.settings_view),
                )
            else:
                logger.info("Running a %s on system '%s'", self.name, opsys_name)

            self._cache_settings()

            if show_progress:
                start_time = time.time()
                success = self.TheTool.Run()
                if success:
                    with Progress(transient=True) as bar:
                        prog_task = bar.add_task(f"Running {self.tool_type.name}", total=100)

                        prev_progress = 0
                        while self.TheTool.IsRunning:
                            progress = int(self.TheTool.Progress)
                            if progress > prev_progress:
                                bar.update(prog_task, completed=progress, refresh=True)
                                prev_progress = progress

                        bar.update(prog_task, completed=100)

                success = self.TheTool.Succeeded
                self.TheTool.WaitForCompletion()
                end_time = time.time()

                dur = Quantity(end_time - start_time, "s")
            else:
                dur, success = timed_op(lambda: self.TheTool.RunAndWaitForCompletion())

            if not success:
                raise RuntimeError(
                    f"Execution of {self.tool_type.name} tool, on system '{opsys_name}', failed "
                    f"with message: {self.TheTool.ErrorMessage}"
                )

            logger.info(f"{self.tool_type.name} on system '{opsys_name}' completed in {dur:.3f~#P}")
            if status := self.TheTool.Status:
                logger.warning(
                    "%s tool execution, on system '%s', resulted in the message:\n\t%s",
                    self.name,
                    opsys_name,
                    status,
                )

        self.opsys._auto_check_status(severity=self._action_severity)

        zos = get_zos()
        return BaseExecMetadata(
            zos_version=zos.version,
            zos_license=zos.license_type.name,
            lens_file=self.opsys.filepath,
            system_title=self.opsys.title,
            system_author=self.opsys.author,
            system_descr=self.opsys.description,
            exec_time=dur,
        )

    def _base_run_with_timeout(
        self,
        timeout: ConvertableToRealScalarQuantityTy,
        show_progress: bool,
        expect_finite_completion: bool = True,
        **kwargs,
    ) -> BaseExecMetadata:
        from ..launcher import get_zos

        qtimeout = to_quantity(timeout, "s")
        if qtimeout.m <= 0:
            raise ValueError(f"Timeout must be a positive quantity, got {qtimeout:~#P}")

        opsys_name = self.opsys.name
        with self.temp_settings(lock=True, **kwargs):
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug(
                    f"Running a {self.name} on system '{opsys_name}', with a timeout of {qtimeout:.3f~#P}, "
                    f"and the following settings:\n{indent(self.settings_view)}",
                )
            else:
                logger.info(f"Running a {self.name} on system '{opsys_name}', with a timeout of {qtimeout:.3f~#P}")

            self._cache_settings()

            if show_progress:
                dur, rstat = self._run_with_timeout_progress(qtimeout)
            else:
                dur, rstat = timed_op(lambda: self.TheTool.RunAndWaitWithTimeout(qtimeout.m))

            if rstat == get_zosapi_symbol("Tools.RunStatus.Completed"):
                logger.info(f"{self.tool_type.name} on system '{opsys_name}' completed in {dur:.3f~#P}")
            elif rstat == get_zosapi_symbol("Tools.RunStatus.FailedToStart"):
                msg = f"Execution of {self.tool_type.name} tool, on system '{opsys_name}', failed to start!"
                if errmsg := str(self.TheTool.ErrorMessage):
                    msg += f" Message: {errmsg}"
                raise RuntimeError(msg)
            elif rstat == get_zosapi_symbol("Tools.RunStatus.TimedOut"):
                if expect_finite_completion:
                    logger.warning(
                        f"Execution of {self.tool_type.name} tool, on system '{opsys_name}', "
                        f"timed out after {qtimeout:.3f~#P}."
                    )
                else:
                    logger.info(
                        f"Execution of {self.tool_type.name} tool, on system '{opsys_name}', "
                        f"ran for {qtimeout:.3f~#P} before being stopped due to specified timeout."
                    )
            self.TheTool.Cancel()
            self.TheTool.WaitForCompletion()

            if status := self.TheTool.Status:
                logger.warning(
                    "%s tool execution, on system '%s', resulted in the message:\n\t%s",
                    self.name,
                    opsys_name,
                    status,
                )

        self.opsys._auto_check_status(severity=self._action_severity)

        zos = get_zos()
        return BaseExecMetadata(
            zos_version=zos.version,
            zos_license=zos.license_type.name,
            lens_file=self.opsys.filepath,
            system_title=self.opsys.title,
            system_author=self.opsys.author,
            system_descr=self.opsys.description,
            exec_time=dur,
        )

    @Task._wraps_run
    def run(self, name: str | None = None, *, show_progress: bool = False, **kwargs):
        """Execute the tool, and wait for completion, using settings specified via keyword arguments.

        Any settings specified here will be reset to their values prior to this method call on
        completion. To keep setting values, use the :meth:`.Tool.settings` method, or the
        corresponding properties of the tool class you instantiated.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the output object returned by this method.

            Default: None

        kwargs : Keyword Arguments
            The settings to use for this tool execution, specified as keyword arguments.

        Returns
        -------
        output : :class:`.ToolOutput`
            An output for the tool execution.
        """
        meta = self._base_run(show_progress=show_progress, **kwargs)
        return ToolOutput(self.tool_type, meta, name=name)
