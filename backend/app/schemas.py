from pydantic import BaseModel


class RecordRequest(BaseModel):
    text: str


class QueryRequest(BaseModel):
    question: str

class BudgetRequest(BaseModel):
    category: str
    period: str
    amount: float
