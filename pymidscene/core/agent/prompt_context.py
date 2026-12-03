"""Formatting shared with v1.19.0 prompts and persisted cache keys."""

CONTEXT_KEYS = frozenset(
    (
        "default",
        "aiAct",
        "aiTap",
        "aiRightClick",
        "aiMiddleClick",
        "aiDoubleClick",
        "aiHover",
        "aiInput",
        "aiKeyboardPress",
        "aiScroll",
        "aiPinch",
        "aiLongPress",
        "aiClearInput",
        "aiLocate",
        "aiQuery",
        "aiBoolean",
        "aiNumber",
        "aiString",
        "aiAsk",
        "aiAssert",
        "aiWaitFor",
    )
)


def with_context(prompt: str, context: str | None, *, locate: bool = False) -> str:
    text = context.strip() if context else ""
    if not text:
        return prompt
    if locate:
        prompt = f"<LOCATE_TARGET>\n{prompt}\n</LOCATE_TARGET>"
    return f"<CONTEXT>\n{text}\n</CONTEXT>\n\n{prompt}"
