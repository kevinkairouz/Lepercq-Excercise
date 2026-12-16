from langchain_anthropic import ChatAnthropic
from langchain.chat_models import init_chat_model 
from langgraph.graph import START, END, StateGraph  
from langchain.messages import SystemMessage, AIMessage 
from agentState import State  
from document import Document
import os  
from dotenv import load_dotenv 
import json  
import asyncio

load_dotenv()  
system_prompt = """ 
You are a helpful and considerate assistant who will analyze txt files/documents and
provide us the following output: 

Document:  
    docType: Literal["capital_call", "distribution_notice", "invoice", "other"] 
    counterparty: str 
    amount: float 
    currency: str 
    due_date: date  
    reference: str | None = None
    needs_human_review: bool 
    review_reason: str | None = None

please keep in mind the following rules: 
- Never invent a value. If something is missing or unclear, use null and flag the record for review. 
- If a document could be read two ways (an ambiguous date, two competing amounts), flag it. Do not pick silently. 
- Make the review_reason one short sentence or null 
- due date is in YYYY-MM-DD format or null

"""

model = ChatAnthropic(model_name="claude-haiku-5-5", api_key=os.getenv("anthropic_api_key")).with_structured_output(Document)
# print(model.invoke("Hi there!"))
graph = StateGraph(State)  

def loadSampleFiles(state: State) -> dict: 
    texts = []
    for i in range(1,5): 
        with open(mode="r", file=f"sampleData/sample{i}.txt") as file: 
            content = file.read()  
            texts.append(content) 
    return {"texts": texts} 


def modelReviewSampleFiles(state: State) -> dict: 
    d = []     
    for sample in state.get("texts"): 
        response = model.invoke([system_prompt, sample]) 
        d.append(response) 
    return {"responses": d}  
 


def writeJSONRecordToFile(state: State) -> dict:  
    for i in range(len(state.get("responses"))): 
        with open(mode="a", file=f"sampleData/sample{i+1}.txt") as file: 
            file.write(f"\n {str(state.get("responses")[i])}")
    return {}



graph.add_node(loadSampleFiles) 
graph.add_node(modelReviewSampleFiles) 
graph.add_node(writeJSONRecordToFile)
graph.add_edge(START, "loadSampleFiles") 
graph.add_edge("loadSampleFiles", "modelReviewSampleFiles") 
graph.add_edge("modelReviewSampleFiles", "writeJSONRecordToFile") 
graph.add_edge("writeJSONRecordToFile", END)
workflow = graph.compile() 
workflow.get_graph().draw_png("workflow.png") 

result = workflow.invoke({"texts": [], "responses": []}) 
print(result)





    

#TODO: the way we can write the json record is by storing it in the memory and also by appending to each file
 




# THE PROBLEM
# A family office receives financial documents by email all day: capital call notices, distribution notices, invoices. Today someone reads each one and types the key facts into a tracker. We want a small tool that does the first pass and tells a human when it is not sure.

# YOUR TASK
# Build a command line tool (Python or TypeScript) 
# that reads each .txt file in a folder and writes one JSON record per document with these fields: 
# document_type (capital_call, distribution_notice, invoice or other), 
# counterparty, amount (a number, no symbols), 
# currency (ISO code), 
# due_date (YYYY-MM-DD or null), 
# reference (or null),
# needs_human_review (true or false), 
# review_reason (one short sentence, or null).


# RULES WE CARE ABOUT MOST
# 1. Never invent a value. If something is missing or unclear, use null and flag the record for review.
# 2. If a document could be read two ways (an ambiguous date, two competing amounts), flag it. Do not pick silently.
# 3. Check the model output against a schema before saving. If it is invalid, retry once, then flag the record.
# 4. Use any LLM API you like. Do not put your API key in the code you send us.