import uuid
from datetime import datetime, timezone
from typing import Annotated, Generic, Literal, Optional, TypeVar

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

# Shared vocabulary used by every module (CV, risk engine, dashboard).
Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "INSUFFICIENT_DATA"]
SEVERITY_LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL", "INSUFFICIENT_DATA")
SEVERITY_RANK = {"INSUFFICIENT_DATA": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_utc(value: datetime) -> datetime:
    """Naive datetimes are treated as UTC; aware ones are converted to UTC."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


UTCDateTime = Annotated[datetime, AfterValidator(to_utc)]
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:\-]+$")]


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


class StoredModel(BaseModel):
    """Base for documents read back from MongoDB (ignores Mongo's internal _id)."""

    model_config = ConfigDict(extra="ignore")


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    skip: int


def date_range(field: str, start: Optional[datetime], end: Optional[datetime]) -> dict:
    condition = {}
    if start is not None:
        condition["$gte"] = to_utc(start)
    if end is not None:
        condition["$lte"] = to_utc(end)
    return {field: condition} if condition else {}
