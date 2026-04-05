from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..models.record import Record
from ..models.user import User
from ..schemas.record import RecordCreate, RecordResponse, RecordUpdate
from app.api.dependencies import allow_admin, allow_analyst_admin, get_db

router = APIRouter(prefix="/records", tags=["Records"])


def _get_owned_record(db: Session, record_id: int, user_id: int) -> Record | None:
    return (
        db.query(Record)
        .filter(
            Record.id == record_id,
            Record.user_id == user_id,
            Record.is_deleted == False,
        )
        .first()
    )


@router.post("/", response_model=RecordResponse)
def create_record(
    body: RecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(allow_admin),
):
    db_record = Record(
        user_id=current_user.id,
        amount=body.amount,
        type=body.type,
        category=body.category,
        date=body.date,
        description=body.description,
    )
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    return db_record


@router.get("/", response_model=list[RecordResponse])
def list_records(
    db: Session = Depends(get_db),
    current_user: User = Depends(allow_analyst_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = Query(None),
):
    q = db.query(Record).filter(
        Record.user_id == current_user.id,
        Record.is_deleted == False,
    )
    if search:
        q = q.filter(
            or_(
                Record.category.ilike(f"%{search}%"),
                Record.description.ilike(f"%{search}%"),
            )
        )
    return (
        q.order_by(Record.date.desc(), Record.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.put("/{record_id}", response_model=RecordResponse)
def update_record(
    record_id: int,
    body: RecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(allow_admin),
):
    db_record = _get_owned_record(db, record_id, current_user.id)
    if db_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Record not found",
        )

    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(db_record, key, value)
    db.commit()
    db.refresh(db_record)
    return db_record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(allow_admin),
):
    db_record = _get_owned_record(db, record_id, current_user.id)
    if db_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Record not found",
        )
    
    # Architecture Decision: Soft Deletes over Hard Drops.
    # Why: Financial platforms require strict auditing trails and data retention. Rather than using `db.delete(row)`,
    # we toggle an `is_deleted = True` flag to preserve historical metrics and prevent orphaned relational logic.
    db_record.is_deleted = True
    db.commit()
