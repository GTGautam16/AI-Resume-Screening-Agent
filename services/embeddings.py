import os
from dotenv import load_dotenv

load_dotenv()

EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "onnx").lower()
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")

_onnx_ef = None
_ollama_client = None


def _get_onnx_ef():
    global _onnx_ef
    if _onnx_ef is None:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        _onnx_ef = DefaultEmbeddingFunction()
    return _onnx_ef


def _get_ollama_client():
    global _ollama_client
    if _ollama_client is None:
        from ollama import Client
        _ollama_client = Client(host=OLLAMA_HOST)
    return _ollama_client


def get_embedding_model_label():
    if EMBEDDING_PROVIDER == "ollama":
        return "nomic-embed-text (Ollama)"
    return "all-MiniLM-L6-v2 (ChromaDB ONNX)"


def generate_embedding(text):
    """
    Generate dense text embeddings using ChromaDB's built-in local ONNX model
    (all-MiniLM-L6-v2, 384-dim) by default so deployment requires zero external
    embedding servers like Ollama.
    """
    if EMBEDDING_PROVIDER == "ollama":
        try:
            response = _get_ollama_client().embeddings(
                model="nomic-embed-text",
                prompt=text
            )
            return response["embedding"]
        except Exception as e:
            raise RuntimeError(
                f"Failed to generate embedding with Ollama at {OLLAMA_HOST}: {e}."
            )

    try:
        ef = _get_onnx_ef()
        vectors = ef([text])
        vec = vectors[0]
        return vec.tolist() if hasattr(vec, "tolist") else list(vec)
    except Exception as e:
        raise RuntimeError(
            f"Failed to generate ONNX embedding with ChromaDB: {e}."
        )
