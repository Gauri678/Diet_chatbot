
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from pymongo import MongoClient
from datetime import datetime, UTC
from langchain_core.messages import HumanMessage, AIMessage
from fastapi import FastAPI 
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel



load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
mongo_uri = os.getenv("MONGODB_URI")

client = MongoClient(mongo_uri)
db = client["chat"]
collection = db["users"]

app = FastAPI()

class ChatRequest(BaseModel):
    user_id: str
    question: str


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True
)
 

prompt = ChatPromptTemplate.from_messages(
    [
        ("system","you are a diet specialist."),
        ("placeholder","{history}"),
        ("user","{question}")
    ]
)

chat = ChatGroq(api_key=groq_api_key, model="openai/gpt-oss-20b")
chain = prompt | chat



def get_history(user_id):
    chats = collection.find({"user_id": user_id}).sort("timestamp", 1)
    history = []

    for chat in chats:
        if chat["role"] == "user":
            history.append(HumanMessage(content=chat["message"]))
        elif chat["role"] == "assistant":
            history.append(AIMessage(content=chat["message"]))

    return history

@app.get("/") ## root rout
def home():
    return{"message":"Welcome to the Diet Specialist Chatbot API!"}

@app.post("/chat")
def chat(request: ChatRequest):
    history = get_history(request.user_id)

    response = chain.invoke({"history": history, "question": request.question})

    
    collection.insert_one({
    "user_id": request.user_id,
    "role": "user",
    "message": request.question,
    "timestamp": datetime.now(UTC)

   ## "timestamp": datetime.utcnow()
     })


    collection.insert_one({ 
   "user_id": request.user_id,
    "role": "assistant",
    "message": response.content,
    "timestamp": datetime.now(UTC)

    ##"timestamp": datetime.utcnow()
    })

    return {"response" : response.content}

 