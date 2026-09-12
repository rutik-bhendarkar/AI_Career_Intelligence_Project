"""Small response serializers that avoid exposing ORM internals or password hashes."""

from __future__ import annotations

from typing import Any

from fastapi.encoders import jsonable_encoder
from sqlalchemy.inspection import inspect


def serialize(value: Any) -> Any:
    if isinstance(value, list): return [serialize(item) for item in value]
    try:
        mapper = inspect(value)
    except Exception:
        return jsonable_encoder(value)
    if not hasattr(mapper, "mapper"):
        return jsonable_encoder(value)
    return jsonable_encoder({column.key: getattr(value, column.key) for column in mapper.mapper.column_attrs if column.key != "password_hash"})


def user_response(user: Any) -> dict[str, Any]:
    data = serialize(user)
    data["profile"] = serialize(user.profile) if user.profile else None
    return data
