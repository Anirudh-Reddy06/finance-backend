from pydantic import BaseModel


class CategoryTotal(BaseModel):
    category: str
    total: float


class DashboardSummary(BaseModel):
    total_income: float
    total_expense: float
    net_balance: float
    category_totals: list[CategoryTotal]
