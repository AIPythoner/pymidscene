import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from .runner import Node


@asynccontextmanager
async def js_nodes(module):
    """Import local JS Node definitions. One host shares module state across calls."""
    proc = await asyncio.create_subprocess_exec(
        "node",
        str(Path(__file__).with_name("js-host.cjs")),
        str(Path(module).resolve()),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=16 * 1024 * 1024,
    )
    lock = asyncio.Lock()

    async def response():
        line = await proc.stdout.readline()
        if not line:
            raise RuntimeError("JavaScript node host closed without a response")
        message = json.loads(line)
        if "error" in message:
            raise ValueError(message["error"])
        return message

    def handler(name):
        async def run(data, resource):
            async with lock:
                if proc.returncode is not None:
                    raise RuntimeError("JavaScript node host has stopped")
                try:
                    proc.stdin.write(json.dumps({"name": name, "params": data}).encode() + b"\n")
                    await proc.stdin.drain()
                    return (await response()).get("result")
                except asyncio.CancelledError:
                    if proc.returncode is None:
                        proc.kill()
                    await proc.wait()
                    raise

        return run

    try:
        definitions = (await response())["nodes"]
        yield {d["name"]: Node(handler(d["name"]), d.get("stringInputKey")) for d in definitions}
    finally:
        proc.stdin.close()
        try:
            await asyncio.wait_for(proc.wait(), timeout=5)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
