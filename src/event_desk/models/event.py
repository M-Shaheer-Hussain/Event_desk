from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.event_desk.database.database import Base
from src.event_desk.models.event_category import event_categories
from src.event_desk.models.event_tag import event_tags

if TYPE_CHECKING:
    from src.event_desk.models.category import Category
    from src.event_desk.models.tag import Tag
    from src.event_desk.models.user import User


class EventStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


def event_status_values(statuses: type[EventStatus]) -> list[str]:
    return [status.value for status in statuses]


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="ck_events_title_not_blank"),
        CheckConstraint("ticket_price >= 0", name="ck_events_ticket_price_nonnegative"),
        CheckConstraint("total_tickets > 0", name="ck_events_total_tickets_positive"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organizer_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    venue: Mapped[str] = mapped_column(String(255), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_tickets: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[EventStatus] = mapped_column(
        Enum(
            EventStatus,
            values_callable=event_status_values,
            native_enum=False,
            create_constraint=True,
            name="event_status",
            length=20,
        ),
        default=EventStatus.DRAFT,
        server_default=EventStatus.DRAFT.value,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    reminder_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    organizer: Mapped["User"] = relationship()
    categories: Mapped[list["Category"]] = relationship(
        secondary=event_categories, back_populates="events"
    )
    tags: Mapped[list["Tag"]] = relationship(
        secondary=event_tags, back_populates="events"
    )

    @property
    def tag_names(self) -> list[str]:
        return [tag.name for tag in self.tags]
