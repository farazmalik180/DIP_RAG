import os
import json

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")

DEFAULT_CONFIG = {
    "pinecone_api_key": "",
    "pinecone_index": "dip-rag-index",
    "pinecone_environment": "us-east-1",  # region / cloud info if needed
    "nomic_api_key": "",
    "groq_api_key": "",
    "groq_model": "llama-3.3-70b-versatile",
    "chunk_size": 800,
    "chunk_overlap": 150,
    "temperature": 0.3,
    "system_prompt_mode": "exam_prep"  # socratic_tutor, exam_prep, simple_explainer
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r") as f:
            user_config = json.load(f)
            # Ensure all default keys exist
            config = DEFAULT_CONFIG.copy()
            config.update(user_config)
            return config
    except Exception as e:
        print(f"Error loading config, returning defaults: {e}")
        return DEFAULT_CONFIG.copy()

def save_config(config):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving config: {e}")
        return False
