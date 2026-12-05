from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import Unit


def _strip_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _reject_explicit_null(value: object, field_label: str) -> object:
    if value is None:
        raise ValueError(f"Поле '{field_label}' не може бути порожнім (null).")
    return value


class LocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    region: str
    address: str
    description: str | None
    is_active: bool
    created_at: datetime


class LocationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    region: str = Field(min_length=2, max_length=150)
    address: str = Field(min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("name", "region", "address")
    @classmethod
    def clean_required(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Значення занадто коротке.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class LocationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    region: str | None = Field(default=None, min_length=2, max_length=150)
    address: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("name", "region", "address", "is_active")
    @classmethod
    def forbid_null(cls, value: object, info) -> object:
        return _reject_explicit_null(value, info.field_name)

    @field_validator("name", "region", "address")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    base_price_per_night: Decimal
    capacity: int
    description: str | None
    is_active: bool
    created_at: datetime


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    base_price_per_night: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    capacity: int = Field(ge=1, le=50)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Назва категорії занадто коротка.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class CategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    base_price_per_night: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    capacity: int | None = Field(default=None, ge=1, le=50)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("name", "base_price_per_night", "capacity", "is_active")
    @classmethod
    def forbid_null(cls, value: object, info) -> object:
        return _reject_explicit_null(value, info.field_name)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class UnitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    location_id: int
    category_id: int
    name: str
    description: str | None
    image_path: str
    is_active: bool
    created_at: datetime
    location: LocationResponse
    category: CategoryResponse
    # Поля попереднього розрахунку (заповнюються, коли передані check_in_date та check_out_date).
    check_in_date: date | None = None
    check_out_date: date | None = None
    nights: int | None = None
    estimated_total: Decimal | None = None
    is_available: bool | None = None

    @classmethod
    def from_unit(
        cls,
        unit: Unit,
        *,
        check_in_date: date | None = None,
        check_out_date: date | None = None,
        nights: int | None = None,
        estimated_total: Decimal | None = None,
        is_available: bool | None = None,
    ) -> "UnitResponse":
        return cls(
            id=unit.id,
            location_id=unit.location_id,
            category_id=unit.category_id,
            name=unit.name,
            description=unit.description,
            image_path=unit.image_path,
            is_active=unit.is_active,
            created_at=unit.created_at,
            location=LocationResponse.model_validate(unit.location),
            category=CategoryResponse.model_validate(unit.category),
            check_in_date=check_in_date,
            check_out_date=check_out_date,
            nights=nights,
            estimated_total=estimated_total,
            is_available=is_available,
        )


class UnitCreateRequest(BaseModel):
    location_id: int = Field(ge=1)
    category_id: int = Field(ge=1)
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    image_path: str = Field(min_length=1, max_length=500)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Назва юніта занадто коротка.")
        return cleaned

    @field_validator("image_path")
    @classmethod
    def validate_image_path(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.startswith("/media/") or ".." in cleaned:
            raise ValueError("Шлях до зображення має бути відносним і починатися з '/media/'.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class UnitUpdateRequest(BaseModel):
    location_id: int | None = Field(default=None, ge=1)
    category_id: int | None = Field(default=None, ge=1)
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    image_path: str | None = Field(default=None, min_length=1, max_length=500)
    is_active: bool | None = None

    @field_validator("location_id", "category_id", "name", "image_path", "is_active")
    @classmethod
    def forbid_null(cls, value: object, info) -> object:
        return _reject_explicit_null(value, info.field_name)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("image_path")
    @classmethod
    def validate_image_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned.startswith("/media/") or ".." in cleaned:
            raise ValueError("Шлях до зображення має бути відносним і починатися з '/media/'.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_desc(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)


class DeleteResultResponse(BaseModel):
    id: int
    action: Literal["deleted", "deactivated"]
    message: str
