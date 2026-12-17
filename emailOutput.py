from pydantic import BaseModel 

class EmailType(BaseModel): 
    subject: str 
    body: str