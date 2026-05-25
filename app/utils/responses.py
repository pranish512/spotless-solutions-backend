from typing import Any


def success_response(message: str, data: Any = None) -> dict[str, Any]:
    return {
        "success": True,
        "message": message,
        "data": data,
    }


def list_response(message: str, total: int, page: int, limit: int, items: list[Any]) -> dict[str, Any]:
    return {
        "success": True,
        "message": message,
        "total": total,
        "page": page,
        "limit": limit,
        "items": items,
    }
