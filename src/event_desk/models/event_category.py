from sqlalchemy import Column, ForeignKey, Table

from src.event_desk.database.database import Base

event_categories = Table(
    "event_categories",
    Base.metadata,
    Column(
        "event_id",
        ForeignKey("events.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "category_id",
        ForeignKey("categories.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)
