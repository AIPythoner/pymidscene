"""Manage the lifetime of an isolated local Xvfb display."""

import asyncio
import shutil
import sys


async def stop_xvfb(process: asyncio.subprocess.Process) -> None:
    if process.returncode is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:
        return
    try:
        await asyncio.wait_for(process.wait(), timeout=3)
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()


async def start_xvfb(
    width: int = 1280, height: int = 720
) -> tuple[str, asyncio.subprocess.Process]:
    executable = shutil.which("Xvfb")
    if sys.platform != "linux" or executable is None:
        raise RuntimeError("Install Xvfb on Linux to create a virtual desktop")
    if not all(type(value) is int and 0 < value <= 16384 for value in (width, height)):
        raise ValueError("Xvfb width and height must be integers between 1 and 16384")
    process = await asyncio.create_subprocess_exec(
        executable,
        "-displayfd",
        "1",
        "-screen",
        "0",
        f"{width}x{height}x24",
        "-nolisten",
        "tcp",
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        assert process.stdout is not None
        number = (await asyncio.wait_for(process.stdout.readline(), timeout=10)).strip()
        if not number.isdigit():
            raise RuntimeError("Xvfb did not initialize a display")
        return f":{number.decode('ascii')}", process
    except BaseException:
        await stop_xvfb(process)
        raise
