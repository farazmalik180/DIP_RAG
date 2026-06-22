import os
import uuid
import json
import requests
from pypdf import PdfReader
import docx
from pinecone import Pinecone, ServerlessSpec
from backend.config import load_config

CATALOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "documents_catalog.json")

# Global references for lazy loading
_pinecone_index = None

def get_pinecone_client_and_index():
    global _pinecone_index
    if _pinecone_index is None:
        config = load_config()
        api_key = config.get("pinecone_api_key", "").strip()
        index_name = config.get("pinecone_index", "").strip()
        
        if not api_key:
            raise ValueError("Pinecone API Key is missing. Please add it in the Settings panel.")
        if not index_name:
            raise ValueError("Pinecone Index Name is missing. Please add it in the Settings panel.")
            
        pc = Pinecone(api_key=api_key)
        
        # Check if index exists, and create if not
        try:
            existing_indexes = [idx.name for idx in pc.list_indexes()]
        except Exception as e:
            print(f"Error listing Pinecone indexes: {e}")
            existing_indexes = []
            
        if index_name not in existing_indexes:
            print(f"Index '{index_name}' not found. Attempting to create Serverless index...")
            try:
                pc.create_index(
                    name=index_name,
                    dimension=768,  # Nomic Embed Text size
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region="us-east-1"
                    )
                )
                print(f"Serverless index '{index_name}' created successfully. Waiting for initialization...")
                import time
                time.sleep(5)  # Wait for index to spin up
            except Exception as e:
                print(f"Failed to create index automatically: {e}")
                # We can try to proceed if the index is already in setup
                
        _pinecone_index = pc.Index(index_name)
        print(f"Successfully connected to Pinecone index: {index_name}")
        
    return _pinecone_index

def get_embeddings(texts, task_type="search_document"):
    """
    Retrieves embeddings from Nomic Embed API (nomic-embed-text-v1.5)
    """
    config = load_config()
    nomic_key = config.get("nomic_api_key", "").strip()
    
    if not nomic_key:
        raise ValueError("Nomic API Key is missing. Please add it in the Settings panel.")
        
    url = "https://api-atlas.nomic.ai/v1/embedding/text"
    headers = {
        "Authorization": f"Bearer {nomic_key}",
        "Content-Type": "application/json"
    }
    
    is_single = isinstance(texts, str)
    text_list = [texts] if is_single else list(texts)
    
    payload = {
        "texts": text_list,
        "model": "nomic-embed-text-v1.5",
        "task_type": task_type
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=20)
        if response.status_code == 200:
            data = response.json()
            embeddings = data.get("embeddings")
            if not embeddings:
                raise ValueError(f"No embeddings returned in Nomic response: {data}")
            return embeddings[0] if is_single else embeddings
        else:
            raise ValueError(f"Nomic API returned status {response.status_code}: {response.text}")
    except Exception as e:
        raise RuntimeError(f"Error contacting Nomic Embedding API: {str(e)}")

def split_text(text, chunk_size=800, chunk_overlap=150):
    """
    Custom zero-dependency character-boundary text splitter.
    Splits text on logical breaks (newlines, sentences, words) within size limits.
    """
    chunks = []
    if not text or not text.strip():
        return chunks
        
    if len(text) <= chunk_size:
        return [text.strip()]
        
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + chunk_size
        if end >= text_len:
            chunks.append(text[start:].strip())
            break
            
        # Look for a logical split point in the overlap region
        split_point = -1
        search_start = max(start, end - chunk_overlap)
        search_range = text[search_start:end]
        
        # 1. Try double newline (paragraph break)
        pos = search_range.rfind("\n\n")
        if pos != -1:
            split_point = search_start + pos + 2
        else:
            # 2. Try single newline
            pos = search_range.rfind("\n")
            if pos != -1:
                split_point = search_start + pos + 1
            else:
                # 3. Try sentence boundary (. , ? , !)
                for punc in [". ", "? ", "! "]:
                    pos = search_range.rfind(punc)
                    if pos != -1:
                        split_point = search_start + pos + len(punc)
                        break
                
                # 4. Try word boundary (space)
                if split_point == -1:
                    pos = search_range.rfind(" ")
                    if pos != -1:
                        split_point = search_start + pos + 1
                        
        # Fallback if no logical break is found
        if split_point == -1 or split_point <= start:
            split_point = end
            
        chunks.append(text[start:split_point].strip())
        start = split_point
        
    # Filter out empty chunks
    return [c for c in chunks if c]

def extract_text_from_file(file_path):
    """
    Parses PDF, DOCX, TXT, MD, PY. Returns a list of dicts: [{'text': str, 'page': int}]
    """
    _, ext = os.path.splitext(file_path.lower())
    parsed_pages = []

    if ext == ".pdf":
        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                parsed_pages.append({
                    "text": text,
                    "page": i + 1
                })
    elif ext == ".docx":
        doc = docx.Document(file_path)
        # Treat Word doc paragraphs in groups as "pages" or just merge them
        full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
        if full_text:
            parsed_pages.append({
                "text": full_text,
                "page": 1
            })
    elif ext in [".txt", ".md", ".py"]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            full_text = f.read()
        if full_text.strip():
            parsed_pages.append({
                "text": full_text,
                "page": 1
            })
    else:
        raise ValueError(f"Unsupported file format: {ext}")
    
    return parsed_pages

# Catalog tracking methods to avoid slow full-index scans in Pinecone
def load_catalog():
    if not os.path.exists(CATALOG_FILE):
        return {}
    try:
        with open(CATALOG_FILE, "r") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading document catalog: {e}")
        return {}

def save_catalog(catalog):
    try:
        with open(CATALOG_FILE, "w") as f:
            json.dump(catalog, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving document catalog: {e}")
        return False

def ingest_document(file_path, chunk_size=800, chunk_overlap=150):
    index = get_pinecone_client_and_index()
    doc_name = os.path.basename(file_path)
    
    # 1. Extract text page-by-page
    parsed_pages = extract_text_from_file(file_path)
    if not parsed_pages:
        return 0
    
    # 2. Chunk text
    chunks_to_insert = []
    chunk_counter = 0
    
    for page_data in parsed_pages:
        text = page_data["text"]
        page_num = page_data["page"]
        
        page_chunks = split_text(text, chunk_size, chunk_overlap)
        for chunk_text in page_chunks:
            chunk_counter += 1
            chunks_to_insert.append({
                "id": f"{doc_name}#chunk_{chunk_counter}_{str(uuid.uuid4())[:8]}",
                "text": chunk_text,
                "page": page_num,
                "chunk_idx": chunk_counter
            })
            
    if not chunks_to_insert:
        return 0
        
    # 3. Create embeddings in batches (Nomic max is typically 100 or so)
    texts_batch = [c["text"] for c in chunks_to_insert]
    embeddings = get_embeddings(texts_batch, task_type="search_document")
    
    # 4. Insert into Pinecone
    vectors = []
    for idx, item in enumerate(chunks_to_insert):
        vectors.append({
            "id": item["id"],
            "values": embeddings[idx],
            "metadata": {
                "document_name": doc_name,
                "text": item["text"],
                "page": item["page"],
                "chunk_index": item["chunk_idx"],
                "total_chunks": len(chunks_to_insert)
            }
        })
        
    # Upsert in batches of 100
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        index.upsert(vectors=vectors[i:i+batch_size])
        
    # 5. Save in local catalog for offline lookup
    catalog = load_catalog()
    catalog[doc_name] = {
        "name": doc_name,
        "chunks_count": len(chunks_to_insert),
        "pages_count": len(parsed_pages)
    }
    save_catalog(catalog)
        
    return len(chunks_to_insert)

def search_similar_chunks(query, limit=5):
    try:
        index = get_pinecone_client_and_index()
    except Exception as e:
        print(f"Skipping retrieval: {e}")
        return []
        
    # Generate query vector with task_type='search_query'
    query_vector = get_embeddings(query, task_type="search_query")
    
    results = index.query(
        vector=query_vector,
        top_k=limit,
        include_metadata=True
    )
    
    hits = []
    matches = results.get("matches", [])
    for m in matches:
        metadata = m.get("metadata", {})
        hits.append({
            "score": m.get("score", 0.0),
            "text": metadata.get("text", ""),
            "document_name": metadata.get("document_name", "Unknown File"),
            "page": metadata.get("page"),
            "chunk_index": metadata.get("chunk_index"),
            "total_chunks": metadata.get("total_chunks")
        })
    return hits

def get_all_indexed_documents():
    # Return documents catalog records
    catalog = load_catalog()
    return list(catalog.values())

def delete_document_by_name(doc_name):
    index = get_pinecone_client_and_index()
    
    # Pinecone deletes by metadata filter
    index.delete(filter={"document_name": {"$eq": doc_name}})
    
    # Remove from local catalog
    catalog = load_catalog()
    if doc_name in catalog:
        del catalog[doc_name]
        save_catalog(catalog)
    return True
