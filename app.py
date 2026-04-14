"""
app.py - Main Flask application with auto-delete for old website data
"""

import logging
import traceback
import os
import sys
import shutil
import subprocess
import threading
import time
from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
logging.basicConfig(level=logging.DEBUG)

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ── Global state ─────────────────────────────────────
_store_ready = False
_current_url = None
_processing_status = {
    "status": "idle",
    "url": None,
    "progress": 0,
    "message": ""
}

print("\n" + "="*60)
print("🚀 KnowledgeBot Server Starting...")
print("="*60)


@app.route("/")
def loader():
    """Landing page for loading websites."""
    return render_template("loader.html")


@app.route("/chat")
def chat_interface():
    """Main chat interface - only accessible if website is loaded."""
    global _store_ready, _current_url
    
    print(f"Chat interface requested. Store ready: {_store_ready}")
    
    if not _store_ready:
        print("No website loaded, redirecting to loader")
        return redirect(url_for('loader'))
    
    print(f"Website loaded: {_current_url}, rendering chat interface")
    return render_template("index.html", current_url=_current_url)


@app.route("/api/chat", methods=["POST"])
def chat():
    """Chat API endpoint."""
    try:
        print("\n" + "="*40)
        print("📨 New chat request")
        
        data = request.get_json(silent=True)
        
        if not data or "question" not in data:
            return jsonify({
                "answer": "🤔 Please ask me something!",
                "source": "",
                "confidence": 0
            }), 400

        question = str(data["question"]).strip()
        print(f"❓ Question: {question}")
        
        if not question:
            return jsonify({
                "answer": "🤔 Empty question? Try typing something!",
                "source": "",
                "confidence": 0
            }), 400

        if not _store_ready:
            return jsonify({
                "answer": "🔄 No website loaded. Please load a website first!",
                "source": "",
                "confidence": 0
            }), 503

        print("🔍 Searching...")
        from vector_store import search
        result = search(question)
        print(f"✅ Found answer with confidence: {result.get('confidence', 0)}%")
        
        return jsonify({
            "question": question,
            "answer": result["answer"],
            "source": result["source"],
            "confidence": result.get("confidence", 85)
        })

    except Exception as e:
        print("❌ ERROR in /api/chat:")
        traceback.print_exc()
        return jsonify({
            "answer": f"⚠️ Error: {str(e)}",
            "source": "",
            "confidence": 0
        }), 500


@app.route("/api/upload-url", methods=["POST"])
def upload_url():
    """Upload a URL to crawl and process - automatically deletes old data."""
    global _processing_status, _store_ready, _current_url
    
    try:
        data = request.get_json()
        url = data.get("url", "").strip()
        
        if not url:
            return jsonify({"error": "No URL provided"}), 400
        
        # Validate URL
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        
        print(f"\n{'='*60}")
        print(f"🌐 NEW URL UPLOADED: {url}")
        print(f"{'='*60}")
        
        # If there's existing data, delete it
        if _store_ready or os.path.exists("data"):
            print("🗑️ Existing website data found - DELETING...")
            delete_old_website_data()
            print("✅ Old data deleted")
        
        # Update status
        _processing_status = {
            "status": "processing",
            "url": url,
            "progress": 0,
            "message": "Starting crawl..."
        }
        
        # Reset store ready flag
        _store_ready = False
        _current_url = None
        
        # Start processing in background thread
        thread = threading.Thread(target=process_url_background, args=(url,))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "status": "processing",
            "message": "URL processing started (old data deleted)",
            "url": url
        })
        
    except Exception as e:
        print(f"❌ Error in upload-url: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


def delete_old_website_data():
    """Completely delete all old website data."""
    global _store_ready, _current_url
    
    print("🧹 Starting complete data deletion...")
    
    # Delete data directory entirely
    data_dir = "data"
    if os.path.exists(data_dir):
        try:
            # Remove all contents
            for filename in os.listdir(data_dir):
                file_path = os.path.join(data_dir, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                        print(f"   Deleted file: {filename}")
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                        print(f"   Deleted directory: {filename}")
                except Exception as e:
                    print(f"   Error deleting {filename}: {e}")
            
            print(f"📁 Data directory cleaned")
        except Exception as e:
            print(f"❌ Error cleaning data directory: {e}")
    
    # Also try to delete specific files directly
    files_to_delete = [
        "data/website_data.json",
        "data/processed_chunks.json",
        "data/faiss_index.bin"
    ]
    
    for file_path in files_to_delete:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                print(f"   Deleted: {file_path}")
            except Exception as e:
                print(f"   Could not delete {file_path}: {e}")
    
    # Reset vector store module
    try:
        import sys
        if 'vector_store' in sys.modules:
            del sys.modules['vector_store']
            print("   Vector store module unloaded")
    except:
        pass
    
    # Reset global variables
    _store_ready = False
    _current_url = None
    
    print("✅ All old website data deleted successfully")


@app.route("/api/processing-status")
def get_processing_status():
    """Get current processing status."""
    global _processing_status, _store_ready, _current_url
    
    # If processing is complete, update status
    if _processing_status["status"] == "processing" and _store_ready:
        _processing_status["status"] = "complete"
        _processing_status["progress"] = 100
        _processing_status["message"] = f"✅ Website loaded: {_current_url}"
    
    return jsonify(_processing_status)


@app.route("/api/health")
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy" if _store_ready else "waiting_for_url",
        "current_url": _current_url,
        "message": "Upload a URL to get started!" if not _store_ready else "Ready!"
    })


@app.route("/api/website-info")
def website_info():
    """Get information about loaded website."""
    global _current_url, _store_ready
    
    if not _store_ready:
        return jsonify({"loaded": False})
    
    # Get chunk count
    chunks_count = 0
    try:
        from vector_store import _chunks
        if _chunks:
            chunks_count = len(_chunks)
    except:
        pass
    
    # Get file timestamps
    data_file = "data/processed_chunks.json"
    timestamp = None
    if os.path.exists(data_file):
        timestamp = os.path.getmtime(data_file)
    
    return jsonify({
        "loaded": True,
        "url": _current_url,
        "chunks": chunks_count,
        "timestamp": timestamp,
        "data_size": get_data_size()
    })


def get_data_size():
    """Get size of data directory in MB."""
    total_size = 0
    data_dir = "data"
    if os.path.exists(data_dir):
        for dirpath, dirnames, filenames in os.walk(data_dir):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if os.path.exists(fp):
                    total_size += os.path.getsize(fp)
    
    return round(total_size / (1024 * 1024), 2)


def process_url_background(url):
    """Process URL in background - with proper encoding handling."""
    global _processing_status, _store_ready, _current_url
    
    try:
        # Step 1: Crawl
        _processing_status["progress"] = 10
        _processing_status["message"] = "Crawling website..."
        print(f"\n--- Starting crawl for {url} ---")
        
        # Run with encoding handling
        result = subprocess.run(
            ["python", "crawler.py", url],
            capture_output=True,
            text=False,  # Don't decode automatically
            timeout=300
        )
        
        # Manually decode with error handling
        try:
            stdout = result.stdout.decode('utf-8', errors='ignore')
            stderr = result.stderr.decode('utf-8', errors='ignore')
        except:
            stdout = result.stdout.decode('cp1252', errors='ignore')
            stderr = result.stderr.decode('cp1252', errors='ignore')
        
        print(f"Crawler stdout: {stdout}")
        if stderr:
            print(f"Crawler stderr: {stderr}")
        
        if result.returncode != 0:
            error_msg = f"Crawler failed with code {result.returncode}\nSTDERR: {stderr}"
            print(error_msg)
            raise Exception(error_msg)
        
        print("✅ Crawling complete")
        
        # Check if crawler created the input file
        if not os.path.exists("data/website_data.json"):
            files = os.listdir("data") if os.path.exists("data") else []
            raise Exception(f"Crawler did not create data/website_data.json. Files in data/: {files}")
        
        # Step 2: Process
        _processing_status["progress"] = 50
        _processing_status["message"] = "Processing content..."
        
        print("\n--- Starting processor ---")
        result = subprocess.run(
            ["python", "processor.py"],
            capture_output=True,
            text=False,  # Don't decode automatically
            timeout=120
        )
        
        # Manually decode with error handling
        try:
            stdout = result.stdout.decode('utf-8', errors='ignore')
            stderr = result.stderr.decode('utf-8', errors='ignore')
        except:
            stdout = result.stdout.decode('cp1252', errors='ignore')
            stderr = result.stderr.decode('cp1252', errors='ignore')
        
        print(f"Processor stdout: {stdout}")
        print(f"Processor stderr: {stderr}")
        print(f"Processor return code: {result.returncode}")
        
        if result.returncode != 0:
            error_msg = f"Processor failed with code {result.returncode}\nSTDOUT: {stdout}\nSTDERR: {stderr}"
            raise Exception(error_msg)
        
        print("✅ Processing complete")
        
        # Check if processor created the output file
        if not os.path.exists("data/processed_chunks.json"):
            files = os.listdir("data") if os.path.exists("data") else []
            raise Exception(f"Processor didn't create output file. Files in data/: {files}")
        
        # Step 3: Load into vector store
        _processing_status["progress"] = 80
        _processing_status["message"] = "Loading knowledge base..."
        
        print("\n--- Loading vector store ---")
        import importlib
        import vector_store
        importlib.reload(vector_store)
        
        from vector_store import load_vector_store
        load_vector_store()
        
        _store_ready = True
        _current_url = url
        _processing_status["progress"] = 100
        _processing_status["message"] = f"Website loaded: {url}"
        
        print(f"\n{'='*60}")
        print(f"✅ NEW WEBSITE LOADED SUCCESSFULLY: {url}")
        print(f"📊 Data size: {get_data_size()} MB")
        print(f"{'='*60}\n")
        
    except subprocess.TimeoutExpired:
        _processing_status["status"] = "error"
        _processing_status["message"] = "Processing timed out - try a smaller website"
        print("❌ Processing timed out")
        
    except Exception as e:
        _processing_status["status"] = "error"
        _processing_status["message"] = f"Error: {str(e)}"
        print(f"❌ Error in background processing: {e}")
        traceback.print_exc()

@app.route("/api/delete-data", methods=["POST"])
def delete_data():
    """Manually delete all website data."""
    try:
        delete_old_website_data()
        return jsonify({
            "success": True,
            "message": "All website data deleted successfully"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 KnowledgeBot Server")
    print("="*60)
    print("📍 http://localhost:5000 - Website Loader")
    print("📍 http://localhost:5000/chat - Chat Interface")
    print("📁 Data directory: Will be cleaned automatically on new uploads")
    print("="*60 + "\n")
    app.run(debug=True, host="0.0.0.0", port=5000)