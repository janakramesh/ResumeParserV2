"""Persist structured parser output using the two SQLAlchemy models."""

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from .connection import SessionLocal
from .models import Experience, PersonalData


def save_parsed_resume(data: Mapping[str, Any]) -> int:
    """Save one parser JSON result and return its personal_data id.

    ``work_experience`` entries become separate rows in ``experience``.
    The transaction is committed only after the candidate and all entries save.
    """
    total_experience = data.get("total_experience")
    if total_experience is not None:
        total_experience = Decimal(str(total_experience))

    personal = PersonalData(
        file_name=data.get("file_name"),
        name=data.get("name"),
        phone_numbers=data.get("phone_numbers"),
        address=data.get("address"),
        email=data.get("email") or None,
        linkedin=data.get("linkedin") or None,
        github=data.get("github") or None,
        education=data.get("education"),
        technical_skills=data.get("technical_skills"),
        total_experience=total_experience,
        file_type=data.get("file_type"),
    )

    work_items = data.get("work_experience") or []
    personal.experiences = [
        Experience(
            company_name=item.get("company_name"),
            job_title=item.get("job_title"),
            employment_dates=item.get("employment_dates"),
            duration=(
                Decimal(str(item["duration"])) if item.get("duration") is not None else None
            ),
            description=item.get("description"),
            total_experience=total_experience,
        )
        for item in work_items
    ]

    with SessionLocal.begin() as session:
        session.add(personal)
        session.flush()
        personal_id = personal.id

    return personal_id
