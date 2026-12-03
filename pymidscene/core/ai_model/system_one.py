"""Jev System One image requests for grounding and Boolean questions."""

import base64
import io
import json
import uuid
from urllib.parse import urlsplit

import httpx
from PIL import Image

from ... import __version__
from ...shared.env.model_config_manager import ModelConfig
from ...shared.utils import resize_image_base64_to_size


def call_system_one(
    config: ModelConfig,
    state: dict,
    images: dict[str, str],
    questions: dict,
) -> dict:
    if not config.openai_api_key:
        raise ValueError("Jev requires MIDSCENE_*_MODEL_API_KEY")
    url = config.endpoint or f"{config.openai_base_url.rstrip('/')}/systemone"
    openrouter = urlsplit(url).hostname == "openrouter.ai"
    image_state, assets = {}, {}
    for name, encoded in images.items():
        with Image.open(io.BytesIO(base64.b64decode(encoded, validate=True))) as image:
            if image.format not in ("PNG", "JPEG"):
                raise ValueError("Jev requires PNG or JPEG screenshots")
            format_name = image.format.lower()
            scale = max(1, image.width / 1568, image.height / 1568)
            if scale > 1:
                encoded = resize_image_base64_to_size(
                    encoded, max(1, round(image.width / scale)), max(1, round(image.height / scale))
                )
        if len(base64.b64decode(encoded)) > 16 * 1024 * 1024:
            raise ValueError("Jev image exceeds 16 MiB")
        if openrouter:
            image_state[name] = {
                "type": "image_url",
                "image_url": {"url": f"data:image/{format_name};base64,{encoded}"},
            }
        else:
            asset_id = str(uuid.uuid4())
            image_state[name] = asset_id
            assets[asset_id] = {
                "type": "image",
                "format": "png" if format_name == "png" else "jpg",
                "data_base64": encoded,
            }
    body = {
        **(config.extra_body or {}),
        "model": config.model_name,
        "state": {
            **state,
            **image_state,
        },
        "questions": questions,
    }
    if assets:
        body["assets"] = assets
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if len(payload) > 32 * 1024 * 1024:
        raise ValueError("Jev request exceeds the 32 MiB body limit")
    extra = config.openai_extra_config or {}
    headers = {
        **(
            extra.get("defaultHeaders")
            or extra.get("extra_headers")
            or extra.get("extraHeaders")
            or {}
        ),
        "Authorization": f"Bearer {config.openai_api_key}",
        "Content-Type": "application/json",
        "TypeSafe-Danger-Zone-Images": "true",
        "x-midscene-version": __version__,
        "x-midscene-execution-id": str(uuid.uuid4()),
    }
    timeout = config.timeout / 1000 if config.timeout is not None else 120
    with httpx.Client(trust_env=False, timeout=timeout) as client:
        response = client.post(url, content=payload, headers=headers)
        response.raise_for_status()
        result = response.json()
    answers = result.get("answers", {})
    for name, question in questions.items():
        answer = answers.get(name, {})
        if answer.get("type") != question["type"]:
            raise ValueError(f"Missing or invalid Jev answer: {name}")
    usage = result.get("usage") or {}
    input_tokens, output_tokens = usage.get("input_tokens"), usage.get("output_tokens")
    return {
        "content": response.text,
        "answers": answers,
        "usage": {
            "prompt_tokens": input_tokens,
            "completion_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        }
        if isinstance(input_tokens, int) and isinstance(output_tokens, int)
        else None,
    }
