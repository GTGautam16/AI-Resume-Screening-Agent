import chromadb

from services.embeddings import generate_embedding

client = chromadb.PersistentClient(path="chroma_db")


def get_resume_collection():
    return client.get_or_create_collection(name="resume_embeddings")


def get_jd_collection():
    return client.get_or_create_collection(name="jd_embeddings")


# Backward-compatible module attributes (kept updated on recovery)
collection = get_resume_collection()
jd_collection = get_jd_collection()


def _upsert_with_dim_recovery(col_name, item_id, embedding, document, metadata):
    """Upsert vector into ChromaDB, recreating collection if embedding dimension changed."""
    global collection, jd_collection
    col = client.get_or_create_collection(name=col_name)
    try:
        col.upsert(
            ids=[item_id],
            embeddings=[embedding],
            documents=[document],
            metadatas=[metadata]
        )
        return col
    except Exception as e:
        if "dimension" in str(e).lower():
            client.delete_collection(name=col_name)
            new_col = client.get_or_create_collection(name=col_name)
            if col_name == "resume_embeddings":
                collection = new_col
            elif col_name == "jd_embeddings":
                jd_collection = new_col
            new_col.upsert(
                ids=[item_id],
                embeddings=[embedding],
                documents=[document],
                metadatas=[metadata]
            )
            return new_col
        raise


def store_resume_embedding(resume_id, resume_text):
    embedding = generate_embedding(resume_text)
    _upsert_with_dim_recovery(
        "resume_embeddings",
        str(resume_id),
        embedding,
        resume_text,
        {"resume_id": str(resume_id), "doc_type": "resume"}
    )


def store_jd_embedding(resume_id, jd_text):
    """Store the uploaded Job Description embedding alongside its screening record ID."""
    embedding = generate_embedding(jd_text)
    _upsert_with_dim_recovery(
        "jd_embeddings",
        f"jd_{resume_id}",
        embedding,
        jd_text,
        {"resume_id": str(resume_id), "doc_type": "jd"}
    )


def get_embedding_count():
    return get_resume_collection().count()


def search_similar_resumes(query_text, n_results=3):
    query_embedding = generate_embedding(query_text)

    results = get_resume_collection().query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=[
            "documents",
            "distances",
            "metadatas"
        ]
    )

    return results


def sync_postgres_to_chroma():
    """
    Safely index all existing resumes and JDs from PostgreSQL into ChromaDB.
    """
    from services.database import get_all_resumes

    resumes = get_all_resumes()
    synced = 0
    resume_col = get_resume_collection()
    jd_col = get_jd_collection()
    existing_ids = set(resume_col.get()["ids"])
    existing_jd_ids = set(jd_col.get()["ids"])

    for resume in resumes:
        str_id = str(resume.id)
        if str_id not in existing_ids and resume.resume_text:
            store_resume_embedding(resume.id, resume.resume_text)
            synced += 1
        jd_id = f"jd_{resume.id}"
        if jd_id not in existing_jd_ids and resume.jd_text:
            store_jd_embedding(resume.id, resume.jd_text)

    return {
        "total_in_db": len(resumes),
        "newly_synced": synced,
        "total_in_chroma": get_resume_collection().count(),
        "total_jds_in_chroma": get_jd_collection().count()
    }
