from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.event_desk.database.database import Base
from src.event_desk.models.event_tag import event_tags

if TYPE_CHECKING:
    from src.event_desk.models.event import Event


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_tags_name_not_blank"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)

    events: Mapped[list["Event"]] = relationship(
        secondary=event_tags, back_populates="tags"
    )
