"""
processor.py - Small chunks for precision
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='ignore')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='ignore')

import json
import os
import numpy as np
import re
from sentence_transformers import SentenceTransformer
import time

INPUT_FILE = "data/website_data.json"
OUTPUT_FILE = "data/processed_chunks.json"
CHUNK_SIZE = 200  # Smaller chunks for precision

print("🚀 Processor started")

def clean_text(text):
    """Clean text."""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def create_small_chunks(text, url):
    """Create small, precise chunks."""
    if not text or len(text) < 50:
        return []
    
    chunks = []
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    current_chunk = ""
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence or len(sentence) < 20:
            continue
            
        if len(current_chunk) + len(sentence) < CHUNK_SIZE:
            if current_chunk:
                current_chunk += " " + sentence
            else:
                current_chunk = sentence
        else:
            if current_chunk:
                chunks.append({
                    "text_chunk": current_chunk,
                    "url": url,
                    "embedding": None
                })
            current_chunk = sentence
    
    if current_chunk:
        chunks.append({
            "text_chunk": current_chunk,
            "url": url,
            "embedding": None
        })
    
    return chunks

def process():
    """Main processing function."""
    start = time.time()
    
    # Load data
    print(f"Loading {INPUT_FILE}...")
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        pages = json.load(f)
    
    print(f"Loaded {len(pages)} pages")
    
    # Create chunks
    all_chunks = []
    for i, page in enumerate(pages):
        url = page.get('url', '')
        text = page.get('text', '')
        
        if not text:
            continue
        
        cleaned = clean_text(text)
        chunks = create_small_chunks(cleaned, url)
        all_chunks.extend(chunks)
        
        print(f"Page {i+1}: {len(chunks)} chunks")
    
    print(f"\nTotal chunks: {len(all_chunks)}")
    
    if not all_chunks:
        print("No chunks created!")
        sys.exit(1)
    
    # Load model
    print("\nLoading embedding model...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # Generate embeddings
    print("Generating embeddings...")
    texts = [c['text_chunk'] for c in all_chunks]
    
    # Process in batches
    batch_size = 32
    all_embeddings = []
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        batch_embeddings = model.encode(batch, show_progress_bar=False)
        all_embeddings.extend(batch_embeddings)
    
    # Save embeddings
    for i, chunk in enumerate(all_chunks):
        chunk['embedding'] = all_embeddings[i].tolist()
    
    # Save to file
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_chunks, f)
    
    elapsed = time.time() - start
    print(f"\n✅ Complete in {elapsed:.1f} seconds")
    print(f"Saved {len(all_chunks)} chunks")
    
    sys.exit(0)

if __name__ == "__main__":
    process()