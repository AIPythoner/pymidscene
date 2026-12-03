"""Serve a Python device over the Midscene Connect protocol (connect-server extra)."""
import asyncio
import base64
import hmac
import inspect
import io
import json
import re
import os
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path
from typing import Callable

from aiohttp import web
from jsonschema import Draft7Validator
from PIL import Image

from .openapi import openapi_description
from .preview import BOUNDARY, CONTENT_TYPE, encode_frame


@dataclass
class CustomAction:
    description: str
    call: Callable
    params: dict = field(default_factory=lambda: {"type": "object", "properties": {}})


@dataclass
class ConnectDevice:
    name: str
    screenshot: Callable
    primitives: dict[str, Callable] = field(default_factory=dict)
    actions: dict[str, CustomAction] = field(default_factory=dict)
    pointer_type: str | None = None
    description: str = ""
    destroy: Callable | None = None
    preview: Callable | None = None


async def _call(callback, *args):
    value = callback(*args)
    return await value if inspect.isawaitable(value) else value


def _action_schema(schema: dict, located: dict, *, allow_locate=False) -> dict:
    """Expand the wire location marker and close object schemas at every level."""
    if allow_locate and schema.get("x-midscene-locate") is True:
        if schema.keys() - {"x-midscene-locate", "description"}:
            raise ValueError("Unexpected keys in Connect location schema")
        return located
    kind = schema.get("type")
    fields = {
        "object": {"properties", "required"},
        "array": {"items", "minItems", "maxItems"},
        "number": {"minimum", "maximum"},
        "integer": {"minimum", "maximum"},
        "string": {"enum", "minLength", "maxLength"},
        "boolean": set(),
    }
    if kind not in fields or schema.keys() - {"type", "description"} - fields[kind]:
        raise ValueError(f"Unsupported Connect parameter schema: {schema}")
    if kind == "array":
        return {**schema, "items": _action_schema(schema["items"], located)}
    if kind == "object":
        props = {name: _action_schema(prop, located) for name, prop in schema["properties"].items()}
        return {**schema, "properties": props, "additionalProperties": False}
    return schema


def _application(device: ConnectDevice, token: str | None):
    schemas = json.loads(
        files("pymidscene.connect").joinpath("primitive-schemas.json").read_text("utf-8")
    )
    if not device.name.strip() or device.pointer_type not in (None, "touch", "mouse"):
        raise ValueError("Connect requires a device name and a valid pointer type")
    primitives = set(device.primitives)
    if primitives - schemas.keys() or not all(map(callable, device.primitives.values())):
        raise ValueError("Invalid Connect input primitives")
    if (
        primitives
        & {"doubleClick", "middleClick", "rightClick", "hover", "longPress", "dragAndDrop"}
        and "tap" not in primitives
    ):
        raise ValueError("Pointer input requires tap")
    keyboard = {"typeText", "keyboardPress", "clearInput"}
    if primitives & (keyboard | {"cursorMove"}) and not keyboard <= primitives:
        raise ValueError("Keyboard input requires typeText, keyboardPress and clearInput")
    if "swipe" in primitives and (
        device.pointer_type is None or (device.pointer_type == "mouse" and "tap" not in primitives)
    ):
        raise ValueError("Swipe requires a pointer type and mouse swipe requires tap")
    if "pinch" in primitives and ("swipe" not in primitives or device.pointer_type != "touch"):
        raise ValueError("Pinch requires a touch swipe")
    info = {
        "protocol": "midscene-connect/1",
        "name": device.name,
        "primitives": [name for name in schemas if name in primitives],
        "actions": [],
    }
    if device.description:
        info["description"] = device.description
    if device.pointer_type:
        info["pointerType"] = device.pointer_type
    if device.preview is not None:
        if not callable(device.preview):
            raise ValueError("Connect preview must be a callable returning an async iterator")
        info["preview"] = True
    validators = {("primitives", k): Draft7Validator(schemas[k]) for k in primitives}
    located = schemas["scroll"]["properties"]["locate"]
    for name, action in device.actions.items():
        if name in schemas or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
            raise ValueError(f"Invalid custom action name: {name}")
        if (
            not action.description.strip()
            or not callable(action.call)
            or action.params.get("type") != "object"
        ):
            raise ValueError(f"Invalid custom action: {name}")
        params = action.params
        schema = _action_schema({**params, "properties": {}}, located)
        schema["properties"] = {
            key: _action_schema(value, located, allow_locate=True)
            for key, value in params["properties"].items()
        }
        if set(params.get("required", ())) - schema["properties"].keys():
            raise ValueError(f"Unknown required parameter in {name}")
        Draft7Validator.check_schema(schema)
        validators["actions", name] = Draft7Validator(schema)
        info["actions"].append({"name": name, "description": action.description, "params": params})

    serial = asyncio.Lock()
    previews: set[asyncio.Task] = set()
    openapi = openapi_description(info, validators, bool(token))

    def error(status, code, message):
        return web.json_response(
            {"code": code, "error": message}, status=status, headers={"Cache-Control": "no-store"}
        )

    async def preview(request):
        response = web.StreamResponse(headers={"Content-Type": CONTENT_TYPE, "Cache-Control": "no-store"})
        task = asyncio.current_task()
        previews.add(task)
        frames = None
        try:
            frames = aiter(await _call(device.preview))
            async for frame in frames:
                part = encode_frame(frame)
                if not response.prepared:
                    await response.prepare(request)
                await response.write(part)
            if not response.prepared:
                raise ValueError("Preview ended without a JPEG frame")
            await response.write_eof(f"--{BOUNDARY}--\r\n".encode("ascii"))
        except ConnectionError:
            pass
        except Exception as exc:
            if not response.prepared:
                return error(500, "PREVIEW_FAILED", str(exc))
            if request.transport is not None:
                request.transport.close()
        finally:
            try:
                if frames is not None and hasattr(frames, "aclose"):
                    await frames.aclose()
            finally:
                previews.discard(task)
        return response

    async def docs(path):
        if path == "openapi.json":
            return web.json_response(openapi)
        if path == "docs":
            raise web.HTTPPermanentRedirect("/api/docs/")
        names = {"swagger-ui.css", "swagger-ui-bundle.js"}
        roots = [Path.cwd() / "node_modules", *map(Path, os.environ.get("NODE_PATH", "").split(os.pathsep))]
        assets = next((root / "swagger-ui-dist" for root in roots if all(
            (root / "swagger-ui-dist" / name).is_file() for name in names
        )), None)
        file = path.removeprefix("docs/")
        if file in names and assets:
            return web.FileResponse(assets / file, headers={"Cache-Control": "max-age=3600"})
        if file == "init.js" and assets:
            return web.Response(
                text="SwaggerUIBundle({url:'/api/openapi.json',dom_id:'#swagger-ui',validatorUrl:null});",
                content_type="application/javascript",
            )
        if file:
            raise web.HTTPNotFound()
        html = (
            '<!doctype html><meta charset="utf-8"><title>Midscene Connect</title>'
            '<link rel="stylesheet" href="swagger-ui.css"><div id="swagger-ui"></div>'
            '<script src="swagger-ui-bundle.js"></script><script src="init.js"></script>'
            if assets else
            '<!doctype html><meta charset="utf-8"><title>Midscene Connect</title>'
            '<h1>Midscene Connect</h1><p><a href="../openapi.json">OpenAPI document</a></p>'
        )
        return web.Response(text=html, content_type="text/html")

    async def route(request):
        path = request.match_info["path"]
        if request.method == "GET" and (path in ("openapi.json", "docs") or path.startswith("docs/")):
            return await docs(path)
        if token and not hmac.compare_digest(
            request.headers.get("Authorization", "").encode(), f"Bearer {token}".encode()
        ):
            response = error(401, "UNAUTHORIZED", "A valid bearer token is required")
            response.headers["WWW-Authenticate"] = "Bearer"
            return response
        if request.method == "GET" and path == "info":
            return web.json_response(info)
        if request.method == "GET" and path == "preview" and device.preview is not None:
            return await preview(request)
        if request.method == "GET" and path in ("size", "screenshot"):
            try:
                raw = await _call(device.screenshot)
                if isinstance(raw, str):
                    raw = base64.b64decode(raw.split(",", 1)[-1], validate=True)
                with Image.open(io.BytesIO(raw)) as image:
                    if image.format not in ("PNG", "JPEG"):
                        raise ValueError("Expected a PNG or JPEG screenshot")
                    frame = {"width": image.width, "height": image.height}
                    if path == "screenshot":
                        data = base64.b64encode(raw).decode("ascii")
                        frame["image"] = f"data:{Image.MIME[image.format]};base64,{data}"
                return web.json_response(frame)
            except Exception as exc:
                return error(500, "INTERNAL_ERROR", str(exc))
        group, _, name = path.partition("/")
        if group not in ("primitives", "actions") or not name:
            return error(404, "NOT_FOUND", f"No route for {request.method} {path}")
        if request.method != "POST":
            return error(405, "METHOD_NOT_ALLOWED", f"{path} only accepts POST")
        validator = validators.get((group, name))
        if validator is None:
            return error(404, "NOT_FOUND", f"Unknown {group}: {name}")
        try:
            body = json.loads((await request.text()).strip() or "{}")
        except web.HTTPRequestEntityTooLarge:
            return error(413, "PAYLOAD_TOO_LARGE", "Request body is too large")
        except ValueError:
            return error(400, "INVALID_REQUEST", "Request body must be JSON")
        invalid = next(validator.iter_errors(body), None)
        if invalid:
            return error(400, "INVALID_REQUEST", invalid.message)
        callback = device.primitives[name] if group == "primitives" else device.actions[name].call
        try:
            async with serial:
                result = await _call(callback, body)
            output = {"ok": True}
            if group == "actions" and result is not None:
                output["result"] = result
            return web.json_response(output)
        except Exception as exc:
            return error(500, "ACTION_FAILED", f"{name} failed: {exc}")

    async def dispatch(request):
        response = await route(request)
        if isinstance(response, web.Response) and request.match_info["path"] not in ("openapi.json", "docs") and not request.match_info["path"].startswith("docs/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    async def close_previews(app):
        tasks = list(previews)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    app = web.Application(client_max_size=1024 * 1024)
    app.router.add_route("*", "/api/{path:.*}", dispatch)
    app.on_shutdown.append(close_previews)
    return app


@asynccontextmanager
async def serve_device(device: ConnectDevice, *, host="127.0.0.1", port=5820, token=None):
    """Yield a Connect URL. Callbacks run on the caller's event loop and receive a wire body."""
    if host not in ("localhost", "127.0.0.1", "::1") and not token:
        raise ValueError("A bearer token is required to serve a non-loopback address")
    runner = web.AppRunner(_application(device, token), handler_cancellation=True)
    try:
        await runner.setup()
        await web.TCPSite(runner, host, port).start()
        bound_port = runner.addresses[0][1]
        yield f"http://{'[' + host + ']' if ':' in host else host}:{bound_port}"
    finally:
        try:
            await runner.cleanup()
        finally:
            if device.destroy:
                await _call(device.destroy)
