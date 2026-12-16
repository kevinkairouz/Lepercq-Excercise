from typing import Literal,TypedDict 
from datetime import date

class Document(TypedDict):  
    docType: Literal["capital_call", "distribution_notice", "invoice", "other"] 
    counterparty: str 
    amount: float 
    currency: str 
    due_date: date  
    reference: str | None = None
    needs_human_review: bool 
    review_reason: str | None = None


