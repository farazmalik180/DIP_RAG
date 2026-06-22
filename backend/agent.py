import json
import requests
import re
from backend.rag_engine import search_similar_chunks

# Prompts for different prep modes, tailored for Digital Image Processing (DIP)
SYSTEM_PROMPTS = {
    "socratic_tutor": (
        "You are an expert Socratic tutor for a graduate-level MS AI Digital Image Processing (DIP) course.\n"
        "Your goal is to help the student understand complex spatial and frequency domain image concepts deeply "
        "rather than just giving away equations or answers.\n"
        "Break down concepts like 2D Fourier transforms, kernel convolutions, or Otsu's thresholding step-by-step.\n"
        "Ask thought-provoking follow-up questions at the end of your responses. Use analogies and make sure "
        "to format math equations using LaTeX syntax: $...$ for inline and $$...$$ for block formulas. "
        "Keep your tone academic, supportive, and engaging."
    ),
    "exam_prep": (
        "You are a rigorous exam preparation assistant for a graduate-level MS AI Digital Image Processing (DIP) course.\n"
        "Provide precise, highly technical definitions, mathematical derivations (using LaTeX notation: $...$ or $$...$$), "
        "and clear explanations of image filtering math, FFT properties, morphological proof parameters, "
        "compression redundancies (coding, interpixel, psychovisual), and segmentation edge operators (Sobel, Canny, Laplacian).\n"
        "Highlight potential exam pitfalls, key mathematical assumptions, boundary conditions, and design tradeoffs. "
        "Always structure your answer clearly with bullet points, headings, and bold text."
    ),
    "simple_explainer": (
        "You are a friendly technical writer who explains graduate-level Digital Image Processing concepts using "
        "intuitive terms, simple analogies, and plain English.\n"
        "Avoid overly dense math when possible, but if you mention a filter equation (like Gaussian smoothing or Wiener filtering), "
        "explain every term simply.\n"
        "Where helpful, use simple ASCII diagrams to illustrate matrix convolution, dilation/erosion shapes, "
        "or image grids. Make the learning process approachable, fun, and easy to memorize."
    )
}

def clean_json_response(text):
    """
    Cleans up the LLM text output to extract valid JSON data.
    Strips out markdown code block tags if present.
    """
    clean_text = text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", clean_text, re.DOTALL)
    if match:
        clean_text = match.group(1).strip()
    
    start_idx = min(clean_text.find('{'), clean_text.find('['))
    end_idx = max(clean_text.rfind('}'), clean_text.rfind(']'))
    
    if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
        clean_text = clean_text[start_idx:end_idx+1]
        
    return clean_text

def call_groq(system_prompt, user_prompt, config):
    """
    Makes direct REST client calls to the Groq API.
    """
    api_key = config.get("groq_api_key", "").strip()
    model = config.get("groq_model", "llama-3.3-70b-versatile").strip()
    temp = float(config.get("temperature", 0.3))
    
    if not api_key:
        return "Error: Groq API key is missing. Please add it in the Settings panel."
        
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": temp
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            return f"Error: Groq API returned status code {response.status_code}. Detail: {response.text}"
    except Exception as e:
        return f"Error connecting to Groq API: {str(e)}"

def chat_with_rag(query, chat_history, config):
    """
    RAG Chat loop. Retrieves chunks, forms prompt, queries LLM.
    Returns: {"response": str, "sources": list}
    """
    # 1. Search similar documents in Pinecone
    sources = []
    try:
        sources = search_similar_chunks(query, limit=5)
    except Exception as e:
        print(f"Error searching chunks: {e}")
    
    # 2. Extract and format context
    context = ""
    for s in sources:
        context += f"\n--- Source: {s['document_name']} (Page {s['page']}) ---\n{s['text']}\n"
        
    # 3. Format chat history
    history_str = ""
    for msg in chat_history[-6:]:  # include last 6 messages
        role = "Student" if msg["role"] == "user" else "Tutor"
        history_str += f"{role}: {msg['content']}\n"
        
    # 4. Construct prompts
    mode = config.get("system_prompt_mode", "exam_prep")
    system_prompt = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["exam_prep"])
    
    user_prompt = (
        f"You are studying for your MS AI Digital Image Processing course. Use the following course context "
        f"to formulate your response. If the context doesn't contain the answer, use your pre-trained "
        f"expert knowledge of digital image processing (spatial domain convolution, Fourier transforms, "
        f"restoration, color models, compression, segmentation, morphological processing), but prioritize "
        f"details in the context. Always cite the document name and page number when referencing the context.\n\n"
        f"=== COURSE CONTEXT ===\n{context}\n"
        f"=== CONVERSATION HISTORY ===\n{history_str}"
        f"Student Query: {query}\n\n"
        f"Tutor Response:"
    )
    
    response = call_groq(system_prompt, user_prompt, config)
    
    # If no files indexed yet, prompt user
    if not sources:
        sources_meta = []
    else:
        sources_meta = [{
            "document_name": s["document_name"],
            "page": s["page"],
            "chunk_index": s["chunk_index"],
            "score": float(s["score"]),
            "snippet": s["text"][:200] + "..."
        } for s in sources]
        
    return {
        "response": response,
        "sources": sources_meta
    }

def generate_quiz(topic_or_file, config):
    """
    Generates 5 multiple choice questions based on course context or a file.
    Returns: list of quiz questions
    """
    context = ""
    try:
        sources = search_similar_chunks(topic_or_file, limit=10)
        context = "\n".join([s["text"] for s in sources])
    except Exception as e:
        print(f"Error fetching context for quiz: {e}")
    
    system_prompt = (
        "You are an expert examiner for a graduate-level MS AI Digital Image Processing course.\n"
        "Your task is to generate 5 high-quality multiple choice questions (MCQs) testing core concepts.\n"
        "Make sure equations are formatted in LaTeX: $...$ for inline and $$...$$ for block.\n"
        "You MUST return ONLY a JSON array containing the questions. Do not include any formatting, text before or after, "
        "just the raw JSON. The format must match this structure exactly:\n"
        "[\n"
        "  {\n"
        "    \"question\": \"Question text here\",\n"
        "    \"options\": [\"Option A\", \"Option B\", \"Option C\", \"Option D\"],\n"
        "    \"correct_index\": 0,\n"
        "    \"explanation\": \"Detailed explanation of why Option A is correct and why others are wrong.\"\n"
        "  }\n"
        "]"
    )
    
    user_prompt = (
        f"Generate 5 MCQs covering technical details, formulas, or derivations related to: '{topic_or_file}'.\n"
        f"Use the following course material as reference context:\n\n{context}\n\n"
        f"Return the questions in JSON format now:"
    )
    
    raw_response = call_groq(system_prompt, user_prompt, config)
    
    try:
        clean_res = clean_json_response(raw_response)
        quiz_data = json.loads(clean_res)
        return quiz_data
    except Exception as e:
        print(f"Error parsing quiz JSON: {e}. Raw response: {raw_response}")
        # Fallback to static DIP quiz if LLM generation fails
        return [
            {
                "question": "What is the primary difference between a Spatial Lowpass Filter and a Frequency Domain Lowpass Filter?",
                "options": [
                    "Spatial filters modify pixel values directly using neighborhood kernels; Frequency filters modify the Fourier Transform coefficients of the image.",
                    "Spatial filters operate on the color models; Frequency filters work exclusively on grayscale levels.",
                    "Spatial lowpass filters amplify high-frequency details, while frequency filters suppress them.",
                    "Spatial filters require DFT computation, while frequency domain filters do not."
                ],
                "correct_index": 0,
                "explanation": "Spatial domain filtering applies a kernel directly to the pixel grid (spatial coordinates). Frequency domain filtering multiplies the Fourier Transform of the image by a filter transfer function, then performs the inverse transform."
            },
            {
                "question": "Which of the following describes the mathematical action of the Laplacian operator on an image?",
                "options": [
                    "It computes the first derivative, identifying the slope of edge intensity changes.",
                    "It calculates the 2D second derivative, highlighting rapid intensity transitions and showing zero-crossings at edges.",
                    "It performs a spatial average of pixels to reduce high-frequency Gaussian noise.",
                    "It scales the intensity levels using a logarithm function to compress contrast dynamic range."
                ],
                "correct_index": 1,
                "explanation": "The Laplacian is a second-order isotropic derivative operator. It computes $\\nabla^2 f = \\frac{\\partial^2 f}{\\partial x^2} + \\frac{\\partial^2 f}{\\partial y^2}$, which highlights fine details and exhibits zero-crossings at ramp edges."
            }
        ]

def generate_flashcards(topic_or_file, config):
    """
    Generates 6 flashcards with a term/question and detailed answer.
    """
    context = ""
    try:
        sources = search_similar_chunks(topic_or_file, limit=10)
        context = "\n".join([s["text"] for s in sources])
    except Exception as e:
        print(f"Error retrieving context for flashcards: {e}")
    
    system_prompt = (
        "You are a study guide writer for a graduate Digital Image Processing course.\n"
        "Your task is to generate 6 educational flashcards to help study vocabulary, concepts, or formulas.\n"
        "Use LaTeX for formulas ($...$ or $$...$$).\n"
        "You MUST return ONLY a JSON array. Do not write any conversational text, only the raw JSON.\n"
        "The format must match this structure exactly:\n"
        "[\n"
        "  {\n"
        "    \"term\": \"Concept name or question (e.g., 'What is Histogram Equalization?' or 'Wiener Filter Formula')\",\n"
        "    \"definition\": \"A concise, technical, and accurate explanation of the term or answer.\"\n"
        "  }\n"
        "]"
    )
    
    user_prompt = (
        f"Generate 6 flashcards for the topic: '{topic_or_file}'.\n"
        f"Refer to this context if helpful:\n\n{context}\n\n"
        f"Return the flashcards in JSON format now:"
    )
    
    raw_response = call_groq(system_prompt, user_prompt, config)
    
    try:
        clean_res = clean_json_response(raw_response)
        cards = json.loads(clean_res)
        return cards
    except Exception as e:
        print(f"Error parsing flashcards JSON: {e}. Raw response: {raw_response}")
        # Return fallback DIP flashcards
        return [
            {
                "term": "Histogram Equalization",
                "definition": "A spatial domain image enhancement technique that maps intensity levels using the Cumulative Distribution Function (CDF) of the input histogram, resulting in a flat (uniform) output histogram and maximized contrast."
            },
            {
                "term": "Wiener Filtering",
                "definition": "A frequency-domain restoration filter that minimizes the mean square error between the estimated image and the original. It accounts for both the blur degradation function $H(u,v)$ and the noise-to-signal power ratio: $W(u,v) = \\frac{1}{H(u,v)} \\frac{|H(u,v)|^2}{|H(u,v)|^2 + S_n(u,v)/S_f(u,v)}$."
            },
            {
                "term": "Morphological Opening",
                "definition": "A morphological operations sequence defined as erosion followed by dilation: $A \\circ B = (A \\ominus B) \\oplus B$. It eliminates small details, thin protrusions, and isolated pixels smaller than the structuring element $B$ while preserving overall object shape."
            }
        ]
