import os
import shutil
from fastapi import FastAPI, File, UploadFile, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any

from backend.config import load_config, save_config
from backend.rag_engine import (
    ingest_document, 
    get_all_indexed_documents, 
    delete_document_by_name
)
from backend.agent import chat_with_rag, generate_quiz, generate_flashcards

app = FastAPI(title="Digital Image Processing RAG Study Buddy")

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Workspace directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "temp_uploads")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
DOCS_DIR = os.path.join(BASE_DIR, "documents")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)

@app.on_event("startup")
def scan_and_ingest_local_folder():
    config = load_config()
    
    # Check if API keys are set up. If not, bypass startup scan silently
    if not config.get("pinecone_api_key") or not config.get("nomic_api_key"):
        print("API keys are not configured yet. Skipping startup folder scan.")
        return
        
    import threading
    def do_sync():
        try:
            indexed_docs = {doc["name"] for doc in get_all_indexed_documents()}
        except Exception as e:
            print(f"Error checking indexed documents at startup: {e}")
            indexed_docs = set()

        chunk_size = config.get("chunk_size", 800)
        chunk_overlap = config.get("chunk_overlap", 150)

        for filename in os.listdir(DOCS_DIR):
            _, ext = os.path.splitext(filename.lower())
            if ext in [".pdf", ".docx", ".txt", ".md", ".py"]:
                if filename not in indexed_docs:
                    file_path = os.path.join(DOCS_DIR, filename)
                    print(f"Auto-ingesting local lecture: {filename}...")
                    try:
                        num_chunks = ingest_document(file_path, chunk_size, chunk_overlap)
                        print(f"Successfully auto-ingested {filename} into {num_chunks} vector chunks.")
                    except Exception as e:
                        print(f"Error auto-ingesting local file {filename}: {e}")

    # Launch folder scan in a daemon background thread so FastAPI boots instantly
    threading.Thread(target=do_sync, daemon=True).start()

# Pydantic models for request bodies
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    query: str
    history: List[ChatMessage]

class TopicRequest(BaseModel):
    topic: str

# Endpoints
@app.get("/api/settings")
def get_settings():
    return load_config()

@app.post("/api/settings")
def update_settings(settings: Dict[str, Any] = Body(...)):
    success = save_config(settings)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to save settings.")
    return {"status": "success", "message": "Settings updated successfully."}

@app.get("/api/documents")
def list_documents():
    try:
        return get_all_indexed_documents()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@app.post("/api/documents")
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename
    _, ext = os.path.splitext(filename.lower())
    if ext not in [".pdf", ".docx", ".txt", ".md", ".py"]:
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF, DOCX, TXT, MD or Python files.")
    
    file_path = os.path.join(UPLOAD_DIR, filename)
    docs_path = os.path.join(DOCS_DIR, filename)
    
    try:
        # Save file to temp path
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Copy to local persistent documents/ folder
        shutil.copyfile(file_path, docs_path)
            
        config = load_config()
        chunk_size = config.get("chunk_size", 800)
        chunk_overlap = config.get("chunk_overlap", 150)
        
        # Ingest into Pinecone index
        num_chunks = ingest_document(docs_path, chunk_size, chunk_overlap)
        
        return {
            "status": "success", 
            "filename": filename, 
            "chunks_created": num_chunks,
            "message": f"Successfully ingested {filename} into {num_chunks} vector chunks."
        }
    except Exception as e:
        # If ingestion failed, clean up persistent file
        if os.path.exists(docs_path):
            os.remove(docs_path)
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    finally:
        # Clean up temp file
        if os.path.exists(file_path):
            os.remove(file_path)

@app.delete("/api/documents/{doc_name}")
def delete_document(doc_name: str):
    try:
        success = delete_document_by_name(doc_name)
        if success:
            # Delete physical file from documents/ directory too
            physical_path = os.path.join(DOCS_DIR, doc_name)
            if os.path.exists(physical_path):
                os.remove(physical_path)
            return {"status": "success", "message": f"Deleted document '{doc_name}' from index and library."}
        else:
            raise HTTPException(status_code=404, detail=f"Document '{doc_name}' not found.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")

@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        config = load_config()
        history_dict = [{"role": msg.role, "content": msg.content} for msg in request.history]
        result = chat_with_rag(request.query, history_dict, config)
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

@app.post("/api/quiz")
def quiz(request: TopicRequest):
    try:
        config = load_config()
        questions = generate_quiz(request.topic, config)
        return {"questions": questions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating quiz: {str(e)}")

@app.post("/api/flashcards")
def flashcards(request: TopicRequest):
    try:
        config = load_config()
        cards = generate_flashcards(request.topic, config)
        return {"flashcards": cards}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating flashcards: {str(e)}")

# Mount static files (this MUST be defined last to not overshadow API routes)
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
