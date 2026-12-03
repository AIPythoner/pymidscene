"""HarmonyOS Agent and device constructors."""

from ..core.agent.agent import Agent
from .device import HarmonyDevice
from .hdc import HdcClient


class HarmonyAgent(Agent):
    def __init__(self, device: HarmonyDevice, **options) -> None:
        super().__init__(device, driver_type="harmony", **options)
        self.device = device

    async def launch(self, target: str) -> None:
        await self.device.launch(target)

    async def terminate(self, target: str) -> None:
        await self.device.terminate(target)

    async def run_hdc_shell(self, command: str) -> str:
        return await self.device.run_hdc_shell(command)

    async def back(self) -> None:
        await self.device.back()

    async def home(self) -> None:
        await self.device.home()

    async def recent_apps(self) -> None:
        await self.device.recent_apps()


async def agent_from_hdc_device(
    device_id: str | None = None,
    *,
    hdc_path: str | None = None,
    app_name_mapping: dict[str, str] | None = None,
    **options,
) -> HarmonyAgent:
    if device_id is None:
        targets = await HdcClient(hdc_path).list_targets()
        if not targets:
            raise RuntimeError("No HarmonyOS devices found by HDC")
        device_id = targets[0]
    device = HarmonyDevice(device_id, hdc_path=hdc_path, app_name_mapping=app_name_mapping)
    try:
        await device.connect()
        return HarmonyAgent(device, **options)
    except BaseException:
        await device.destroy()
        raise


__all__ = ["HarmonyAgent", "HarmonyDevice", "HdcClient", "agent_from_hdc_device"]
