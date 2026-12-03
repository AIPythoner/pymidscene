"""Command-line entry for local Connect devices and remote actions."""
import argparse
import asyncio
import json
import os
import runpy
import sys
from pathlib import Path

from .client import ConnectError, RemoteDevice


async def run_cli(argv):
    parser = argparse.ArgumentParser(prog="pymidscene connect")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("module", type=Path, help="Python file defining device = ConnectDevice(...)")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=5820)
    serve.add_argument("--token", default=os.getenv("MIDSCENE_CONNECT_TOKEN"))
    for name in ("info", "primitive", "action"):
        command = commands.add_parser(name)
        command.add_argument("--url")
        command.add_argument("--token")
        if name != "info":
            command.add_argument("name")
            command.add_argument("params", nargs="?", default="{}", help="JSON parameter object")
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            try:
                from .server import ConnectDevice, serve_device
            except ImportError as exc:
                raise ValueError("Install pymidscene[connect-server] to serve a device") from exc
            device = runpy.run_path(str(args.module)).get("device")
            if not isinstance(device, ConnectDevice):
                raise ValueError("Device module must define device = ConnectDevice(...)")
            async with serve_device(device, host=args.host, port=args.port, token=args.token) as url:
                print(url, flush=True)
                await asyncio.Event().wait()
        else:
            remote = await RemoteDevice.connect(args.url, args.token)
            try:
                if args.command == "info":
                    result = remote.info
                else:
                    params = json.loads(args.params)
                    if not isinstance(params, dict):
                        raise ValueError("Expected a JSON parameter object")
                    if args.command == "primitive":
                        result = await remote.call_primitive(args.name, **params)
                    else:
                        result = await remote.call_action(args.name, params)
                print(json.dumps(result, ensure_ascii=False))
            finally:
                await remote.destroy()
        return 0
    except (ConnectError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
