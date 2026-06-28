from datetime import datetime
from sqlalchemy.orm import Session
from backend.db.models import Subject, Deadline
from backend.db.database import SessionLocal


def save_to_db(parsed_data: dict) -> int:
    """
    Persists a parsed syllabus (subject + deadlines) to PostgreSQL.

    Args:
        parsed_data: Output of parse_syllabus_with_llm(), containing
                     subject_name, subject_code, credits, and deadlines list.

    Returns:
        The integer primary key of the newly inserted Subject row.

    Raises:
        Exception: Re-raises any DB error after rolling back the transaction.
    """
    # SQLAlchemy 2.x: use SessionLocal() not Session(bind=engine)
    db: Session = SessionLocal()
    try:
        subject = Subject(
            name=parsed_data["subject_name"],
            code=parsed_data.get("subject_code"),
            credits=parsed_data.get("credits"),
        )
        db.add(subject)
        db.flush()  # populate subject.id before inserting deadlines

        for item in parsed_data.get("deadlines", []):
            # Skip deadlines with missing or unparseable dates
            raw_date = item.get("date")
            if not raw_date:
                continue
            try:
                deadline_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
            except ValueError:
                print(f"Skipping deadline '{item.get('title')}' — bad date format: {raw_date}")
                continue

            deadline = Deadline(
                subject_id=subject.id,
                title=item["title"],
                deadline_date=deadline_date,
                type=item.get("type", "assignment"),
                status="pending",
            )
            db.add(deadline)

        db.commit()
        return subject.id

    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()
