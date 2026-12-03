"""Local and remote desktop Agent constructors."""

import os
import sys

from ..core.agent.agent import Agent
from .local import ComputerDevice, DisplayInfo
from .rdp import RDPDevice
from .xvfb import start_xvfb, stop_xvfb


class ComputerAgent(Agent):
    def __init__(self, device: ComputerDevice | RDPDevice, **options) -> None:
        super().__init__(device, driver_type="computer", **options)
        self.device = device


async def agent_for_computer(
    *,
    display_id: str | None = None,
    display: str | None = None,
    use_xvfb: bool | None = None,
    xvfb_width: int = 1280,
    xvfb_height: int = 720,
    keyboard_type_delay: float = 0,
    input_strategy: str = "legacy",
    **options,
) -> ComputerAgent:
    process = None
    if use_xvfb or (
        use_xvfb is None and sys.platform == "linux" and not (display or os.environ.get("DISPLAY"))
    ):
        display, process = await start_xvfb(xvfb_width, xvfb_height)
    try:
        device = ComputerDevice(
            display_id=display_id,
            display=display,
            keyboard_type_delay=keyboard_type_delay,
            input_strategy=input_strategy,
        )
        device._xvfb = process
        await device.connect()
        return ComputerAgent(device, **options)
    except BaseException:
        if process is not None:
            await stop_xvfb(process)
        raise


async def agent_for_rdp_computer(
    host: str,
    *,
    helper_path: str | None = None,
    connection_options: dict | None = None,
    **options,
) -> ComputerAgent:
    device = RDPDevice(host, helper_path=helper_path, **(connection_options or {}))
    try:
        await device.connect()
        return ComputerAgent(device, **options)
    except BaseException:
        await device.destroy()
        raise


agent_from_computer = agent_for_computer

__all__ = [
    "ComputerAgent",
    "ComputerDevice",
    "DisplayInfo",
    "RDPDevice",
    "agent_for_computer",
    "agent_for_rdp_computer",
    "agent_from_computer",
]
