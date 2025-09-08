import requests
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

# Define request schema
class ChatRequest(BaseModel):
    prompt: str

@app.post("/chat")
def chat(request: ChatRequest):
    r = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "mistral", "prompt": request.prompt}
    )
    return r.json()
