"""Map validated point and closed-box model coordinates into screenshot pixels."""
import math
import re

from ...shared.utils import js_round


def pixel_location(
    values, width, height, *, normalized_by=None, offset=(0, 0), half_open=False, rounding=True,
):
    if not isinstance(values, list) or len(values) not in (2, 4):
        raise ValueError("Expected a point or a four-coordinate rectangle")
    if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
        raise ValueError("Location coordinates must be finite numbers")
    sizes = [width, height] * (len(values) // 2)
    pixels = []
    for value, size in zip(values, sizes):
        limit = size - (not half_open) if normalized_by is None else normalized_by
        if not 0 <= value <= limit:
            raise ValueError(f"Location coordinate {value} exceeds [0, {limit}]")
        pixels.append(value if normalized_by is None else value * size / normalized_by)

    def clamp(x, size):
        return max(0, min(x, size - 1))

    dx, dy = offset
    if len(pixels) == 2:
        x, y = (clamp(js_round(v), s) for v, s in zip(pixels, sizes))
        center = (x + dx, y + dy)
        return {
            "left": max(0, center[0] - 3.5),
            "top": max(0, center[1] - 3.5),
            "width": 8,
            "height": 8,
        }, center
    left, top, right, bottom = pixels
    if right < left or bottom < top or (half_open and (left == right or top == bottom)):
        raise ValueError("Invalid rectangle coordinate order")

    def midpoint(start, end):
        center = start + (end - start + (not half_open)) / 2
        if not rounding:
            return center
        center = js_round(center)
        low, high = math.ceil(start), math.ceil(end) - 1 if half_open else math.floor(end)
        return min(max(center, low), high) if low <= high else center

    center = (clamp(midpoint(left, right), width) + dx, clamp(midpoint(top, bottom), height) + dy)
    mapped = [js_round(v) if rounding else v for v in pixels]
    if half_open:
        left, top, right, bottom = (max(0, min(v, s)) for v, s in zip(mapped, sizes))
    else:
        left, top, right, bottom = (clamp(v, s) for v, s in zip(mapped, sizes))
    return {
        "left": left + dx,
        "top": top + dy,
        "width": right - left + (not half_open),
        "height": bottom - top + (not half_open),
    }, center


# Family-specific fields from v1.19.0 locate adapters.
LOCATE_FIELDS = {
    "ant-ling": ("point", ("point",), 2, 1000),
    "step": ("point_2d", ("point_2d", "point"), 2, 1000),
    "tencent-hy": ("box_2d", ("box_2d",), 4, 1000),
    "kimi": ("point", ("point",), 2, 1),
    "kimi3": ("point", ("point",), 2, 1),
    "gpt-5": ("bbox", ("bbox",), 4, None),
    "gpt-6": ("bbox", ("bbox",), 4, None),
}
_DEEPSEEK_POINT = re.compile(r"\s*<(?:｜｜|\|)point(?:｜｜|\|)>(.*?)<(?:｜｜|\|)/point(?:｜｜|\|)>\s*", re.S)


def parse_family_location(family: str, content: str, response, width: int, height: int, offset: tuple):
    if family == "deepseek":
        match = _DEEPSEEK_POINT.fullmatch(content)
        coordinates = list(map(int, re.findall(r"\d+", match[1]))) if match else []
        count, normalization = 2, 1000
    else:
        key, aliases, count, normalization = LOCATE_FIELDS[family]
        coordinates = next((response[name] for name in aliases if name in response), None) if isinstance(response, dict) else None
        if isinstance(coordinates, str):
            import json

            coordinates = json.loads(coordinates)
        if family in ("kimi", "kimi3") and isinstance(coordinates, list) and any(
            isinstance(value, (float, int)) and value > 1 for value in coordinates
        ):
            normalization = None
    if not isinstance(coordinates, list) or len(coordinates) != count:
        raise ValueError(f"Invalid {family} location")
    return pixel_location(
        coordinates, width, height, normalized_by=normalization, offset=offset,
        half_open=family in ("gpt-5", "gpt-6"),
    )
