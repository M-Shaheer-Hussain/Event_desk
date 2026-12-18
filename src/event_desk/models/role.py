from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.event_desk.database.database import Base

if TYPE_CHECKING:
    from src.event_desk.models.role_permission import RolePermission
    from src.event_desk.models.user import User


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (
        CheckConstraint(
            "role_type IN ('admin', 'organizer', 'attendee')",
            name="ck_roles_role_type",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    role_type: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, nullable=False
    )

    users: Mapped[list["User"]] = relationship(back_populates="role")
    role_permissions: Mapped[list["RolePermission"]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )
