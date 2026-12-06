from typing import Type

from pydantic import BaseModel

from app.models.common import Page


async def paginate(collection, query: dict, model: Type[BaseModel], sort_field: str, limit: int, skip: int) -> Page:
    total = await collection.count_documents(query)
    cursor = collection.find(query, {"_id": 0}).sort(sort_field, -1).skip(skip).limit(limit)
    items = [model.model_validate(doc) for doc in await cursor.to_list(length=limit)]
    return Page(items=items, total=total, limit=limit, skip=skip)


async def count_by(collection, field: str, match: dict | None = None) -> dict:
    pipeline = ([{"$match": match}] if match else []) + [{"$group": {"_id": f"${field}", "count": {"$sum": 1}}}]
    rows = await collection.aggregate(pipeline).to_list(length=None)
    return {row["_id"]: row["count"] for row in rows}
