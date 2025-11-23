
import os
import pandas as pd
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from main import TinyLlamaRAG, deterministic_answer

app = FastAPI()

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CSV_PATH = "demo.csv"
rag = TinyLlamaRAG(CSV_PATH)

# Load Grok Key
XAI_API_KEY = os.getenv("XAI_API_KEY")
if not XAI_API_KEY:
    print("⚠ WARNING: XAI_API_KEY not set. Grok requests will fail.")

class QueryRequest(BaseModel):
    question: str


# --------------- SYSTEM PROMPT --------------------
SYSTEM_PROMPT = """
You are an **RMG Skill & Employee Intelligence Chatbot**.

Your job is to answer ANY question about employee skills, bench status, experience, project allocation, assessment score, or any field in the dataset (demo.csv).

### Rules:
- Always use the CSV data FIRST.
- Never hallucinate values.
- If multiple employees match → return all.
- If user gives partial skills → match intelligently.
- If no direct match → return closest possible results.
- If question is unrelated to employees → say you can answer only based on CSV.

### Response Format:
1️⃣ If returning table results:
{
  "type": "table",
  "columns": ["emp_id", "name", ...],
  "rows": [
     {"emp_id": "E001", "name": "Kavya", ...}
  ]
}

2️⃣ If returning normal text:
{
  "type": "text",
  "answer": "Your answer..."
}
"""


# ---------------- GROK CALL ------------------------
def call_grok(question: str, context: str) -> str:

    url = "https://api.x.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {XAI_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "grok-2-latest",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        "temperature": 0.1,
        "max_tokens": 512,
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()

        data = resp.json()
        return data["choices"][0]["message"]["content"]

    except Exception as e:
        return f"Grok Error: {str(e)}"


# ---------------- MAIN CHAT API --------------------
@app.post("/api/chat")
async def chat(req: QueryRequest):

    question = req.question

    # 1️⃣ Deterministic CSV logic
    df = deterministic_answer(question, rag.df)
    if df is not None and len(df) > 0:
        return {
            "type": "cards",
            "columns": list(df.columns),
            "rows": df.to_dict(orient="records")
        }

    # 2️⃣ RAG Context
    docs = rag.retriever.get_relevant_documents(question)
    context = "\n".join([d.page_content for d in docs])

    # 3️⃣ Grok Fallback
    answer = call_grok(question, context)

    return {"type": "text", "answer": answer}


@app.get("/")
def root():
    return {"message": "RAG Chatbot with Grok is running!"}
