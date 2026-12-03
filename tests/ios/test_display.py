import httpx
import pytest

from pymidscene.ios.device import IOSDevice, IOSDeviceOpt
from pymidscene.webdriver.client import WebDriverError


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "applied,geometry,ok",
    [
        (True, {"displayId": 4, "screenSize": {"width": 800, "height": 600}, "scale": 2}, True),
        (False, {}, False),
        (True, {"displayId": 3, "screenSize": {"width": 800, "height": 600}, "scale": 2}, False),
        (True, {"displayId": 4, "screenSize": {"width": 0, "height": 600}, "scale": 2}, False),
        (True, {"displayId": 4, "scale": 2}, False),
    ],
)
async def test_selected_display(fake_wda, ios_client, applied, geometry, ok):
    settings = {"currentDisplayId": 4, "enforceCustomSnapshots": applied}
    fake_wda.on(
        "POST", r"/appium/settings$", lambda _: httpx.Response(200, json={"value": settings})
    )
    fake_wda.on("GET", r"/wda/screen$", lambda _: httpx.Response(200, json={"value": geometry}))
    device = IOSDevice(IOSDeviceOpt(wda_display_id=4), client=ios_client)
    try:
        if ok:
            await device.connect()
            assert await device.get_size() == {"width": 800, "height": 600, "dpr": 2}
            assert fake_wda.calls_for("POST", "/appium/settings")[-1][2] == {
                "settings": {"currentDisplayId": 4, "enforceCustomSnapshots": True}
            }
        else:
            with pytest.raises(WebDriverError):
                await device.connect()
            assert ios_client.session_id is None
        assert not fake_wda.calls_for("GET", "/window/")
    finally:
        await device.destroy()


@pytest.mark.asyncio
async def test_current_wda_requires_screen_size(connected_ios_client, fake_wda):
    fake_wda.on(
        "GET",
        r"/status$",
        lambda _: httpx.Response(200, json={"value": {"build": {"version": "8.4.0"}}}),
    )
    with pytest.raises(WebDriverError, match="must return screenSize"):
        await connected_ios_client.get_display_size()
