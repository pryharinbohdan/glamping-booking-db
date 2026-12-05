from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

from app.core.exceptions import AppException

T = TypeVar("T")
SortOrder = Literal["asc", "desc"]


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_pages: int = Field(ge=0)

    @classmethod
    def create(cls, *, items: list[T], total: int, page: int, page_size: int) -> "PaginatedResponse[T]":
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )


def resolve_sort_column(sort_by: str, allowed_columns: dict[str, Any]) -> Any:
    # Білий список колонок захищає від SQL-ін'єкцій та неіснуючих полів через 422.
    if sort_by not in allowed_columns:
        allowed = ", ".join(sorted(allowed_columns.keys()))
        raise AppException(
            status_code=422,
            code="VALIDATION_ERROR",
            title="Помилка валідації даних",
            detail=f"Неприпустиме поле сортування '{sort_by}'. Дозволені: {allowed}.",
            errors=[
                {
                    "field": "query.sort_by",
                    "message": f"Недозволене значення '{sort_by}'. Дозволені: {allowed}.",
                    "type": "value_error",
                }
            ],
        )
    return allowed_columns[sort_by]
