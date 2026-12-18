from math import ceil
from typing import Any, TypeVar

T = TypeVar("T")


class PaginationService:
    @staticmethod
    def paginated_response(
        items: list[T], total: int, page: int, page_size: int
    ) -> dict[str, Any]:
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }
