"""Client for the Midscene Connect v1 device protocol."""

from .client import ConnectClient, ConnectError, RemoteDevice


async def agent_over_connect_protocol(url: str | None = None, token: str | None = None, **options):
    from ..core.agent.agent import Agent

    device = await RemoteDevice.connect(url, token)
    try:
        contexts = dict(options.pop("ai_contexts", None) or {})
        if device.info.get("description") and "aiAct" not in contexts:
            contexts["aiAct"] = device.info["description"]
        return Agent(device, driver_type="connect", ai_contexts=contexts, **options)
    except BaseException:
        await device.destroy()
        raise


__all__ = ["ConnectClient", "ConnectError", "RemoteDevice", "agent_over_connect_protocol"]
