from typing import TypedDict, Annotated 
from operator import add
from document import Document

 
class State(TypedDict): 
    texts: list[str] 
    responses: list[Document] 
    do_retry: bool 
    tries: int
    ... 
