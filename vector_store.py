"""
vector_store.py - Optimized for short, accurate answers
"""

import json
import os
import re
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

CHUNKS_FILE = "data/processed_chunks.json"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
TOP_K = 3  # Fewer chunks for better precision

_index = None
_chunks = None
_model = None

def load_vector_store():
    """Load chunks and build FAISS index."""
    global _chunks, _index, _model
    
    print("Loading vector store...")
    
    with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
        _chunks = json.load(f)
    
    print(f"Loaded {len(_chunks)} chunks")
    
    # Extract embeddings
    embeddings = []
    valid_chunks = []
    
    for chunk in _chunks:
        emb = chunk.get("embedding")
        if emb:
            embeddings.append(np.array(emb, dtype=np.float32))
            valid_chunks.append(chunk)
    
    _chunks = valid_chunks
    embeddings_np = np.vstack(embeddings)
    
    # Normalize for cosine similarity
    faiss.normalize_L2(embeddings_np)
    
    # Build index
    dimension = embeddings_np.shape[1]
    _index = faiss.IndexFlatIP(dimension)
    _index.add(embeddings_np)
    
    # Load model
    _model = SentenceTransformer(EMBEDDING_MODEL)
    
    print(f"Ready with {_index.ntotal} vectors")

def calculate_confidence(similarity):
    """Convert similarity to confidence percentage."""
    confidence = ((similarity + 1) / 2) * 100
    return round(confidence, 1)

def get_best_sentence(text, question):
    """Extract the single most relevant sentence."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    best_score = 0
    best_sentence = ""
    
    # Keywords from question
    keywords = set(question.lower().split())
    
    for s in sentences:
        s = s.strip()
        if len(s) < 20 or len(s) > 200:  # Filter very short/long sentences
            continue
        
        # Count keyword matches
        words = set(s.lower().split())
        matches = len(keywords & words)
        
        # Prefer sentences with more keywords
        score = matches / max(len(keywords), 1)
        
        if score > best_score:
            best_score = score
            best_sentence = s
    
    return best_sentence, best_score

def search(question):
    """Search for relevant chunks and return concise answer."""
    global _index, _chunks, _model
    
    if _index is None:
        load_vector_store()
    
    # Encode question
    question_emb = _model.encode([question])
    question_emb = np.array(question_emb, dtype=np.float32)
    faiss.normalize_L2(question_emb)
    
    # Search
    k = min(TOP_K, len(_chunks))
    similarities, indices = _index.search(question_emb, k)
    
    # Get best result
    best_answer = ""
    best_confidence = 0
    best_url = ""
    
    for i, idx in enumerate(indices[0]):
        if idx >= len(_chunks):
            continue
            
        chunk = _chunks[idx]
        similarity = similarities[0][i]
        confidence = calculate_confidence(similarity)
        
        # Get best sentence from this chunk
        sentence, sentence_score = get_best_sentence(chunk["text_chunk"], question)
        
        if sentence and confidence > best_confidence:
            best_answer = sentence
            best_confidence = confidence
            best_url = chunk["url"]
    
    if not best_answer:
        return {
            "answer": "I couldn't find a good answer. Please try a different question.",
            "source": "",
            "confidence": 0
        }
    
    # Truncate if too long
    if len(best_answer) > 200:
        best_answer = best_answer[:200] + "..."
    
    # Add emoji based on confidence
    if best_confidence >= 80:
        prefix = "✅ "
    elif best_confidence >= 60:
        prefix = "📌 "
    elif best_confidence >= 40:
        prefix = "💭 "
    else:
        prefix = "🤔 "
    
    return {
        "answer": prefix + best_answer,
        "source": best_url,
        "confidence": best_confidence
    }

if __name__ == "__main__":
    load_vector_store()
    
    # Test
    while True:
        q = input("\nAsk a question (or 'quit'): ").strip()
        if q.lower() == 'quit':
            break
        result = search(q)
        print(f"\nAnswer: {result['answer']}")
        print(f"Confidence: {result['confidence']}%")
        print(f"Source: {result['source']}")