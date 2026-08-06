# Digital Image Processing (DIP) RAG Study Buddy

**Live App:** [https://diprag.streamlit.app/](https://diprag.streamlit.app/)

A desktop-based Retrieval-Augmented Generation (RAG) agent specifically designed to assist MS AI graduate students in preparing for their final exams in **Digital Image Processing (DIP)**. 

This application allows you to index your course slides, textbooks, and notes locally, and then study them through an interactive chat interface, practice quizzes, concept guides, and flashcard decks.

---

## 🛠️ Technology Stack

* **Large Language Model (LLM):** [Groq Cloud API](https://console.groq.com/) (using `llama-3.3-70b-versatile`) for response synthesis, mathematical derivations, and Socratic tutoring.
* **Text Embeddings:** [Nomic Embed Text](https://atlas.nomic.ai/) (using `nomic-embed-text-v1.5`) for generating high-quality 768-dimensional document vectors.
* **Vector Database:** [Pinecone](https://app.pinecone.io/) (Serverless specification) for fast, filtered document retrieval.
* **Backend:** FastAPI, Uvicorn, PyPDF (for parsing lecture slides).
* **Frontend:** Vanilla HTML5, CSS3 (Premium dark glassmorphism design system), and JavaScript.
* **Math Rendering:** KaTeX integration to render complex 2D Fourier, filter transfer functions, and segmentation equations.

---

## 🌟 Features

1. **DIP Chat Tutor:** 
   * Ask questions directly about your course slides.
   * **Exam Prep Mode:** Delivers rigorous derivations, edge-case math, and pixel operators.
   * **Socratic Mode:** Guides you to understanding by asking conceptual follow-up questions.
   * **Simple Explainer Mode:** Explains complex frequency domain concepts using analogies and ASCII grids.
2. **Concept Guide:** Instant study sheets on spatial filtering, Fourier transforms, noise degradation models, color spaces, morphology, and JPEG compression.
3. **Practice Quiz Hub:** Generates a 5-question multiple choice test based on your slides or specific topics (Otsu's method, Butterworth filters, etc.) with detailed LaTeX derivations in the explanations.
4. **Vocabulary Flashcards:** Flip 3D cards to test yourself on important terminology and math properties before your exam.
5. **My Library:** Drag-and-drop lecture slides to instantly chunk, embed, and upload them to Pinecone.
6. **Desktop App Shortcut:** Double-click shortcut to launch the app locally and open it in your browser.

---

## 🚀 Setup & Launch Instructions

### 1. Place your Lecture Notes
Copy your class slides, textbook chapters, or notes (PDF, DOCX, TXT, MD) into the:
* 📂 **`documents/`** directory in this project.

### 2. Launch the Application
Double-click the **DIP Study Buddy** shortcut icon on your Windows Desktop (or run `start.bat` in the project root). This starts the FastAPI server in the background and opens the application at **`http://127.0.0.1:8000`**.

### 3. Add your Credentials
On first launch, click the **Settings** tab in the sidebar and enter your:
* **Groq API Key**
* **Nomic API Key**
* **Pinecone API Key**

Click **Save All Credentials**. The system status indicators will turn green (online), and the app will index your documents in the background.
