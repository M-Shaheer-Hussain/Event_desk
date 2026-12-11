from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from src.event_desk.models.event import EventStatus


def normalize_tags(values: list[str]) -> list[str]:
    cleaned_tags = []
    seen_tags = set()
    for value in values:
        tag = value.strip()
        if not tag:
            raise ValueError("Tags cannot be blank")
        if len(tag) > 50:
            raise ValueError("Tags cannot exceed 50 characters")
        normalized = tag.casefold()
        if normalized not in seen_tags:
            cleaned_tags.append(tag)
            seen_tags.add(normalized)
    return cleaned_tags


def remove_duplicate_ids(values: list[UUID]) -> list[UUID]:
    return list(dict.fromkeys(values))


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=255)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category name cannot be blank")
        return value


class CategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=255)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Category name cannot be blank")
        return value

    @model_validator(mode="after")
    def require_update_field(self):
        if not self.model_fields_set:
            raise ValueError("Provide a category field to update")
        return self


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None


class EventCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    venue: str = Field(min_length=1, max_length=255)
    starts_at: datetime
    ticket_price: Decimal = Field(ge=Decimal("0.0"), max_digits=10, decimal_places=2)
    total_tickets: int = Field(gt=0)
    category_ids: list[UUID] = Field(default_factory=list, max_length=20)
    tags: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("title", "description", "venue")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("starts_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event start time must include a timezone")
        return value.astimezone(UTC)

    @field_validator("category_ids")
    @classmethod
    def clean_category_ids(cls, values: list[UUID]) -> list[UUID]:
        return remove_duplicate_ids(values)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, values: list[str]) -> list[str]:
        return normalize_tags(values)


class EventUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    venue: str | None = Field(default=None, min_length=1, max_length=255)
    starts_at: datetime | None = None
    ticket_price: Decimal | None = Field(
        default=None, ge=Decimal("0.0"), max_digits=10, decimal_places=2
    )
    total_tickets: int | None = Field(default=None, gt=0)
    category_ids: list[UUID] | None = Field(default=None, max_length=20)
    tags: list[str] | None = Field(default=None, max_length=20)

    @field_validator("title", "description", "venue")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("starts_at")
    @classmethod
    def require_optional_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event start time must include a timezone")
        return value.astimezone(UTC)

    @field_validator("category_ids")
    @classmethod
    def clean_optional_category_ids(
        cls, values: list[UUID] | None
    ) -> list[UUID] | None:
        if values is None:
            return None
        return remove_duplicate_ids(values)

    @field_validator("tags")
    @classmethod
    def clean_optional_tags(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        return normalize_tags(values)

    @model_validator(mode="after")
    def require_update_field(self):
        if not self.model_fields_set:
            raise ValueError("Provide an event field to update")
        return self


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organizer_id: UUID
    categories: list[CategoryResponse]
    title: str
    description: str
    venue: str
    starts_at: datetime
    ticket_price: Decimal
    total_tickets: int
    status: EventStatus
    tags: list[str] = Field(
        validation_alias=AliasChoices("tag_names", "tags")
    )
    created_at: datetime
    updated_at: datetime


class EventPageResponse(BaseModel):
    items: list[EventResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
