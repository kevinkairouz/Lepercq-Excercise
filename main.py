from langchain_anthropic import ChatAnthropic
from langchain.chat_models import init_chat_model 
from langgraph.graph import START, END, StateGraph  
from langchain.messages import SystemMessage, AIMessage  
from pydantic import ValidationError
from agentState import State  
from document import Document
import os  
from dotenv import load_dotenv 
import json  
import asyncio 
from emailOutput import EmailType

load_dotenv()  
system_prompt = """ 
You are a helpful and considerate assistant who will analyze txt files/documents and
provide us the following output: 

class Document(BaseModel):  
    document_type: Literal["capital_call", "distribution_notice", "invoice", "other"] | None = None
    counterparty: str | None = None
    amount: float | None = None
    currency: str | None = None
    due_date: str | None = None
    reference: str | None = None
    needs_human_review: bool 
    review_reason: str | None = None

please keep in mind the following rules: 
- Never invent a value. If something is missing or unclear, use null and flag the record for review. 
- If a document could be read two ways (an ambiguous date, two competing amounts), flag it. Do not pick silently. 
- Make the review_reason one short sentence or null 
- due date is in YYYY-MM-DD format or null 
- if the email is other ie not about capital call notices, distribution notices, invoices do not mark it for human review 


Some notes to add
- If there is needing human review provide the review reason 
- The counterparty be sure to use the company name 
""" 

emailPrompt = """ 
You are a considerate assistant who will help us draft an email to the approver of a flagged record. 
You will recieve a Document Type that provides you all of the information that you need, for your reference attached in the Document Type schema. 

class Document(BaseModel):  
    document_type: Literal["capital_call", "distribution_notice", "invoice", "other"] | None = None
    counterparty: str | None = None
    amount: int | None = None
    currency: str | None = None
    due_date: str | None = None
    reference: str | None = None
    needs_human_review: bool 
    review_reason: str | None = None 

Keep your email simple and straight to the point and an important rule to keep in mind is that the closing statement
as is follows: 

Best regards,
Lepercq Email Assistant

"""

model = ChatAnthropic(model_name="claude-sonnet-5", api_key=os.getenv("anthropic_api_key"), max_retries=2).with_structured_output(Document)
emailModel = ChatAnthropic(model_name="claude-haiku-5-5", api_key=os.getenv("anthropic_api_key")).with_structured_output(EmailType)
graph = StateGraph(State)  

    

def loadFiles(state: State) -> dict: 
    texts = []
    for i in range(1,5): 
        with open(mode="r", file=f"sampleData/sample{i}.txt") as file: 
            content = file.read()  
            texts.append(content) 
    return {"texts": texts} 


def modelReview(state: State) -> dict: 
    try:  
        d = []     
        for sample in state.get("texts"): 
            response = model.invoke([system_prompt, sample])  
            d.append(response) 
        return {"responses": d, "do_retry": False}  
    except ValidationError: 
        return {"do_retry": True, "tries": state.get("tries", 0)+1}  

def doRetry(state: State) -> dict: 
    if state.get("do_retry") and state.get("tries") < 2: 
        return "reviewFilesAgain" 
    return "dont"

def writeRecords(state: State) -> dict:  
    for i in range(len(state.get("responses"))): 
        with open(mode="a", file=f"sampleData/sample{i+1}.txt") as file:  
            json_dict = {
                "document_type": state.get("responses")[i].document_type, 
                "counterparty": state.get("responses")[i].counterparty,
                "amount": state.get("responses")[i].amount, 
                "currency": state.get("responses")[i].currency,
                "due_date": state.get("responses")[i].due_date, 
                "reference": state.get("responses")[i].reference,
                "needs_human_review": state.get("responses")[i].needs_human_review, 
                "review_reason": state.get("responses")[i].review_reason   
            } 
            file.write(f"\n {json.dumps(json_dict)}")
    return {}

def draftEmails(state: State) -> dict: 
    flagged = [response for response in state.get("responses") if response.needs_human_review] 
    draftedEmails: list[EmailType] = []
    for i in range(len(flagged)): 
        draftedEmail = emailModel.invoke([emailPrompt, str(flagged[i])]) 
        draftedEmails.append(draftedEmail) 
    return {"printedEmails": draftedEmails}
        


graph.add_node(loadFiles) 
graph.add_node(modelReview) 
graph.add_node(writeRecords)
graph.add_node(draftEmails)
graph.add_edge(START, "loadFiles") 
graph.add_edge("loadFiles", "modelReview") 
graph.add_conditional_edges("modelReview", doRetry, {"reviewFilesAgain": "modelReview", "dont": "writeRecords"})
graph.add_edge("writeRecords", "draftEmails") 
graph.add_edge("draftEmails", END)
workflow = graph.compile() 
workflow.get_graph().draw_png("workflow.png") 

result = workflow.invoke({"texts": [], "responses": [], "printedEmails": [], "tries": 0}) 

correctAnswers = [
    Document( 
        document_type="capital_call", 
        counterparty="Harbour Ridge Capital Partners IV, L.P.", 
        amount=1250000, 
        currency="USD",
        due_date="2027-01-15", 
        reference="HRCP-IV-CC-0007", 
        needs_human_review=False 
    ), 
    Document( 
        document_type="distribution_notice",
        counterparty="Alder Bay Partners",  
        amount=480500, 
        currency="EUR", 
        due_date=None, 
        reference="ABGF2-D-031", 
        needs_human_review=True
    ), 
    Document( 
        document_type="invoice", 
        counterparty="Northquay Legal LLP", 
        amount=18400,
        currency="GBP",
        due_date="2027-01-02", 
        reference="2291", 
        needs_human_review=True
    ), 
    Document( 
        document_type="other",
        counterparty=None, 
        amount=None,
        currency=None,
        due_date=None,
        reference=None,
        needs_human_review=False
    )
] 

responses = result.get("responses") 
draftedEmails = result.get("printedEmails")
correct = 0

for i in range(len(responses)):
    r = responses[i] 
    c = correctAnswers[i] 
    if c.amount == r.amount: 
        correct += 1 
    if c.document_type == r.document_type: 
        correct += 1  
    if c.counterparty == r.counterparty: 
        correct += 1 
    if c.currency == r.currency: 
        correct += 1 
    if c.due_date == r.due_date: 
        correct += 1 
    if c.reference == r.reference: 
        correct += 1 
    if c.needs_human_review == r.needs_human_review: 
        correct += 1 
print(f"The Agent has got {correct} fields correct out of the {len(responses) * 7} fields") 
print("Response Recap")  
for i in range(len(responses)): 
    print(f"Sample {i + 1} correct answer {correctAnswers[i].model_dump()}") 
    print(f"Sample {i + 1} Agent's Answer {responses[i].model_dump()}") 

print() 
print("Drafted Emails") 
for email in draftedEmails: 
    print("===========")  
    print(email.subject) 
    print(email.body) 
    print("===========")




# WHAT TO SEND
# - The code, with a README of one page or less: how to run it, main design choices, what still breaks, and what you would do with another week.
# - A small test script that runs the tool on the samples below and prints how many fields it got right. You write the expected answers yourself.
# - Two extra sample documents that you wrote, chosen because you think they would trip the tool up.
# - A short note on which AI tools you used while building this, if any. Using them is fine, but you will be asked to walk through the code on the call.

# Send a GitHub link (public, or private shared with us) or a zip file. Do not include API keys, real personal data or anything confidential from an employer or university. Plan for about 3 hours and stop there. We would rather see a small, careful solution than a large, fragile one. Bonus only if time remains: PDF input, or a printed draft email to the approver of a flagged record. The tool must never send anything.
    

 




