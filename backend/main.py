# import os
# import re
# import pandas as pd
# from typing import List, Optional
# from colorama import init, Fore
# from langchain_community.vectorstores import FAISS
# from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
# from langchain_community.llms import HuggingFacePipeline
# from langchain.schema import Document

# init(autoreset=True)

# # -----------------------------
# # Config
# # -----------------------------
# CSV_PATH = "demo.csv"  # replace with your CSV path
# FAISS_DIR = "faiss_db"
# EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
# TINYLLAMA_MODEL = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
# PAGE_SIZE = 10

# POSSIBLE_QUESTIONS = [
#     "Who is on bench?",
#     "Who are all available with Java skills?",
#     "Who knows Python + TensorFlow?",
#     "Who are ML Engineers?",
#     "Who has more than 3 years experience?",
#     "List employees with Spring Boot skills.",
#     "Who worked on Project C?",
#     "Who is available from Cognitive Tech team?",
#     "Count employees with TensorFlow skills.",
#     "List employees with Intermediate skill level."
# ]

# # -----------------------------
# # CSV Utilities
# # -----------------------------
# def load_dataframe(csv_path: str) -> pd.DataFrame:
#     df = pd.read_csv(csv_path, dtype=str).fillna("")
#     df.columns = [c.strip() for c in df.columns]
#     return df

# def df_to_documents_dynamic(df: pd.DataFrame) -> List[Document]:
#     docs = []
#     for _, row in df.iterrows():
#         text = " | ".join([f"{col}: {row[col]}" for col in df.columns])
#         docs.append(Document(page_content=text))
#     return docs

# # -----------------------------
# # FAISS Utilities
# # -----------------------------
# def build_vector_db(csv_path: str, embedding_model: str = EMBEDDING_MODEL) -> FAISS:
#     print(Fore.YELLOW + ">> Building FAISS vector DB ...")
#     df = load_dataframe(csv_path)
#     docs = df_to_documents_dynamic(df)
#     splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=30)
#     chunks = splitter.split_documents(docs)
#     embedder = HuggingFaceEmbeddings(model_name=embedding_model)
#     vectordb = FAISS.from_documents(chunks, embedder)
#     vectordb.save_local(FAISS_DIR)
#     print(Fore.GREEN + ">> FAISS DB saved!")
#     return vectordb

# def load_vector_db(embedding_model: str = EMBEDDING_MODEL) -> Optional[FAISS]:
#     if not os.path.exists(FAISS_DIR):
#         return None
#     embedder = HuggingFaceEmbeddings(model_name=embedding_model)
#     try:
#         db = FAISS.load_local(FAISS_DIR, embeddings=embedder, allow_dangerous_deserialization=True)
#         return db
#     except Exception:
#         return None

# # -----------------------------
# # TinyLlama LLM
# # -----------------------------
# def load_tinyllama(model_name: str = TINYLLAMA_MODEL) -> HuggingFacePipeline:
#     print(Fore.YELLOW + ">> Loading TinyLlama model ... (fallback only)")
#     tokenizer = AutoTokenizer.from_pretrained(model_name)
#     model = AutoModelForCausalLM.from_pretrained(model_name, device_map="auto", torch_dtype="auto")
#     gen = pipeline(
#         "text-generation",
#         model=model,
#         tokenizer=tokenizer,
#         max_new_tokens=150,
#         do_sample=False
#     )
#     return HuggingFacePipeline(pipeline=gen)

# # -----------------------------
# # Skill Matching (dynamic)
# # -----------------------------
# def match_skills_exact_dynamic(row, skills_list: List[str], skill_columns: List[str]):
#     skills_in_row = []
#     for col in skill_columns:
#         if col in row and row[col]:
#             skills_in_row += [s.strip().lower() for s in str(row[col]).split(",")]
#     skills_in_row = list(set(skills_in_row))
#     return all(skill.lower() in skills_in_row for skill in skills_list)

# # -----------------------------
# # Deterministic Answer
# # -----------------------------
# def normalize_text(s: str) -> str:
#     return s.lower()

# def extract_skills_from_question(question: str, all_skills: List[str]) -> List[str]:
#     q = normalize_text(question)
#     parts = re.split(r"\+|&| and |,", q)
#     found = []
#     for p in parts:
#         p = p.strip()
#         for skill in all_skills:
#             if skill.lower() in p or p in skill.lower():
#                 if skill not in found:
#                     found.append(skill)
#     return found

# def extract_experience_number(question: str) -> Optional[int]:
#     match = re.search(r"(\d+)\s*(years|yrs|y)", question.lower())
#     if match:
#         return int(match.group(1))
#     return None

# def deterministic_answer(question: str, df: pd.DataFrame) -> Optional[pd.DataFrame]:
#     q = normalize_text(question)
    
#     # Auto-detect skill / role / project / status / experience / level columns
#     skill_cols = [c for c in df.columns if "skill" in c.lower()]
#     role_cols = [c for c in df.columns if "role" in c.lower()]
#     status_cols = [c for c in df.columns if "status" in c.lower()]
#     project_cols = [c for c in df.columns if "project" in c.lower()]
#     exp_cols = [c for c in df.columns if "exp" in c.lower()]
#     level_cols = [c for c in df.columns if "level" in c.lower()]

#     # Build a set of all skills in CSV
#     skills_set = set()
#     for col in skill_cols:
#         for s in df[col].astype(str).tolist():
#             for part in re.split(r"[,;|]", s):
#                 part = part.strip()
#                 if part:
#                     skills_set.add(part)
#     all_skills = sorted(skills_set)
#     if any(k in q for k in ["bench","free","no project","available","in project"]):
#        cond = pd.Series(True, index=df.index)  # start with all True
    
#     # Handle status queries
#        if "bench" in q or "free" in q:
#         cond &= df[status_cols].apply(lambda row: row.str.lower().str.contains("bench", na=False)).any(axis=1)
    
#     # Handle project availability
#        if "no project" in q:
#         cond &= df[project_cols].apply(lambda row: row.str.lower().isin(["no project","none","-","n/a"])).any(axis=1)
#        elif "in project" in q or "project" in q:
#         cond &= ~df[project_cols].apply(lambda row: row.str.lower().isin(["no project","none","-","n/a"])).any(axis=1)
    
#     # Handle skill filtering dynamically
#        skills_in_question = extract_skills_from_question(q, all_skills)
#        if skills_in_question:
#         cond &= df.apply(lambda row: match_skills_exact_dynamic(row, skills_in_question, skill_cols), axis=1)
    
#        res = df[cond]
#        return res if not res.empty else None


#     # COUNT queries
#     if "count" in q or "how many" in q:
#         skills_in_question = extract_skills_from_question(q, all_skills)
#         if skills_in_question:
#             cond = df.apply(lambda row: match_skills_exact_dynamic(row, skills_in_question, skill_cols), axis=1)
#             print(Fore.CYAN + f"\n>> Count: {int(cond.sum())} employees\n")
#             return None

#     # SKILL / ROLE queries
#     if any(k in q for k in ["who","list","employees","people"]):
#         skills_in_question = extract_skills_from_question(q, all_skills)
#         if skills_in_question:
#             cond = df.apply(lambda row: match_skills_exact_dynamic(row, skills_in_question, skill_cols), axis=1)
#             res = df[cond]
#             return res if not res.empty else None

#     # EXPERIENCE queries
#     exp_needed = extract_experience_number(question)
#     if exp_needed and exp_cols:
#         cond = pd.Series(False, index=df.index)
#         for c in exp_cols:
#             cond |= df[c].astype(str).str.extract(r"(\d+)")[0].astype(float).fillna(0) >= exp_needed
#         res = df[cond]
#         return res if not res.empty else None

#     # ROLE / PROJECT / SKILL_LEVEL queries
#     for col in role_cols + project_cols + status_cols + level_cols:
#         for val in df[col].astype(str).unique():
#             if val and val.lower() in q:
#                 res = df[df[col].astype(str).str.lower().str.contains(val.lower(), na=False)]
#                 return res if not res.empty else None

#     return None

# # -----------------------------
# # Pretty Print
# # -----------------------------
# def pretty_print(df: pd.DataFrame):
#     if df is None or df.empty:
#         print(Fore.RED + "No matching data found.\n")
#         return
#     display_cols = [c for c in ["emp_id","name","role","skills","skill_level","current_project","status"] if c in df.columns]
#     if not display_cols:
#         display_cols = df.columns.tolist()
#     total_rows = len(df)
#     pages = (total_rows + PAGE_SIZE - 1) // PAGE_SIZE
#     for p in range(pages):
#         start = p*PAGE_SIZE
#         end = min((p+1)*PAGE_SIZE, total_rows)
#         print(Fore.GREEN + f"\n--- Showing rows {start+1} to {end} of {total_rows} ---")
#         for i, (_, r) in enumerate(df.iloc[start:end].iterrows(), start=start+1):
#             print(Fore.YELLOW + f"{i}. ", end="")
#             print(", ".join([f"{col}: {r[col]}" for col in display_cols]))
#         if pages > 1 and p < pages-1:
#             input(Fore.CYAN + "\nPress Enter to see next page...")

# # -----------------------------
# # LLM Fallback
# # -----------------------------
# def tiny_suggestion_prompt(context: str, question: str) -> str:
#     suggestions = "\n".join([f"- {q}" for q in POSSIBLE_QUESTIONS])
#     prompt = f"You are an HR assistant. Use ONLY the context to answer. If no matching record is found, reply exactly:\n\"No matching data found.\"\nThen provide suggested questions:\n{suggestions}\n\nContext:\n{context}\n\nUser question: {question}\n\nAnswer:"
#     return prompt

# def llm_suggest(llm, context: str, question: str) -> str:
#     prompt = tiny_suggestion_prompt(context, question)
#     out = llm(prompt)
#     txt = out.replace(prompt, "").strip()
#     return Fore.CYAN + txt

# # -----------------------------
# # RAG Class
# # -----------------------------
# class TinyLlamaRAG:
#     def __init__(self, csv_path: str):
#         if not os.path.exists(csv_path):
#             raise FileNotFoundError(f"CSV not found: {csv_path}")
#         self.df = load_dataframe(csv_path)
#         self.vectordb = load_vector_db(EMBEDDING_MODEL)
#         if self.vectordb is None:
#             self.vectordb = build_vector_db(csv_path)
#         self.retriever = self.vectordb.as_retriever(search_kwargs={"k": 6})
#         self.llm = None

#     def ensure_llm(self):
#         if self.llm is None:
#             self.llm = load_tinyllama()

#     def run(self, question: str):
#         df_res = deterministic_answer(question, self.df)
#         if df_res is not None:
#             pretty_print(df_res)
#             return
#         docs = self.retriever.get_relevant_documents(question)
#         context = "\n".join([d.page_content for d in docs])
#         self.ensure_llm()
#         out = llm_suggest(self.llm, context, question)
#         print(out)

# # -----------------------------
# # CLI
# # -----------------------------
# if __name__ == "__main__":
#     print(Fore.CYAN + "✅ TinyLlama RMG Chatbot (HR-ready, offline, free)")
#     print(Fore.CYAN + "Try questions like: Who is on bench?, Who knows Java?, Count Python people, etc.")
#     print(Fore.CYAN + "Type 'exit' or 'quit' to stop.\n")

#     rag = TinyLlamaRAG(CSV_PATH)

#     try:
#         while True:
#             q = input(Fore.MAGENTA + "You: ")
#             if q.strip().lower() in ["exit","quit"]:
#                 break
#             rag.run(q)
#     except KeyboardInterrupt:
#         print(Fore.CYAN + "\nBye!")
# import os
# import re
# import pandas as pd
# from typing import List, Optional
# from colorama import init, Fore

# # Updated new langchain packages
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain_community.vectorstores import FAISS
# from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_core.documents import Document

# init(autoreset=True)

# # -----------------------------
# # Config
# # -----------------------------
# CSV_PATH = "demo.csv"
# FAISS_DIR = "faiss_db"
# EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
# PAGE_SIZE = 10

# # -----------------------------
# # Load CSV
# # -----------------------------
# def load_dataframe(csv_path: str) -> pd.DataFrame:
#     df = pd.read_csv(csv_path, dtype=str).fillna("")
#     df.columns = [c.strip() for c in df.columns]
#     return df

# # -----------------------------
# # Convert rows → LangChain docs
# # -----------------------------
# def df_to_documents(df: pd.DataFrame) -> List[Document]:
#     docs = []
#     for _, row in df.iterrows():
#         text = " | ".join([f"{col}: {row[col]}" for col in df.columns])
#         docs.append(Document(page_content=text))
#     return docs

# # -----------------------------
# # FAISS Build & Load
# # -----------------------------
# def build_vector_db(csv_path: str):
#     print(Fore.YELLOW + "Building FAISS DB...")
#     df = load_dataframe(csv_path)
#     docs = df_to_documents(df)

#     splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=30)
#     chunks = splitter.split_documents(docs)

#     embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
#     vectordb = FAISS.from_documents(chunks, embedder)
#     vectordb.save_local(FAISS_DIR)

#     print(Fore.GREEN + "FAISS saved.")
#     return vectordb


# def load_vector_db():
#     if not os.path.exists(FAISS_DIR):
#         return None

#     embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
#     return FAISS.load_local(
#         FAISS_DIR, embedder,
#         allow_dangerous_deserialization=True
#     )

# # -----------------------------
# # Deterministic Logic
# # -----------------------------

# def deterministic_answer(question: str, df: pd.DataFrame) -> Optional[pd.DataFrame]:
#     q = question.lower()

#     # Identify relevant columns
#     skill_cols = [c for c in df.columns if "skill" in c.lower()]
#     role_cols = [c for c in df.columns if "role" in c.lower()]
#     status_cols = [c for c in df.columns if "status" in c.lower()]
#     project_cols = [c for c in df.columns if "project" in c.lower()]
#     emp_id_cols = [c for c in df.columns if "emp" in c.lower()]

#     # Build list of all skills
#     all_skills = set()
#     for c in skill_cols:
#         for val in df[c].astype(str):
#             for s in val.split(","):
#                 if s.strip():
#                     all_skills.add(s.strip().lower())

#     # Extract skills in the question
#     detected_skills = [
#         s for s in all_skills if s in q
#     ]

#     cond = pd.Series(True, index=df.index)

#     # --- Filter by skills ---
#     if detected_skills:
#         cond &= df.apply(
#             lambda row: all(
#                 skill in " ".join(
#                     row[c].lower() for c in skill_cols
#                 )
#                 for skill in detected_skills
#             ),
#             axis=1
#         )

#     # --- Filter by role ---
#     if "data engineer" in q:
#         cond &= df["role"].str.lower().str.contains("data engineer")

#     if "frontend" in q:
#         cond &= df["role"].str.lower().str.contains("frontend")

#     if "backend" in q:
#         cond &= df["role"].str.lower().str.contains("backend")

#     if "ml engineer" in q:
#         cond &= df["role"].str.lower().str.contains("ml engineer")

#     # --- Filter by bench ---
#     if "bench" in q:
#         cond &= df["status"].str.lower().str.contains("bench")

#     # --- Employee ID Search ---
#     emp_match = re.search(r"(e\d{3})", q)
#     if emp_match:
#         emp_id = emp_match.group(1).upper()
#         cond &= df["emp_id"].str.upper() == emp_id

#     # --- If nothing matches return None ---
#     result = df[cond]
#     return result if len(result) > 0 else None


# def deterministic_answer(question: str, df: pd.DataFrame) -> Optional[pd.DataFrame]:
#     q = question.lower()

#     skill_cols = [c for c in df.columns if "skill" in c.lower()]
#     role_cols = [c for c in df.columns if "role" in c.lower()]
#     status_cols = [c for c in df.columns if "status" in c.lower()]
#     project_cols = [c for c in df.columns if "project" in c.lower()]
#     exp_cols = [c for c in df.columns if "exp" in c.lower()]

#     # Build skill list
#     skill_list = []
#     for c in skill_cols:
#         for val in df[c].astype(str):
#             for part in val.split(","):
#                 part = part.strip()
#                 if part:
#                     skill_list.append(part)
#     skill_list = list(set(skill_list))

#     # Skill filtering
#     skills_q = extract_skills(q, skill_list)

#     cond = pd.Series(True, index=df.index)

#     if skills_q:
#         cond &= df.apply(lambda r: match_skills(r, skills_q, skill_cols), axis=1)

#     # Bench queries
#     if "bench" in q:
#         cond &= df[status_cols].apply(
#             lambda r: r.str.lower().str.contains("bench").any(), axis=1
#         )

#     # Project queries
#     if "project" in q:
#         cond &= df[project_cols].apply(
#             lambda r: ~r.str.lower().isin(["none", "no project", "", "n/a"]).any(),
#             axis=1
#         )

#     # Experience
#     exp_match = re.search(r"(\d+)\s*year", q)
#     if exp_match and exp_cols:
#         years = int(exp_match.group(1))
#         cond &= df[exp_cols[0]].astype(str).str.extract(r"(\d+)")[0].astype(float) >= years

#     result = df[cond]
#     return result if len(result) > 0 else None

# # -----------------------------
# # RAG Wrapper
# # -----------------------------
# class TinyLlamaRAG:
#     """Name kept same for compatibility; NO TinyLlama is used."""

#     def __init__(self, csv_path):
#         self.df = load_dataframe(csv_path)

#         self.vectordb = load_vector_db()
#         if self.vectordb is None:
#             self.vectordb = build_vector_db(csv_path)

#         self.retriever = self.vectordb.as_retriever(search_kwargs={"k": 5})


import os
import re
import pandas as pd
from typing import List, Optional
from colorama import init, Fore

# LangChain-ish imports (matches your setup)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

init(autoreset=True)

# -----------------------------
# Config
# -----------------------------
CSV_PATH = "demo.csv"
FAISS_DIR = "faiss_db"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PAGE_SIZE = 10

# -----------------------------
# CSV utilities
# -----------------------------
def load_dataframe(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    return df

def df_to_documents(df: pd.DataFrame) -> List[Document]:
    docs: List[Document] = []
    for _, row in df.iterrows():
        text = " | ".join([f"{col}: {row[col]}" for col in df.columns])
        docs.append(Document(page_content=text))
    return docs

# -----------------------------
# FAISS utilities
# -----------------------------
def build_vector_db(csv_path: str):
    print(Fore.YELLOW + ">> Building FAISS vector DB ...")
    df = load_dataframe(csv_path)
    docs = df_to_documents(df)
    splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=30)
    chunks = splitter.split_documents(docs)
    embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    vectordb = FAISS.from_documents(chunks, embedder)
    vectordb.save_local(FAISS_DIR)
    print(Fore.GREEN + ">> FAISS DB saved!")
    return vectordb

def load_vector_db():
    if not os.path.exists(FAISS_DIR):
        return None
    embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    try:
        db = FAISS.load_local(FAISS_DIR, embedder, allow_dangerous_deserialization=True)
        return db
    except Exception as e:
        print(Fore.RED + f"Failed to load FAISS DB: {e}")
        return None

# -----------------------------
# Helper text/skill functions
# -----------------------------
def split_items(cell: str) -> List[str]:
    if cell is None:
        return []
    s = str(cell)
    parts = re.split(r"[,;/|]+", s)
    cleaned = [p.strip().lower() for p in parts if p and p.strip() not in ["", "-", "n/a"]]
    return cleaned

def get_skill_columns(df: pd.DataFrame) -> List[str]:
    return [c for c in df.columns if "skill" in c.lower() and "level" not in c.lower()]

def extract_skills(question: str, all_skills: List[str]) -> List[str]:
    q = question.lower()
    # split on common separators/words
    parts = re.split(r"\+|,| and |&|/", q)
    found = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        for s in all_skills:
            # look for exact token or substring match
            if s.lower() == p or s.lower() in p or p in s.lower():
                found.append(s)
    # also look for direct occurrence of known skill strings in the entire question
    for s in all_skills:
        if s.lower() in q and s not in found:
            found.append(s)
    return list(dict.fromkeys(found))  # preserve order, remove duplicates

def match_skills_exact_dynamic(row, skills_list: List[str], skill_columns: List[str]) -> bool:
    skills_in_row = []
    for col in skill_columns:
        if col in row and row[col]:
            skills_in_row += [s.strip().lower() for s in str(row[col]).split(",")]
    skills_in_row = list(set([s for s in skills_in_row if s]))
    return all(skill.lower() in skills_in_row for skill in skills_list)

# -----------------------------
# Deterministic Answer (merged + robust)
# -----------------------------
def deterministic_answer(question: str, df: pd.DataFrame) -> Optional[pd.DataFrame]:
    q = str(question).lower().strip()
    if not q:
        return None

    # auto-detect columns
    skill_cols = get_skill_columns(df)
    # fallback to any other skill-like columns if none found
    if not skill_cols:
        skill_cols = [c for c in df.columns if "skill" in c.lower()]

    role_cols = [c for c in df.columns if "role" in c.lower()]
    status_cols = [c for c in df.columns if "status" in c.lower()]
    project_cols = [c for c in df.columns if "project" in c.lower()]
    exp_cols = [c for c in df.columns if "exp" in c.lower() or "experience" in c.lower()]
    emp_cols = [c for c in df.columns if "emp" in c.lower()]

    # build full skill list present in CSV
    all_skills = set()
    for c in skill_cols:
        for cell in df[c].astype(str).tolist():
            for item in split_items(cell):
                all_skills.add(item)
    all_skills = sorted([s for s in all_skills if s])

    # build initial True mask
    cond = pd.Series(True, index=df.index)

    # 1) Employee ID direct lookup: E### or numeric
    emp_match = re.search(r"\b(e?\d{1,4})\b", q, flags=re.IGNORECASE)
    if emp_match:
        emp_id_q = emp_match.group(1).upper()
        # try common emp id columns
        for ec in emp_cols:
            if ec in df.columns:
                cond &= df[ec].astype(str).str.upper().str.contains(emp_id_q, na=False)
                # if we matched something, return immediately
                res = df[cond]
                if not res.empty:
                    return res
        # continue if no direct return

    # 2) Experience queries e.g., "more than 3 years"
    exp_match = re.search(r"(\d+)\s*(\+|years|yrs|y)\b", q)
    if exp_match and exp_cols:
        years = int(exp_match.group(1))
        exp_cond = pd.Series(False, index=df.index)
        for c in exp_cols:
            extracted = df[c].astype(str).str.extract(r"(\d+)")[0].fillna(0).astype(float)
            exp_cond |= extracted >= years
        cond &= exp_cond

    # 3) Skill detection
    skills_in_question = extract_skills(q, all_skills)
    if skills_in_question:
        cond &= df.apply(lambda row: match_skills_exact_dynamic(row, skills_in_question, skill_cols), axis=1)

    # 4) Bench/available detection (support several synonyms)
    bench_keywords = ["bench", "available", "idle", "free", "no project", "unassigned", "on bench"]
    if any(k in q for k in bench_keywords):
        if status_cols:
            cond &= df[status_cols].apply(lambda r: r.str.lower().str.contains("|".join(bench_keywords), case=False, na=False)).any(axis=1)
        # also consider current_project columns as criteria if present
        if project_cols:
            cond &= df[project_cols].apply(lambda r: r.str.lower().isin(["", "none", "no project", "n/a"]).any(), axis=1) | df[status_cols].apply(lambda r: r.str.lower().str.contains("|".join(bench_keywords), case=False, na=False)).any(axis=1)
        

    # 5) Project-related queries: "in project", "project B", "project a"
    if "project" in q:
        # if question specifically asks "who is in project X" check project name tokens
        for pc in project_cols:
            for val in df[pc].astype(str).unique():
                if val and val.strip() and val.lower() in q:
                    cond &= df[pc].astype(str).str.lower().str.contains(val.lower(), na=False)
        # if just "in project" or "project" without name -> ensure they have some project
        if any(k in q for k in ["in project", "on project", "project in", "project "]) and not any(val.lower() in q for val in df[project_cols].astype(str).unique()):
            cond &= ~df[project_cols].apply(lambda r: r.str.lower().isin(["", "none", "no project", "n/a"]).any(), axis=1)

    # 6) Role detection (data engineer, backend, frontend, ml engineer, etc.)
    for rc in role_cols:
        for val in df[rc].astype(str).unique():
            if val and val.strip() and val.lower() in q:
                cond &= df[rc].astype(str).str.lower().str.contains(val.lower(), na=False)
   
 # Assessment score > number
    score_match = re.search(r"(\d+)\s*(?:\+|greater|above|more)\s*(?:than)?\s*score", q) 
    if "assessment" in q and (">" in q or "greater" in q or "above" in q or "more" in q):
        num_match = re.search(r"(\d+)", q)
        if num_match:
           threshold = int(num_match.group(1))
           cond &= pd.to_numeric(df["assessment_score"], errors="coerce") > threshold
    # Final result
    res = df[cond]
    return res if not res.empty else None

# -----------------------------
# RAG wrapper
# -----------------------------
class TinyLlamaRAG:
    def __init__(self, csv_path: str):
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"CSV not found: {csv_path}")
        self.df = load_dataframe(csv_path)
        self.vectordb = load_vector_db()
        if self.vectordb is None:
            # build then load
            self.vectordb = build_vector_db(csv_path)
        self.retriever = self.vectordb.as_retriever(search_kwargs={"k": 6})
import os
import re
import pandas as pd
from typing import List, Optional
from colorama import init, Fore

# LangChain imports
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

init(autoreset=True)

# -----------------------------
# Config
# -----------------------------
CSV_PATH = "demo.csv"
FAISS_DIR = "faiss_db"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PAGE_SIZE = 10

# -----------------------------
# CSV utilities
# -----------------------------
def load_dataframe(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    return df


def df_to_documents(df: pd.DataFrame) -> List[Document]:
    docs = []
    for _, row in df.iterrows():
        text = " | ".join([f"{col}: {row[col]}" for col in df.columns])
        docs.append(Document(page_content=text))
    return docs


# -----------------------------
# FAISS utilities
# -----------------------------
def build_vector_db(csv_path: str):
    print(Fore.YELLOW + ">> Building FAISS vector DB ...")
    df = load_dataframe(csv_path)
    docs = df_to_documents(df)

    splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=30)
    chunks = splitter.split_documents(docs)

    embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    vectordb = FAISS.from_documents(chunks, embedder)
    vectordb.save_local(FAISS_DIR)

    print(Fore.GREEN + ">> FAISS DB saved!")
    return vectordb


def load_vector_db():
    if not os.path.exists(FAISS_DIR):
        return None
    embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    try:
        return FAISS.load_local(
            FAISS_DIR, embedder, allow_dangerous_deserialization=True
        )
    except Exception as e:
        print(Fore.RED + f"Failed to load FAISS DB: {e}")
        return None


# -----------------------------
# Text & Skill Helpers
# -----------------------------
def split_items(cell: str) -> List[str]:
    if cell is None:
        return []
    parts = re.split(r"[,;/|]+", str(cell))
    return [p.strip().lower() for p in parts if p.strip()]


def get_skill_columns(df: pd.DataFrame) -> List[str]:
    return [c for c in df.columns if "skill" in c.lower() and "level" not in c.lower()]


def extract_skills(question: str, all_skills: List[str]) -> List[str]:
    q = question.lower()
    parts = re.split(r"\+|,| and |&|/", q)
    found = []

    for p in parts:
        p = p.strip()
        if not p:
            continue
        for s in all_skills:
            if s.lower() in p or p in s.lower():
                found.append(s)

    for s in all_skills:
        if s.lower() in q and s not in found:
            found.append(s)

    return list(dict.fromkeys(found))


def match_skills_exact_dynamic(row, skills_list, skill_cols):
    skills = []
    for col in skill_cols:
        skills.extend(split_items(row[col]))
    return all(s.lower() in skills for s in skills_list)


# -----------------------------
# Deterministic Answer (Core Logic)
# -----------------------------
def deterministic_answer(question: str, df: pd.DataFrame) -> Optional[pd.DataFrame]:
    q = question.lower().strip()
    if not q:
        return None

    skill_cols = get_skill_columns(df)
    if not skill_cols:
        skill_cols = [c for c in df.columns if "skill" in c.lower()]

    role_cols = [c for c in df.columns if "role" in c.lower()]
    status_cols = [c for c in df.columns if "status" in c.lower()]
    project_cols = [c for c in df.columns if "project" in c.lower()]
    exp_cols = [c for c in df.columns if "exp" in c.lower()]
    emp_cols = [c for c in df.columns if "emp" in c.lower()]

    # Build total skill list
    all_skills = sorted(
        list(
            set(
                s
                for c in skill_cols
                for cell in df[c].astype(str)
                for s in split_items(cell)
            )
        )
    )

    cond = pd.Series(True, index=df.index)

    # -------- Employee ID Search --------
    emp_match = re.search(r"\b(e\d{3})\b", q)
    if emp_match:
        emp_id = emp_match.group(1).upper()
        for col in emp_cols:
            cond &= df[col].astype(str).str.upper() == emp_id

    # -------- Experience --------
    exp_match = re.search(r"(\d+)\s*year", q)
    if exp_match and exp_cols:
        years = int(exp_match.group(1))
        cond &= df[exp_cols[0]].astype(str).str.extract(r"(\d+)").astype(float) >= years

    # -------- Skills --------
    q_skills = extract_skills(q, all_skills)
    if q_skills:
        cond &= df.apply(lambda row: match_skills_exact_dynamic(row, q_skills, skill_cols), axis=1)

    # -------- Bench Check --------
    if "bench" in q or "available" in q:
        for col in status_cols:
            cond &= df[col].str.lower().str.contains("bench")

    # -------- Project --------
    if "project" in q:
        for col in project_cols:
            cond &= df[col].astype(str).str.lower() != ""

    # -------- Assessment Score > X --------
    if "assessment" in q and any(k in q for k in [">", "greater", "above", "more"]):
        num = re.search(r"(\d+)", q)
        if num:
            threshold = int(num.group(1))
            cond &= pd.to_numeric(df["assessment_score"], errors="coerce") > threshold

    result = df[cond]
    return result if not result.empty else None


# -----------------------------
# RAG Wrapper
# -----------------------------
class TinyLlamaRAG:
    def __init__(self, csv_path):
        self.df = load_dataframe(csv_path)

        self.vectordb = load_vector_db()
        if self.vectordb is None:
            self.vectordb = build_vector_db(csv_path)

        self.retriever = self.vectordb.as_retriever(search_kwargs={"k": 6})
