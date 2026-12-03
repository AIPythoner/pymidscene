"""Execute one Gherkin scenario using the Agent's action and assertion APIs."""

import re

_STEP = re.compile(r"(given|when|then|and|but)\s+(.+)", re.I)
_SCENARIO = re.compile(r"scenario:\s*(.*)", re.I)
_PREFIXES = {
    "given": "Set up this precondition: ",
    "when": "Perform this user action: ",
    "then": "Verify that ",
}


async def run_gherkin_scenario(agent, scenario: str, *, context=None, **options) -> None:
    steps: list[tuple[int, str, str, str]] = []
    header = False
    effective = None
    for number, raw in enumerate(scenario.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith(("#", "@")):
            continue
        if _SCENARIO.fullmatch(line):
            if header or steps:
                raise ValueError(
                    f"Expected a single Scenario header before the steps at line {number}"
                )
            header = True
            continue
        match = _STEP.fullmatch(line)
        if not match:
            raise ValueError(f"Unsupported Gherkin content at line {number}: {line}")
        keyword, text = match[1].lower(), match[2].strip()
        if keyword in _PREFIXES:
            effective = keyword
        if effective is None:
            raise ValueError(
                f"{match[1]} at line {number} requires a preceding Given, When or Then"
            )
        steps.append((number, effective, text, line))
    if not steps:
        raise ValueError("A Gherkin scenario requires at least one step")

    options = {**options, "use_cache": False}
    if context is not None:
        options["context"] = context
    assert_kwargs = {"context": context} if context is not None else {}
    for number, effective, text, line in steps:
        prompt = _PREFIXES[effective] + text
        try:
            if effective == "then":
                await agent.ai_assert(prompt, **assert_kwargs)
            elif await agent.ai_act(prompt, **options) is False:
                raise RuntimeError("Agent did not complete the requested action")
        except Exception as exc:
            raise RuntimeError(f"Gherkin step failed at line {number}: {line}. {exc}") from exc
