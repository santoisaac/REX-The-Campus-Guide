import os

try:
    import chromadb
    _chromadb_available = True
except Exception:
    chromadb = None
    _chromadb_available = False

if _chromadb_available:
    try:
        client = chromadb.PersistentClient(path=os.path.join(os.path.dirname(__file__), "..", "..", "vector_db"))
        collection = client.get_or_create_collection(name="college_docs")
    except Exception:
        collection = None

def add_document(doc_id, text):
    if not _chromadb_available or collection is None:
        return False
    collection.add(documents=[text], ids=[doc_id])
    return True

def search_documents(query):
    if not _chromadb_available or collection is None:
        return {"ids": [], "documents": [], "metadatas": []}
    results = collection.query(query_texts=[query], n_results=5)
    return results