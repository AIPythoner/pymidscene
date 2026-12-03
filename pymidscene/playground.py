"""Serve the Midscene Playground frontend with a local Python Agent."""

import asyncio
import os
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import asdict, is_dataclass
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import web

from .cli.platform import platform_agent
from .recorder import Recorder, interact, interaction_names
from .shared.env.model_config_manager import ModelConfigManager

_SETUP_FIELDS = {
    "web": ("url", "URL"),
    "android": ("deviceId", "ADB device ID"),
    "harmony": ("deviceId", "HDC device ID"),
    "computer": ("displayId", "Display ID"),
    "ios": ("wdaBaseUrl", "WebDriverAgent URL"),
    "connect": ("url", "Connect URL"),
}
_AI_METHODS = {
    "aiAct": "ai_act",
    "aiAsk": "ai_ask",
    "aiLocate": "ai_locate",
    "aiAssert": "ai_assert",
    "aiBoolean": "ai_boolean",
    "aiNumber": "ai_number",
    "aiString": "ai_string",
    "aiTap": "ai_tap",
    "aiHover": "ai_hover",
    "aiDoubleClick": "ai_double_click",
    "aiRightClick": "ai_right_click",
    "aiInput": "ai_input",
    "aiQuery": "ai_query",
}
_PROMPT_ACTIONS = {
    "Tap": "aiTap",
    "Hover": "aiHover",
    "DoubleClick": "aiDoubleClick",
    "RightClick": "aiRightClick",
    "Input": "aiInput",
}


def find_frontend(path: Path | None) -> Path:
    if path is not None:
        paths = [path]
    else:
        roots = [
            Path.cwd() / "node_modules",
            *map(Path, os.environ.get("NODE_PATH", "").split(os.pathsep)),
        ]
        paths = [root / "@midscene" / "playground" / "static" for root in roots]
    for directory in paths:
        if (directory / "index.html").is_file() and (directory / "static").is_dir():
            return directory.resolve()
    raise ValueError(
        "Install @midscene/playground@1.19.0 or pass its static directory with --frontend"
    )


def _json_error(message: str, status: int):
    return web.json_response({"error": message}, status=status)


@web.middleware
async def _local_requests(request, handler):
    try:
        host = urlsplit(f"http://{request.host}")
        origin = request.headers.get("Origin")
        if host.hostname not in ("localhost", "127.0.0.1", "::1"):
            return _json_error("Playground requires a loopback Host", 403)
        if origin and origin != f"{request.scheme}://{request.host}":
            return _json_error("Playground requires a same-origin request", 403)
        if (
            request.method == "POST"
            and request.can_read_body
            and request.content_type != "application/json"
        ):
            return _json_error("Playground expects JSON", 415)
        response = await handler(request)
    except (ValueError, KeyError, TypeError) as exc:
        response = _json_error(str(exc), 400)
    except (RuntimeError, OSError) as exc:
        response = _json_error(str(exc), 500)
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Cache-Control"] = "no-store"
    return response


def create_app(
    platform: str, target: dict, frontend: Path, *, headed: bool = False
) -> web.Application:
    session = None
    core = None
    model_config = None
    active_task = None
    active_id = None
    lock = asyncio.Lock()
    server_id = uuid.uuid4().hex
    reports: dict[str, Path] = {}
    recorder = None
    recording = False

    def session_info():
        return {
            "connected": core is not None,
            "displayName": platform.title(),
            "setupState": "ready" if core is not None else "required",
            "metadata": {"platformId": platform},
        }

    def runtime_info():
        return {
            "platformId": platform,
            "title": f"PyMidscene {platform.title()} Playground",
            "interface": {"type": platform, "description": platform.title()},
            "preview": {
                "kind": "screenshot",
                "screenshotPath": "/screenshot",
                "capabilities": [
                    {"kind": "screenshot", "label": "Screenshot polling", "live": False}
                ],
            },
            "executionUxHints": [],
            "metadata": {
                "sessionConnected": core is not None,
                "setupState": session_info()["setupState"],
            },
        }

    async def close_session():
        nonlocal session, core, recording
        handle, session, core = session, None, None
        recording = False
        if handle:
            await handle.__aexit__(None, None, None)

    async def open_session(options):
        nonlocal session, core
        await close_session()
        handle = platform_agent(platform, options, headed=headed, name="playground")
        agent = await handle.__aenter__()
        session, core = handle, getattr(agent, "agent", agent)
        if model_config is not None:
            core.model_config_manager = ModelConfigManager(model_config)

    async def on_shutdown(app):
        if active_task:
            active_task.cancel()
            await asyncio.gather(active_task, return_exceptions=True)
        async with lock:
            await close_session()

    async def session_route(request):
        if request.method == "GET":
            return web.json_response(session_info())
        if lock.locked():
            return _json_error("An action is in progress", 409)
        async with lock:
            if request.method == "DELETE":
                await close_session()
            else:
                values = await request.json()
                key, _ = _SETUP_FIELDS[platform]
                options = dict(target)
                if values.get(key):
                    options[key] = values[key]
                await open_session(options)
        return web.json_response({"session": session_info(), "runtimeInfo": runtime_info()})

    async def session_setup(request):
        key, label = _SETUP_FIELDS[platform]
        field = {"key": key, "label": label, "type": "text", "required": platform == "web"}
        if key in target:
            field["defaultValue"] = str(target[key])
        return web.json_response(
            {"title": f"Connect {platform.title()}", "fields": [field], "targets": []}
        )

    async def interface_info(request):
        result = runtime_info()["interface"]
        if core:
            result["size"] = await core.interface.get_size()
            result["actionTypes"] = interaction_names(core.interface)
        return web.json_response(result)

    async def screenshot(request):
        if core is None:
            return _json_error("No active session", 409)
        data = await core.interface.screenshot()
        if not data.startswith("data:"):
            mime = "image/png" if data.startswith("iVBOR") else "image/jpeg"
            data = f"data:{mime};base64,{data}"
        return web.json_response({"screenshot": data, "timestamp": round(time.time() * 1000)})

    async def manual_interaction(request):
        if core is None:
            return _json_error("No active session", 409)
        if lock.locked():
            return _json_error("An action is in progress", 409)
        event = await request.json()
        async with lock:
            await interact(core, event)
            if recording:
                recorder.append(event)
        return web.json_response({})

    async def execute(request):
        nonlocal active_task, active_id
        if core is None:
            return _json_error("No active session", 409)
        params = await request.json()
        action = _PROMPT_ACTIONS.get(params.get("type"), params.get("type"))
        request_id = str(params.get("requestId") or uuid.uuid4().hex)
        if action not in _AI_METHODS:
            return _json_error(f"Unknown action type: {action}", 400)
        if lock.locked():
            return _json_error("Another action is in progress", 409)
        async with lock:
            prompt = params.get("prompt")
            action_params = params.get("params") or {}
            if prompt is None:
                locate = action_params.get("locate", {})
                prompt = locate.get("prompt") if isinstance(locate, dict) else locate
            if not isinstance(prompt, str) or not prompt.strip():
                return _json_error("A text prompt is required", 400)
            options = {}
            if action == "aiAssert":
                options["keep_raw_response"] = True
            if action == "aiInput":
                options["text"] = str(action_params.get("value", ""))
            if action in {
                "aiLocate",
                "aiTap",
                "aiHover",
                "aiInput",
                "aiDoubleClick",
                "aiRightClick",
            }:
                if isinstance(params.get("deepLocate"), bool):
                    options["deep_locate"] = params["deepLocate"]
            result, error, report = None, None, None
            active_id = request_id
            active_task = asyncio.create_task(getattr(core, _AI_METHODS[action])(prompt, **options))
            try:
                result = await active_task
                if is_dataclass(result):
                    result = asdict(result)
            except asyncio.CancelledError:
                if not active_task.cancelled():
                    raise
                error = "Action cancelled"
            except Exception as exc:
                error = str(exc)
            finally:
                active_id = active_task = None
            if file := core.save_report():
                path = Path(file).resolve()
                report_id = uuid.uuid4().hex
                reports[report_id] = path
                report = {
                    "id": report_id,
                    "url": f"/reports/{report_id}",
                    "bytes": path.stat().st_size,
                    "format": "single-html",
                }
        return web.json_response(
            {
                "requestId": request_id,
                "result": result,
                "error": error,
                "report": report,
                "dump": None,
                "reportHTML": None,
            }
        )

    async def cancel(request):
        body = await request.json() if request.can_read_body else {}
        if active_task and body.get("requestId", active_id) == active_id:
            active_task.cancel()
        return web.json_response({"ok": True})

    async def config(request):
        nonlocal model_config
        if lock.locked():
            return _json_error("An action is in progress", 409)
        data = (await request.json()).get("aiConfig")
        if not isinstance(data, dict):
            return _json_error("aiConfig is required and must be an object", 400)
        if data:
            manager = ModelConfigManager(data)
            manager.get_model_config("default")
            model_config = data
            if core:
                core.model_config_manager = manager
        return web.json_response({"status": "ok", "message": "AI configuration validated"})

    async def recorder_start(request):
        nonlocal recorder, recording
        if not core:
            return _json_error("No active session", 409)
        session_id = (await request.json()).get("sessionId")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("sessionId is required")
        recorder = Recorder(session_id)
        recording = True
        return web.json_response(
            {"ok": True, "supported": True, "source": "studio-preview", "platformId": platform}
        )

    async def recorder_stop(request):
        nonlocal recording
        async with lock:
            recording = False
        return web.json_response({"ok": True})

    async def recorder_events(request):
        events = recorder.events if recorder else []
        start = max(0, int(request.query.get("since", 0)))
        enriched = []
        event_types = {
            "Tap": "click",
            "DoubleClick": "click",
            "RightClick": "click",
            "Input": "input",
            "TypeText": "input",
            "KeyboardPress": "keydown",
            "Scroll": "scroll",
        }
        for index, event in enumerate(events[start:], start):
            enriched.append(
                {
                    **event,
                    "type": event_types.get(event["actionType"], "click"),
                    "hashId": f"python-{recorder.session_id}-{index}",
                    "elementRect": {key: event[key] for key in ("x", "y") if key in event},
                }
            )
        return web.json_response({"events": enriched, "nextIndex": len(events)})

    async def recorder_export(request):
        if recorder is None:
            return _json_error("No recording", 404)
        return web.json_response(
            recorder.export(),
            headers={"Content-Disposition": "attachment; filename=recording.json"},
        )

    async def report_response(request):
        path = reports.get(request.match_info["id"])
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path)

    async def index(request):
        return web.FileResponse(frontend / "index.html")

    async def status(request):
        return web.json_response({"status": "ok", "id": server_id})

    async def runtime(request):
        return web.json_response(runtime_info())

    async def targets(request):
        return web.json_response([])

    async def progress(request):
        return web.json_response({"executionDump": None})

    async def actions(request):
        return web.json_response([])

    async def recorder_capabilities(request):
        return web.json_response(
            {"supported": core is not None, "source": "studio-preview", "platformId": platform}
        )

    app = web.Application(middlewares=[_local_requests])
    app.add_routes(
        [
            web.get("/status", status),
            web.get("/runtime-info", runtime),
            web.get("/session/setup", session_setup),
            web.get("/session/targets", targets),
            web.get("/session", session_route),
            web.post("/session", session_route),
            web.delete("/session", session_route),
            web.get("/interface-info", interface_info),
            web.get("/screenshot", screenshot),
            web.post("/interact", manual_interaction),
            web.post("/execute", execute),
            web.post("/cancel", cancel),
            web.get("/task-progress/{request_id}", progress),
            web.post("/action-space", actions),
            web.post("/config", config),
            web.get("/reports/{id}", report_response),
            web.post("/recorder/start", recorder_start),
            web.post("/recorder/stop", recorder_stop),
            web.get("/recorder/events", recorder_events),
            web.get("/recorder/export", recorder_export),
            web.get("/recorder/capabilities", recorder_capabilities),
            web.get("/", index),
            web.get("/index.html", index),
        ]
    )
    if (frontend / "favicon.ico").is_file():

        async def favicon(request):
            return web.FileResponse(frontend / "favicon.ico")

        app.router.add_get("/favicon.ico", favicon)
    app.router.add_static("/static/", frontend / "static")
    app.on_shutdown.append(on_shutdown)
    return app


@asynccontextmanager
async def serve_playground(
    platform: str, target: dict, *, port: int = 5800, frontend=None, headed=False
):
    app = create_app(platform, target, find_frontend(frontend), headed=headed)
    runner = web.AppRunner(app, handler_cancellation=True)
    try:
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", port).start()
        yield f"http://127.0.0.1:{runner.addresses[0][1]}"
    finally:
        await runner.cleanup()


async def run_server(platform: str, target: dict, *, port: int, frontend=None, headed=False):
    async with serve_playground(
        platform, target, port=port, frontend=frontend, headed=headed
    ) as address:
        print(address, flush=True)
        await asyncio.Event().wait()
