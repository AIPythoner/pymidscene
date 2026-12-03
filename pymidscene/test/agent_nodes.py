"""Register Agent methods for native Test documents using the file's Agent resource."""
import asyncio
from dataclasses import asdict, is_dataclass

from .runner import Node


def agent_nodes(platform: str | None = None) -> dict[str, Node]:
    methods = {
        "aiAct": "ai_act",
        "aiAsk": "ai_ask",
        "aiAssert": "ai_assert",
        "aiBoolean": "ai_boolean",
        "aiDoubleClick": "ai_double_click",
        "aiHover": "ai_hover",
        "aiInput": "ai_input",
        "aiLocate": "ai_locate",
        "aiNumber": "ai_number",
        "aiQuery": "ai_query",
        "aiRightClick": "ai_right_click",
        "aiString": "ai_string",
        "aiTap": "ai_tap",
        "aiWaitFor": "ai_wait_for",
    }
    option_names = {
        "cacheable": "use_cache",
        "context": "context",
        "deepLocate": "deep_locate",
        "deepThink": "deep_think",
        "effort": "effort",
        "mode": "mode",
        "inputStrategy": "input_strategy",
        "keyboardTypeDelay": "keyboard_type_delay",
        "timeoutMs": "timeout_ms",
        "checkIntervalMs": "check_interval_ms",
    }

    def method_node(name, method):
        async def run(params, resource):
            core = getattr(resource, "agent", resource)
            fields = {"prompt", "options"}
            if name == "aiInput":
                fields.add("value")
            if name == "aiAssert":
                fields.add("message")
            if params.keys() - fields:
                raise ValueError(f"Unsupported fields for {name}: {params.keys() - fields}")
            prompt = params["prompt"]
            if not isinstance(prompt, str):
                raise ValueError(f"{name} requires a text prompt")
            raw_options = params.get("options", {})
            options = {option_names[k]: v for k, v in raw_options.items()}
            if options.get("deep_think") == "unset":
                del options["deep_think"]
            if name == "aiAssert" and "message" in params:
                options["message"] = params["message"]
            if name == "aiInput":
                options["text"] = str(params["value"])
            value = await getattr(core, method)(prompt, **options)
            if (
                name in ("aiInput", "aiTap", "aiHover", "aiRightClick", "aiDoubleClick")
                and value is False
            ):
                raise RuntimeError(f"{name} failed: {prompt}")
            return {"data": asdict(value) if is_dataclass(value) else value}

        return Node(run, None if name == "aiInput" else "prompt")

    async def set_context(params, resource):
        getattr(resource, "agent", resource).set_ai_context(params["target"], params.get("context"))

    async def wait(params, resource):
        ms = params["duration"] * {"ms": 1, "s": 1000, "min": 60_000}[params.get("unit", "ms")]
        if ms <= 0:
            raise ValueError("wait duration must be positive")
        await asyncio.sleep(ms / 1000)

    async def run_gherkin(params, resource):
        core = getattr(resource, "agent", resource)
        options = {option_names[k]: v for k, v in params.get("options", {}).items()}
        if options.get("deep_think") == "unset":
            options.pop("deep_think")
        await core.run_gherkin_scenario(params["scenario"], **options)

    async def run_action(params, resource):
        core = getattr(resource, "agent", resource)
        output = await core.call_action_in_action_space(params["name"], params.get("params"))
        return {"data": output}

    nodes = {
        **{name: method_node(name, method) for name, method in methods.items()},
        "setAIContext": Node(set_context),
        "wait": Node(wait),
        "runGherkinScenario": Node(run_gherkin, "scenario"),
        "action": Node(run_action),
    }
    if platform in ("android", "ios", "harmony"):
        async def launch(params, resource):
            uri = params["uri"]
            await resource.launch(uri)
            return {"summary": f"Launched {uri}"}

        nodes["launch"] = Node(launch, "uri")
    if platform == "harmony":
        async def terminate(params, resource):
            uri = params["uri"]
            await resource.terminate(uri)
            return {"summary": f"Terminated {uri}"}

        async def run_hdc_shell(params, resource):
            command = params["command"]
            if not isinstance(command, str) or not command.strip():
                raise ValueError("A nonempty shell command is required")
            if command.lstrip().split(maxsplit=1)[0].lower() == "hdc":
                raise ValueError("Pass the shell command without an hdc prefix")
            stdout = await resource.run_hdc_shell(command)
            return {
                "summary": f"Executed HDC shell command ({len(stdout)} stdout characters)",
                "data": {"stdout": stdout},
            }

        def system_action(name, method):
            async def invoke(params, resource):
                if params:
                    raise ValueError(f"{name} does not accept parameters")
                await getattr(resource, method)()
                return {"summary": f"Triggered Harmony {name}"}

            return Node(invoke)

        nodes.update(
            terminate=Node(terminate, "uri"), runHdcShell=Node(run_hdc_shell, "command"),
            back=system_action("back", "back"), home=system_action("home", "home"),
            recentApps=system_action("recentApps", "recent_apps"),
        )
    return nodes
