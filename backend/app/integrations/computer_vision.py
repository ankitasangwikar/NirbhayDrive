"""Intake adapter for Shreya's Computer Vision module.

The CV module (YOLO etc.) runs separately and PUSHES its results to
POST /api/detections. This file only validates and normalises that payload;
the backend does not run any detection model.

Accepted payload shapes:
  1. one detection object            {...}
  2. a list of detection objects     [{...}, {...}]
  3. a batch envelope                {"detections": [{...}, ...]}
"""
from typing import Any

from fastapi.exceptions import RequestValidationError
from pydantic import TypeAdapter, ValidationError

from app.models.detection import DetectionCreate

MAX_BATCH_SIZE = 500
_list_adapter = TypeAdapter(list[DetectionCreate])


def parse_cv_payload(payload: Any) -> list[DetectionCreate]:
    if isinstance(payload, dict) and "detections" in payload:
        if set(payload) != {"detections"}:
            _fail("Batch envelope may only contain the 'detections' key", ("body",))
        items = payload["detections"]
        loc_prefix = ("body", "detections")
    elif isinstance(payload, list):
        items, loc_prefix = payload, ("body",)
    elif isinstance(payload, dict):
        items, loc_prefix = [payload], None
    else:
        _fail("Body must be a detection object, a list of detections, or {'detections': [...]}", ("body",))

    if not isinstance(items, list) or not items:
        _fail("At least one detection is required", loc_prefix or ("body",))
    if len(items) > MAX_BATCH_SIZE:
        _fail(f"A batch can contain at most {MAX_BATCH_SIZE} detections", loc_prefix or ("body",))

    try:
        return _list_adapter.validate_python(items)
    except ValidationError as exc:
        errors = []
        for err in exc.errors(include_url=False, include_context=False):
            loc = tuple(err["loc"])
            loc = ("body",) + loc[1:] if loc_prefix is None else loc_prefix + loc
            errors.append({**err, "loc": loc})
        raise RequestValidationError(errors)


def _fail(message: str, loc: tuple) -> None:
    raise RequestValidationError([{"loc": loc, "msg": message, "type": "value_error"}])
