"""SQLAlchemy models for candidate details and work experience."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .connection import Base


class PersonalData(Base):
    """Top-level structured resume fields other than work history."""

    __tablename__ = "personal_data"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_name: Mapped[str | None] = mapped_column(String(255))
    name: Mapped[str | None] = mapped_column(String(255))
    phone_numbers: Mapped[list[str] | None] = mapped_column(JSONB)
    address: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(String(320), index=True, unique=True)
    linkedin: Mapped[str | None] = mapped_column(Text)
    github: Mapped[str | None] = mapped_column(Text)
    education: Mapped[list[dict] | None] = mapped_column(JSONB)
    technical_skills: Mapped[list | dict | None] = mapped_column(JSONB)
    total_experience: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    file_type: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    experiences: Mapped[list["Experience"]] = relationship(
        back_populates="personal_data", cascade="all, delete-orphan"
    )


class Experience(Base):
    """Resume experience fields belonging to one candidate."""

    __tablename__ = "experience"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    personal_data_id: Mapped[int] = mapped_column(
        ForeignKey("personal_data.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_name: Mapped[str | None] = mapped_column(String(255))
    job_title: Mapped[str | None] = mapped_column(String(255))
    employment_dates: Mapped[str | None] = mapped_column(String(100))
    duration: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    description: Mapped[str | None] = mapped_column(Text)
    total_experience: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))

    personal_data: Mapped[PersonalData] = relationship(back_populates="experiences")
