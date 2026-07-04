try:
    from sentence_transformers import SentenceTransformer
    _sbert_available = True
except Exception:
    SentenceTransformer = None
    _sbert_available = False

if _sbert_available:
    try:
        model = SentenceTransformer("BAAI/bge-small-en-v1.5")
    except Exception:
        model = None

def create_embedding(text):
    if not _sbert_available or model is None:
        # Return simple dummy embedding (empty list) when model not present
        return []
    return model.encode(text).tolist()