import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

import os
import shutil
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.vectorstores import InMemoryVectorStore

# ─── App Setup ───────────────────────────────────────────────────────────────

app = FastAPI(title="RAG PDF Q&A API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Global State ─────────────────────────────────────────────────────────────

UPLOAD_DIR = Path("./uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

state: dict = {
    "vectordb": None,
    "filenames": [],        # list of all loaded PDF filenames
    "file_paths": [],       # list of all saved file paths on disk
    "num_chunks": 0,        # total chunks across all PDFs
    "chunks_per_file": {},  # {filename: chunk_count}
}

# ─── Models ───────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: int


class StatusResponse(BaseModel):
    loaded: bool
    filenames: List[str]
    num_chunks: int
    chunks_per_file: dict


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _build_embeddings():
    return GoogleGenerativeAIEmbeddings(model="gemini-embedding-2-preview")


def _build_llm():
    return ChatGoogleGenerativeAI(model="gemini-3.6-flash")


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/status", response_model=StatusResponse)
def get_status():
    """Return current loaded PDFs status."""
    return StatusResponse(
        loaded=state["vectordb"] is not None,
        filenames=state["filenames"],
        num_chunks=state["num_chunks"],
        chunks_per_file=state["chunks_per_file"],
    )


@app.post("/upload")
async def upload_pdfs(files: List[UploadFile] = File(...)):
    """Upload one or more PDFs, chunk them, embed them, and ADD to the shared vector store."""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    results = []
    errors = []
    embeddings = _build_embeddings()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            errors.append({"filename": file.filename, "error": "Only PDF files are supported."})
            continue

        # Skip if already loaded
        if file.filename in state["filenames"]:
            errors.append({"filename": file.filename, "error": "This PDF is already loaded."})
            continue

        file_path = UPLOAD_DIR / file.filename
        try:
            # Save uploaded file
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)

            # Load & split
            loader = PyPDFLoader(str(file_path))
            docs = loader.load()
            chunks = splitter.split_documents(docs)

            # Embed & add to vector store (create if first upload, else append)
            if state["vectordb"] is None:
                state["vectordb"] = InMemoryVectorStore.from_documents(
                    documents=chunks,
                    embedding=embeddings,
                )
            else:
                state["vectordb"].add_documents(documents=chunks)

            # Update global state
            state["filenames"].append(file.filename)
            state["file_paths"].append(str(file_path))
            state["chunks_per_file"][file.filename] = len(chunks)
            state["num_chunks"] += len(chunks)

            results.append({
                "filename": file.filename,
                "num_pages": len(docs),
                "num_chunks": len(chunks),
            })

        except Exception as e:
            # Cleanup failed file
            if file_path.exists():
                file_path.unlink()
            errors.append({"filename": file.filename, "error": str(e)})

    if not results and errors:
        raise HTTPException(status_code=500, detail={"errors": errors})

    return {
        "message": f"✅ Processed {len(results)} file(s) successfully.",
        "processed": results,
        "errors": errors,
        "total_chunks": state["num_chunks"],
        "total_files": len(state["filenames"]),
    }


@app.delete("/remove/{filename}")
def remove_pdf(filename: str):
    """Remove a single PDF from the vector store and disk, then rebuild embeddings."""
    if filename not in state["filenames"]:
        raise HTTPException(status_code=404, detail=f"'{filename}' is not currently loaded.")

    # Remove file from disk
    file_path = UPLOAD_DIR / filename
    if file_path.exists():
        file_path.unlink()

    # Remove from state tracking
    state["filenames"].remove(filename)
    removed_chunks = state["chunks_per_file"].pop(filename, 0)
    state["num_chunks"] -= removed_chunks
    if str(file_path) in state["file_paths"]:
        state["file_paths"].remove(str(file_path))

    # Rebuild vector store from remaining PDFs
    if state["filenames"]:
        embeddings = _build_embeddings()
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        all_chunks = []
        for remaining_file in state["filenames"]:
            remaining_path = UPLOAD_DIR / remaining_file
            loader = PyPDFLoader(str(remaining_path))
            docs = loader.load()
            all_chunks.extend(splitter.split_documents(docs))

        state["vectordb"] = InMemoryVectorStore.from_documents(
            documents=all_chunks,
            embedding=embeddings,
        )
        # Recalculate chunk counts
        state["num_chunks"] = len(all_chunks)
    else:
        state["vectordb"] = None
        state["num_chunks"] = 0

    return {
        "message": f"🗑️ '{filename}' removed successfully.",
        "remaining_files": state["filenames"],
        "total_chunks": state["num_chunks"],
    }


@app.post("/query", response_model=QueryResponse)
def query_pdf(body: QueryRequest):
    """Answer a question using context from all loaded PDFs."""
    if state["vectordb"] is None:
        raise HTTPException(status_code=400, detail="No PDFs loaded. Please upload at least one PDF first.")

    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        # Similarity search across all loaded docs
        retrieved_docs = state["vectordb"].similarity_search(body.question, k=4)
        context = "\n\n".join(doc.page_content for doc in retrieved_docs)

        # Build prompt
        file_list = ", ".join(state["filenames"])
        prompt = f"""You are a helpful assistant. Answer the question based ONLY on the context provided below.
The context is extracted from the following document(s): {file_list}
If the answer is not in the context, say "I couldn't find that information in the uploaded PDF(s)."

Context:
{context}

Question: {body.question}

Answer:"""

        # Generate answer
        llm = _build_llm()
        response = llm.invoke(prompt)

        # Extract text from response
        if isinstance(response.content, str):
            answer = response.content
        elif isinstance(response.content, list):
            answer = " ".join(
                part["text"] if isinstance(part, dict) and "text" in part else str(part)
                for part in response.content
            )
        else:
            answer = str(response.content)

        return QueryResponse(answer=answer.strip(), sources=len(retrieved_docs))

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@app.delete("/clear")
def clear_all():
    """Clear ALL loaded PDFs, vector store, and uploaded files from disk."""
    if state["vectordb"] is None and not state["filenames"]:
        raise HTTPException(status_code=400, detail="No PDFs are currently loaded.")

    cleared = list(state["filenames"])

    # Delete all files from disk
    for fp in state["file_paths"]:
        p = Path(fp)
        if p.exists():
            p.unlink()

    # Reset state completely
    state["vectordb"] = None
    state["filenames"] = []
    state["file_paths"] = []
    state["num_chunks"] = 0
    state["chunks_per_file"] = {}

    return {
        "message": f"🗑️ Cleared {len(cleared)} PDF(s) and reset context.",
        "cleared_files": cleared,
    }


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
