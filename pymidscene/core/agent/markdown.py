"""Load instructions and direct image references from a Markdown document."""

import asyncio
import base64
import io
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import httpx
from PIL import Image

_CODE = re.compile(
    r"(^\s*(?:`{3,}|~{3,})[^\n]*\n.*?^\s*(?:`{3,}|~{3,})\s*$|`[^`\n]*`)", re.M | re.S
)
_IMAGE = re.compile(r'!\[[^\]\n]*\]\(\s*(?:<([^<>\n]+)>|([^\s)]+))(?:\s+["\'][^\n]*?["\'])?\s*\)')
_LINKED_IMAGE = re.compile(r"!\[[^\]\n]*\]\[[^\]\n]*\]")
_IMAGE_BYTES = 16 * 1024 * 1024


async def _image_source(raw: str, directory: Path) -> str:
    parts = urlsplit(raw)
    if parts.scheme in ("http", "https"):
        async with httpx.AsyncClient(follow_redirects=True, max_redirects=3, timeout=20) as client:
            async with client.stream("GET", raw) as response:
                response.raise_for_status()
                data = bytearray()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > _IMAGE_BYTES:
                        raise ValueError("Markdown reference image exceeds 16 MiB")
    elif parts.scheme == "data":
        header, sep, encoded = raw.partition(",")
        if not sep or header not in ("data:image/png;base64", "data:image/jpeg;base64"):
            raise ValueError("Expected a PNG or JPEG image data URL")
        data = base64.b64decode(encoded, validate=True)
    else:
        target = Path(unquote(raw))
        if not target.is_absolute() and parts.scheme:
            raise ValueError("Markdown images require a file path, HTTP(S) URL, or image data URL")
        path = directory / target
        if path.stat().st_size > _IMAGE_BYTES:
            raise ValueError("Markdown reference image exceeds 16 MiB")
        data = await asyncio.to_thread(path.read_bytes)
    if len(data) > _IMAGE_BYTES:
        raise ValueError("Markdown reference image exceeds 16 MiB")
    with Image.open(io.BytesIO(data)) as image:
        if image.format not in ("PNG", "JPEG"):
            raise ValueError("Markdown references must be PNG or JPEG")
        mime = Image.MIME[image.format]
        image.verify()
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


async def load_markdown(path: str | Path) -> tuple[str, list[dict]]:
    source = Path(path)
    text = await asyncio.to_thread(source.read_text, encoding="utf-8")
    references = []

    def replace(match):
        name = f"参考图片-{len(references) + 1:03d}"
        references.append((name, match[1] or match[2]))
        return name

    parts = _CODE.split(text)
    for index in range(0, len(parts), 2):
        if _LINKED_IMAGE.search(parts[index]):
            raise ValueError("Use direct Markdown image references with an explicit URL or path")
        parts[index] = _IMAGE.sub(replace, parts[index])
    if len(references) > 20:
        raise ValueError("A Markdown workflow can include up to 20 reference images")
    content = []
    total_bytes = 0
    for name, url in references:
        data_url = await _image_source(url, source.parent)
        total_bytes += len(data_url)
        if total_bytes > 32 * 1024 * 1024:
            raise ValueError("Encoded Markdown reference images exceed 32 MiB")
        content.extend(
            (
                {"type": "text", "text": name},
                {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
            )
        )
    return "".join(parts), content
