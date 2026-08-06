import streamlit as st
import os
import shutil

from backend.config import load_config, save_config
from backend.rag_engine import ingest_document, get_all_indexed_documents, delete_document_by_name
from backend.agent import chat_with_rag, generate_quiz, generate_flashcards

st.set_page_config(page_title="DIP RAG Study Buddy", page_icon="🎓", layout="wide")

# Directory setup (similar to backend/app.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "documents")
UPLOAD_DIR = os.path.join(BASE_DIR, "temp_uploads")
os.makedirs(DOCS_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

def update_config(key, value):
    config = load_config()
    config[key] = value
    save_config(config)

config = load_config()

# Sidebar for settings
with st.sidebar:
    st.header("Settings")
    # API keys
    pinecone_key = st.text_input("Pinecone API Key", type="password", value=config.get("pinecone_api_key", ""))
    pinecone_idx = st.text_input("Pinecone Index", value=config.get("pinecone_index", "dip-rag-index"))
    nomic_key = st.text_input("Nomic API Key", type="password", value=config.get("nomic_api_key", ""))
    groq_key = st.text_input("Groq API Key", type="password", value=config.get("groq_api_key", ""))
    
    if st.button("Save Settings"):
        update_config("pinecone_api_key", pinecone_key)
        update_config("pinecone_index", pinecone_idx)
        update_config("nomic_api_key", nomic_key)
        update_config("groq_api_key", groq_key)
        st.success("Settings saved!")
        st.rerun()

# Main App Navigation
tab1, tab2, tab3, tab4 = st.tabs(["💬 Chat Tutor", "📝 Practice Quiz", "📇 Flashcards", "📚 Library"])

with tab1:
    st.header("DIP Agent Chat")
    
    mode_options = ["exam_prep", "socratic_tutor", "simple_explainer"]
    current_mode = config.get("system_prompt_mode", "exam_prep")
    mode_index = mode_options.index(current_mode) if current_mode in mode_options else 0
    
    mode = st.selectbox("Tutor Mode", mode_options, index=mode_index, format_func=lambda x: {
        "exam_prep": "📝 Exam Prep Mode",
        "socratic_tutor": "🎓 Socratic Mode",
        "simple_explainer": "💡 Simple Analogy Mode"
    }.get(x, x))
    
    if mode != current_mode:
        update_config("system_prompt_mode", mode)

    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()
    
    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])
        
    if prompt := st.chat_input("Ask a question about digital image processing..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.chat_message("user").write(prompt)
        
        with st.spinner("Thinking..."):
            response_data = chat_with_rag(prompt, st.session_state.messages, load_config())
            
            # Response might be a string (error) or dict
            if isinstance(response_data, str):
                response_text = response_data
                sources = []
            else:
                response_text = response_data.get("response", "Error getting response.")
                sources = response_data.get("sources", [])
                
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            
            with st.chat_message("assistant"):
                st.write(response_text)
                if sources:
                    with st.expander("View Sources"):
                        for s in sources:
                            st.write(f"- **{s['document_name']}** (Page {s['page']})")

with tab2:
    st.header("Practice Quiz")
    quiz_topic = st.text_input("Topic for Quiz", placeholder="e.g., Fourier Transforms")
    
    if st.button("Generate Quiz"):
        if quiz_topic:
            with st.spinner("Generating..."):
                quiz = generate_quiz(quiz_topic, load_config())
                st.session_state.quiz = quiz
        else:
            st.warning("Please enter a topic.")
            
    if "quiz" in st.session_state:
        for i, q in enumerate(st.session_state.quiz):
            st.subheader(f"Q{i+1}: {q.get('question', '')}")
            
            options = q.get('options', [])
            if not options:
                continue
                
            choice = st.radio("Select an answer:", options, key=f"q_{i}")
            
            if st.button(f"Check Answer {i+1}", key=f"check_{i}"):
                correct_idx = q.get("correct_index", -1)
                if correct_idx >= 0 and correct_idx < len(options):
                    if choice == options[correct_idx]:
                        st.success("Correct!")
                    else:
                        st.error(f"Incorrect. The correct answer is: {options[correct_idx]}")
                    st.info(q.get("explanation", ""))

with tab3:
    st.header("Flashcards")
    fc_topic = st.text_input("Topic for Flashcards", placeholder="e.g., Morphological Operations")
    
    if st.button("Generate Flashcards"):
        if fc_topic:
            with st.spinner("Generating..."):
                flashcards = generate_flashcards(fc_topic, load_config())
                st.session_state.flashcards = flashcards
        else:
            st.warning("Please enter a topic.")
            
    if "flashcards" in st.session_state:
        cols = st.columns(2)
        for i, card in enumerate(st.session_state.flashcards):
            col = cols[i % 2]
            with col.expander(card.get("term", f"Card {i+1}")):
                st.write(card.get("definition", ""))

with tab4:
    st.header("Document Library")
    
    st.write("Upload course materials to empower your Study Buddy!")
    uploaded_file = st.file_uploader("Upload a new document (PDF, DOCX, TXT, MD, PY)")
    
    if uploaded_file is not None:
        if st.button("Ingest Document"):
            if not config.get("pinecone_api_key") or not config.get("nomic_api_key"):
                st.error("Please configure Pinecone and Nomic API keys in Settings first.")
            else:
                with st.spinner("Uploading and indexing (this may take a minute)..."):
                    file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
                    docs_path = os.path.join(DOCS_DIR, uploaded_file.name)
                    
                    with open(file_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    shutil.copyfile(file_path, docs_path)
                    
                    try:
                        num_chunks = ingest_document(docs_path, config.get("chunk_size", 800), config.get("chunk_overlap", 150))
                        st.success(f"Successfully ingested {uploaded_file.name} into {num_chunks} vector chunks.")
                    except Exception as e:
                        st.error(f"Error during ingestion: {e}")
                    finally:
                        if os.path.exists(file_path):
                            os.remove(file_path)
    
    st.divider()
    st.subheader("Indexed Documents")
    try:
        docs = get_all_indexed_documents()
        if not docs:
            st.info("No documents found in the index.")
        else:
            for doc in docs:
                col1, col2, col3 = st.columns([3, 1, 1])
                col1.write(f"**{doc.get('name', 'Unknown')}**")
                col2.write(f"Chunks: {doc.get('chunks_count', 'N/A')}")
                if col3.button("Delete", key=f"del_{doc.get('name')}"):
                    with st.spinner("Deleting..."):
                        delete_document_by_name(doc['name'])
                        
                        # Clean up physical file if it exists
                        physical_path = os.path.join(DOCS_DIR, doc['name'])
                        if os.path.exists(physical_path):
                            os.remove(physical_path)
                            
                        st.success(f"Deleted {doc['name']}")
                        st.rerun()
    except Exception as e:
        st.error(f"Error loading documents: {e}")
