"""Async transport for the OpenHarmony HDC executable."""

import asyncio
import json
import os
import re
import shlex
from pathlib import Path


class HdcClient:
    def __init__(
        self, hdc_path: str | None = None, device_id: str | None = None, timeout: float = 30
    ) -> None:
        hdc_home = os.environ.get("HDC_HOME")
        self.path = hdc_path or (str(Path(hdc_home) / "hdc") if hdc_home else "hdc")
        self.device_id = device_id
        self.timeout = timeout
        self._lock = asyncio.Lock()

    async def exec(self, *args: str) -> str:
        target = ["-t", self.device_id] if self.device_id else []
        async with self._lock:
            try:
                process = await asyncio.create_subprocess_exec(
                    self.path,
                    *target,
                    *args,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                )
            except FileNotFoundError as exc:
                raise RuntimeError(f"HDC executable {self.path!r} was not found") from exc
            try:
                output, _ = await asyncio.wait_for(process.communicate(), self.timeout)
            except BaseException:
                if process.returncode is None:
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                await process.communicate()
                raise
        result = output.decode("utf-8", errors="replace").strip()
        if process.returncode or result.startswith("[Fail]"):
            raise RuntimeError(f"HDC {args[0]} failed: {result}")
        return result

    async def list_targets(self) -> list[str]:
        output = await self.exec("list", "targets")
        return [
            line.strip()
            for line in output.splitlines()
            if line.strip() and not line.startswith("[")
        ]

    async def shell(self, command: str) -> str:
        return await self.exec("shell", command)

    async def checked_shell(self, *args: str) -> str:
        output = await self.shell(shlex.join(args))
        if re.search(r"error:|unknownoperation|operationfailed|illegalargs", output, re.I):
            raise RuntimeError(f"HDC {args[0]} failed: {output}")
        return output

    async def ui_input(self, operation: str, *args: str) -> None:
        await self.checked_shell("uitest", "uiInput", operation, *args)

    async def resolve_ability(self, bundle: str) -> tuple[str, str]:
        output = await self.checked_shell("bm", "dump", "-n", bundle)
        try:
            info, _ = json.JSONDecoder().raw_decode(output[output.index("{") :])
        except (ValueError, TypeError) as exc:
            raise RuntimeError(f"Cannot parse bundle information for {bundle}") from exc
        modules = info.get("hapModuleInfos", [])
        preferred_names = {
            name for name in (info.get("entryModuleName"), info.get("mainEntry")) if name
        }
        preferred = [m for m in modules if {m.get("name"), m.get("moduleName")} & preferred_names]
        entries = preferred + [
            m for m in modules if m not in preferred and m.get("moduleType") in (1, "entry")
        ]
        other = [m for m in modules if m not in entries]
        for group, resolve in (
            (entries, _declared_ability),
            (entries, _launcher_ability),
            (other, _launcher_ability),
            (other, _declared_ability),
        ):
            for module in group:
                name = module.get("moduleName") or module.get("name")
                ability = resolve(module)
                if name and ability:
                    return ability, name
        raise RuntimeError(f"Cannot find a launchable ability for {bundle}")


def _declared_ability(module: dict) -> str | None:
    declared = module.get("mainElementName") or module.get("mainAbility")
    if not declared:
        return None

    def matches(name: str) -> bool:
        return name == declared or name.endswith(f".{declared}") or declared.endswith(f".{name}")

    abilities = module.get("abilityInfos", [])
    for ability in abilities:
        if ability.get("name") and matches(ability["name"]):
            return ability["name"]
    if abilities or any(
        matches(ext["name"]) for ext in module.get("extensionInfos", []) if ext.get("name")
    ):
        return None
    return declared


def _launcher_ability(module: dict) -> str | None:
    actions = {"action.system.home", "ohos.want.action.home"}
    for ability in module.get("abilityInfos", []):
        if any(
            "entity.system.home" in skill.get("entities", [])
            and actions.intersection(skill.get("actions", []))
            for skill in ability.get("skills", [])
        ):
            return ability.get("name")
    return None
