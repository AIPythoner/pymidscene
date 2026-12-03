"""Render local Test badges and serve the badge endpoint."""

import asyncio
import html
import re

_CACHE = "public, max-age=86400, s-maxage=86400"


def _count(value, name: str) -> int:
    text = str(value)
    significant = text.lstrip("0") or "0"
    if re.fullmatch(r"[0-9]+", text) is None or len(significant) > 7:
        raise ValueError(f"{name} must be an integer between 0 and 9999999")
    return int(significant)


def badge(pass_count, fail_count, skipped=0, style="flat", theme="light") -> tuple[str, str]:
    passed, failed, skipped = (
        _count(value, name)
        for name, value in (("pass", pass_count), ("fail", fail_count), ("skipped", skipped))
    )
    if style not in ("flat", "large", "card") or theme not in ("light", "dark"):
        raise ValueError("Choose flat, large or card and a light or dark theme")
    labels = [f"{passed} passed", f"{failed} failed"]
    colors = ["#2da44e", "#cf222e" if failed else "#57606a"]
    if skipped:
        labels.append(f"{skipped} skipped")
        colors.append("#57606a")
    title = "Midscene Test: " + ", ".join(labels)
    if style == "card":
        height, width = 60, max(240, 72 + sum(12 + len(label) * 7 for label in labels))
        background, foreground = (
            ("#0d1117", "#e6edf3") if theme == "dark" else ("#ffffff", "#24292f")
        )
        rate = passed / (passed + failed) * 100 if passed + failed else 0
        rate_label = f"{rate:.0f}%" if rate in (0, 100) else f"{min(99.9, max(0.1, rate)):.1f}%"
        body = (
            f'<rect width="{width}" height="{height}" fill="{background}"/>'
            f'<text x="12" y="22" font-size="14" font-weight="bold" fill="{foreground}">Midscene Test</text>'
            f'<text x="{width - 12}" y="22" text-anchor="end" fill="{foreground}">{rate_label}</text>'
            f'<text x="12" y="43" fill="{foreground}">{" · ".join(labels)}</text>'
        )
        total = passed + failed + skipped
        offset = 0.0
        for count, color in zip((passed, failed, skipped), ("#2da44e", "#cf222e", "#57606a")):
            length = width * count / total if total else 0
            body += (
                f'<rect x="{offset:.2f}" y="56" width="{length:.2f}" height="4" fill="{color}"/>'
            )
            offset += length
    else:
        height, padding = (20, 6) if style == "flat" else (28, 9)
        widths = [len(label) * 7 + 2 * padding for label in ("E2E", *labels)]
        width = sum(widths)
        offset, pieces = 0, []
        for label, color, length in zip(("E2E", *labels), ("#3a4953", *colors), widths):
            pieces.append(f'<rect x="{offset}" width="{length}" height="{height}" fill="{color}"/>')
            pieces.append(
                f'<text x="{offset + padding}" y="{height / 2 + 4}" fill="white">{html.escape(label)}</text>'
            )
            offset += length
        body = "".join(pieces)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{title}"><title>{title}</title>'
        f'<g font-family="Verdana,Geneva,sans-serif" font-size="11">{body}</g></svg>'
    )
    return svg, f'"py1-{style}-{theme}-{passed}-{failed}-{skipped}"'


def badge_app():
    from aiohttp import web

    async def render(request):
        try:
            svg, etag = badge(
                request.query.get("pass"),
                request.query.get("fail"),
                request.query.get("skipped", "0"),
                request.query.get("style", "flat"),
                request.query.get("theme", "light"),
            )
        except ValueError as exc:
            return web.Response(text=str(exc), status=400, headers={"Cache-Control": "no-store"})
        headers = {
            "Cache-Control": _CACHE,
            "ETag": etag,
            "X-Content-Type-Options": "nosniff",
            "Access-Control-Allow-Origin": "*",
        }
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=304, headers=headers)
        return web.Response(text=svg, content_type="image/svg+xml", headers=headers)

    app = web.Application()
    app.router.add_get("/e2e", render)
    return app


async def serve_badges(port: int) -> None:
    from aiohttp import web

    runner = web.AppRunner(badge_app())
    try:
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", port).start()
        print(f"http://127.0.0.1:{runner.addresses[0][1]}/e2e?pass=0&fail=0", flush=True)
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
