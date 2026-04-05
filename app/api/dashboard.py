from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.record import Record
from ..models.user import User
from ..schemas.dashboard import CategoryTotal, DashboardSummary
from app.api.dependencies import allow_all_roles, get_db

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(allow_all_roles),
):
    # Architecture Decision: Company-Wide Global Dashboard.
    # Why: We deliberately omit `Record.user_id == current_user.id` filtering here because this endpoint 
    # represents a shared company ledger, rather than an isolated personal expense tracker.
    #
    # Architecture Decision: Safe `scalar() or 0.0` Defaulting.
    # Why: SQLAlchemy's sum() returns None when evaluating an empty database which 
    # would critically crash the net_balance Python math subtraction below.
    total_income = (
        db.query(func.sum(Record.amount))
        .filter(Record.type == "income", Record.is_deleted == False)
        .scalar() or 0.0
    )

    total_expense = (
        db.query(func.sum(Record.amount))
        .filter(Record.type == "expense", Record.is_deleted == False)
        .scalar() or 0.0
    )

    net_balance = total_income - total_expense

    rows = (
        db.query(Record.category, func.sum(Record.amount))
        .filter(Record.is_deleted == False)
        .group_by(Record.category)
        .all()
    )
    category_totals = [
        CategoryTotal(
            category=cat,
            total=float(total) if total is not None else 0.0,
        )
        for cat, total in rows
    ]

    return DashboardSummary(
        total_income=total_income,
        total_expense=total_expense,
        net_balance=net_balance,
        category_totals=category_totals,
    )
