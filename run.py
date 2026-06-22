import os
import sys
import time
import subprocess
import threading
import webbrowser

def check_and_install_dependencies():
    print("Checking Python environment dependencies...")
    required_packages = {
        "pinecone": "pinecone-client",
        "fastapi": "fastapi",
        "uvicorn": "uvicorn",
        "pypdf": "pypdf",
        "docx": "python-docx",
        "multipart": "python-multipart",
        "requests": "requests"
    }
    
    missing_packages = []
    for module, package in required_packages.items():
        try:
            __import__(module)
        except ImportError:
            missing_packages.append(package)
            
    if missing_packages:
        print(f"Installing missing packages: {', '.join(missing_packages)}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", *missing_packages])
            print("All packages installed successfully!")
        except Exception as e:
            print(f"Error installing dependencies: {e}")
            print("Please run: pip install -r requirements.txt manually.")
    else:
        print("All dependencies are satisfied.")

def open_browser():
    # Wait for the FastAPI server to spin up and bind to the port
    time.sleep(2.5)
    url = "http://127.0.0.1:8000"
    print(f"\nOpening application in web browser: {url}")
    webbrowser.open(url)

if __name__ == "__main__":
    print("=" * 60)
    print("      DIGITAL IMAGE PROCESSING RAG STUDY BUDDY - DESKTOP APP")
    print("=" * 60)
    
    # 1. Dependency checks
    check_and_install_dependencies()
    
    # 2. Spin up a background thread to open the web browser
    threading.Thread(target=open_browser, daemon=True).start()
    
    # 3. Start the FastAPI server using Uvicorn
    import uvicorn
    print("\nStarting local backend API server...")
    uvicorn.run("backend.app:app", host="127.0.0.1", port=8000, reload=False)
