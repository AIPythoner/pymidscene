"""Generate an OpenAPI 3.1 document for a device's declared Connect surface."""


def openapi_description(info: dict, validators: dict, secured: bool) -> dict:
    def json_response(schema: dict, description: str = "OK") -> dict:
        return {"description": description, "content": {"application/json": {"schema": schema}}}

    strings = {"type": "string"}
    dimensions = {axis: {"type": "number"} for axis in ("width", "height")}
    error = json_response(
        {
            "type": "object",
            "properties": {"code": strings, "error": strings},
            "required": ["error", "code"],
        },
        "Error",
    )

    def responses(properties: dict, required: list[str]) -> dict:
        return {
            "200": json_response(
                {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                }
            ),
            "default": error,
        }

    paths = {
        "/api/info": {
            "get": {
                "summary": "Device description, supported primitives and custom actions",
                "responses": {"200": json_response({"type": "object"}), "default": error},
            }
        },
        "/api/screenshot": {
            "get": {
                "summary": "Capture the current screen",
                "responses": responses(
                    {"image": strings, **dimensions}, ["image", "width", "height"]
                ),
            }
        },
        "/api/size": {
            "get": {
                "summary": "Screen size in screenshot pixels",
                "responses": responses(dimensions, ["width", "height"]),
            }
        },
    }
    if info.get("preview"):
        paths["/api/preview"] = {
            "get": {
                "summary": "Live JPEG preview",
                "responses": {
                    "200": {
                        "description": "MJPEG stream",
                        "content": {
                            "multipart/x-mixed-replace": {
                                "schema": {"type": "string", "format": "binary"}
                            },
                        },
                    },
                    "default": error,
                },
            }
        }
    actions = {action["name"]: action["description"] for action in info["actions"]}
    for (group, name), validator in validators.items():
        paths[f"/api/{group}/{name}"] = {
            "post": {
                "tags": [group],
                "summary": actions.get(name, name),
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {"schema": validator.schema},
                    },
                },
                "responses": responses({"ok": {"type": "boolean"}, "result": {}}, ["ok"]),
            }
        }
    spec_info = {"title": f"{info['name']} · Midscene Connect", "version": info["protocol"]}
    if info.get("description"):
        spec_info["description"] = info["description"]
    document = {"openapi": "3.1.0", "info": spec_info, "paths": paths}
    if secured:
        document["components"] = {
            "securitySchemes": {"bearer": {"type": "http", "scheme": "bearer"}}
        }
        document["security"] = [{"bearer": []}]
    return document
