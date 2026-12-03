"""
元素定位 Prompt - 对应 packages/core/src/ai-model/prompt/llm-locator.ts

提供用于 AI 元素定位的 Prompt 模板。
"""

from .common import bbox_description, get_preferred_language, ModelFamily
from ..locate_coordinates import LOCATE_FIELDS


def system_prompt_to_locate_element(model_family: ModelFamily = None) -> str:
    """
    生成元素定位的系统 Prompt

    Args:
        model_family: 模型系列

    Returns:
        系统 Prompt 字符串
    """
    preferred_language = get_preferred_language()
    bbox_comment = bbox_description(model_family)
    if model_family == "deepseek":
        return (
            "Find the center of the requested UI element in the screenshot. Return only "
            "<｜｜point｜｜>[x,y]<｜｜/point｜｜> using integer values normalized to 0-1000."
        )
    if model_family in LOCATE_FIELDS:
        key, _, length, normalization = LOCATE_FIELDS[model_family]
        shape = "[x,y]" if length == 2 else "[xmin,ymin,xmax,ymax]"
        units = f"normalized to 0-{normalization}" if normalization else "in screenshot pixels"
        return (
            f"Locate the requested UI element. Return a JSON object with {key} as {shape} {units}. "
            f"If it is absent, leave {key} empty and explain why in an errors array in {preferred_language}."
        )
    if model_family in ("qwen2.5-vl", "qwen3-vl", "qwen3", "qwen3.5", "qwen3.6", "qwen4"):
        key = "point" if model_family == "qwen4" else "bbox_2d"
        shape = "[x, y]" if key == "point" else "[xmin, ymin, xmax, ymax]"
        units = "actual screenshot pixels" if model_family == "qwen2.5-vl" else "coordinates normalized to 0-1000"
        return (f"Locate the requested UI element in the supplied screenshot. Return a JSON object "
                f"with {key} as {shape} in {units}. If absent, return an empty {key} array "
                f"and an errors array explaining why in {preferred_language}.")

    return f"""
## Role:
You are an AI assistant that helps identify UI elements.

## Objective:
- Identify elements in screenshots that match the user's description.
- Provide the coordinates of the element that matches the user's description.

## Output Format:
```json
{{
  "bbox": [number, number, number, number],  // {bbox_comment}
  "errors"?: string[]
}}
```

Fields:
* `bbox` is the bounding box of the element that matches the user's description
* `errors` is an optional array of error messages (if any)

For example, when an element is found:
```json
{{
  "bbox": [100, 100, 200, 200],
  "errors": []
}}
```

When no element is found:
```json
{{
  "bbox": [],
  "errors": ["I can see ..., but {{some element}} is not found. Use {preferred_language}."]
}}
```
"""


def find_element_prompt(target_element_description: str) -> str:
    """
    生成查找元素的用户 Prompt

    Args:
        target_element_description: 目标元素描述

    Returns:
        用户 Prompt 字符串
    """
    return f"Find: {target_element_description}"


__all__ = [
    "system_prompt_to_locate_element",
    "find_element_prompt",
]
