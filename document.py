from typing import Literal 
from pydantic import BaseModel

class Document(BaseModel):  
    document_type: Literal["capital_call", "distribution_notice", "invoice", "other"] | None = None
    counterparty: str | None = None
    amount: int | None = None
    currency: str | None = None
    due_date: str | None = None
    reference: str | None = None
    needs_human_review: bool 
    review_reason: str | None = None


