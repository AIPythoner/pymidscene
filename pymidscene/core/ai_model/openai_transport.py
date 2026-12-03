"""Wire conversions for OpenAI Chat Completions and Responses."""

import json
from collections.abc import Iterable


def responses_input(messages: list[dict]) -> list[dict]:
    result = []
    for message in messages:
        content = message["content"]
        if isinstance(content, list):
            if message["role"] == "assistant":
                content = "".join(part["text"] for part in content if part["type"] == "text")
            else:
                content = [
                    {"type": "input_text", "text": part["text"]}
                    if part["type"] == "text"
                    else {
                        "type": "input_image",
                        "image_url": part["image_url"]["url"],
                        "detail": part["image_url"].get("detail", "high"),
                    }
                    for part in content
                ]
        result.append({"role": message["role"], "content": content})
    return result


def parse_responses(body: dict) -> dict:
    if body.get("status") != "completed":
        detail = (body.get("error") or {}).get("message") or (
            body.get("incomplete_details") or {}
        ).get("reason")
        raise RuntimeError(
            f"Responses request {body.get('status')}: {detail or 'response did not complete'}"
        )
    content = "".join(
        part["text"]
        for item in body["output"]
        if item["type"] == "message"
        for part in item["content"]
        if part["type"] == "output_text"
    )
    if not content:
        raise RuntimeError("empty content from AI model")
    usage = body.get("usage")
    if usage:
        usage = {
            "prompt_tokens": usage.get("input_tokens"),
            "completion_tokens": usage.get("output_tokens"),
            "total_tokens": usage.get("total_tokens"),
            "prompt_tokens_details": usage.get("input_tokens_details"),
            "completion_tokens_details": usage.get("output_tokens_details"),
        }
    return {"content": content, "usage": usage, "raw_response": body}


def _json_events(lines: Iterable[str]) -> Iterable[dict]:
    data = []
    for line in lines:
        if line.startswith("data:"):
            data.append(line.removeprefix("data:").lstrip(" "))
        elif not line and data:
            message = "\n".join(data)
            if message == "[DONE]":
                return
            yield json.loads(message)
            data.clear()
    if data and data != ["[DONE]"]:
        yield json.loads("\n".join(data))


def read_openai_stream(lines: Iterable[str], *, use_responses: bool) -> dict:
    chunks, reasoning = [], []
    usage = None
    for event in _json_events(lines):
        if use_responses:
            kind = event.get("type")
            if kind in ("response.completed", "response.failed", "response.incomplete"):
                return event["response"]
            if kind == "error":
                raise RuntimeError(event.get("message", "Responses stream failed"))
            continue
        if event.get("error"):
            raise RuntimeError(event["error"].get("message", "Chat Completions stream failed"))
        if event.get("usage") is not None:
            usage = event["usage"]
        for choice in event.get("choices", []):
            if choice.get("index", 0) != 0:
                continue
            delta = choice.get("delta", {})
            chunks.append(delta.get("content") or "")
            reasoning.append(delta.get("reasoning_content") or delta.get("reasoning") or "")
    if use_responses:
        raise RuntimeError("Responses stream ended without a terminal event")
    return {
        "choices": [
            {
                "message": {
                    "content": "".join(chunks),
                    "reasoning_content": "".join(reasoning),
                }
            }
        ],
        "usage": usage,
    }
