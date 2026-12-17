import threading
from fastapi import UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from services.pdf_reader import (
    save_uploaded_file,
    extract_text_from_pdf,
    clean_text,
    preprocess_resume,
    preprocess_job_description,
    estimate_tokens
)
from services.database import (
    save_resume,
    create_initial_resume,
    get_resume_by_id,
    update_resume_analysis,
    init_db,
    get_all_resumes
)
from services.vector_store import (
    store_resume_embedding,
    store_jd_embedding,
    sync_postgres_to_chroma,
    get_embedding_count
)
from services.llm import LLM_PROVIDER, MODEL_NAME, OLLAMA_MODEL
from services.embeddings import get_embedding_model_label
from agents.planner import run_resume_pipeline

from pydantic import BaseModel
from services.rag import answer_with_rag

from fastapi import FastAPI

app = FastAPI(
    title="AI Resume Screening Agent API",
    description="AI Resume Screening using LangGraph, Ollama, Groq, ChromaDB and PostgreSQL",
    version="1.0.0"
)

def _background_startup_sync():
    try:
        sync_postgres_to_chroma()
    except Exception as e:
        print(f"Warning: ChromaDB startup sync skipped: {e}")


@app.on_event("startup")
def startup_event():
    try:
        init_db()
    except Exception as e:
        print(f"Warning: Database initialization skipped: {e}")
    threading.Thread(target=_background_startup_sync, daemon=True).start()

class SearchRequest(BaseModel):
    query: str

@app.get("/")
def home():
    return {
        "message": "AI Resume Screening Agent API is Running 🚀"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }

@app.get("/stats")
def get_stats():
    active_model = OLLAMA_MODEL if LLM_PROVIDER == "ollama" else MODEL_NAME
    embedding_label = get_embedding_model_label()
    try:
        resumes = get_all_resumes()
        chroma_count = get_embedding_count()
        return {
            "status": "healthy",
            "total_resumes": len(resumes),
            "total_embeddings": chroma_count,
            "llm_provider": LLM_PROVIDER,
            "active_model": active_model,
            "embedding_model": embedding_label
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "total_resumes": 0,
            "total_embeddings": 0,
            "llm_provider": LLM_PROVIDER,
            "active_model": active_model,
            "embedding_model": embedding_label
        }

@app.get("/resumes")
def list_resumes():
    try:
        resumes = get_all_resumes()
        return [
            {
                "id": r.id,
                "resume_path": r.resume_path,
                "jd_path": r.jd_path,
                "match_percentage": r.match_percentage,
                "strengths": r.strengths or "",
                "missing_skills": r.missing_skills or "",
                "recommendations": r.recommendations or "",
                "created_at": str(r.created_at) if r.created_at else "Recently"
            }
            for r in resumes
        ]
    except Exception as e:
        return []

@app.post("/analyze")
async def analyze_resume(
    resume: UploadFile = File(...),
    jd: UploadFile = File(...)
):
    # 1. Save uploaded PDFs and extract text
    resume_path = save_uploaded_file(resume)
    jd_path = save_uploaded_file(jd)

    raw_resume_text = extract_text_from_pdf(resume_path, max_pages=15)
    raw_jd_text = extract_text_from_pdf(jd_path, max_pages=15)

    resume_text = preprocess_resume(raw_resume_text)
    jd_text = preprocess_job_description(raw_jd_text)

    # 2. Evaluate token budget before prompting
    token_evaluation = {
        "raw_resume_tokens": estimate_tokens(raw_resume_text),
        "evaluated_resume_tokens": estimate_tokens(resume_text),
        "raw_jd_tokens": estimate_tokens(raw_jd_text),
        "evaluated_jd_tokens": estimate_tokens(jd_text),
    }

    # 3. Store uploaded PDF text in PostgreSQL immediately
    saved_resume = None
    postgres_stored = False
    try:
        saved_resume = create_initial_resume(
            resume_path=str(resume_path),
            jd_path=str(jd_path),
            resume_text=resume_text,
            jd_text=jd_text
        )
        postgres_stored = saved_resume is not None
    except Exception as e:
        print(f"Warning: Failed to store initial resume in PostgreSQL: {e}")

    # 4. Store resume and JD vector embeddings in ChromaDB immediately
    record_id = saved_resume.id if saved_resume else (get_embedding_count() + 1)
    chromadb_stored = False
    try:
        store_resume_embedding(resume_id=record_id, resume_text=resume_text)
        store_jd_embedding(resume_id=record_id, jd_text=jd_text)
        chromadb_stored = True
    except Exception as e:
        print(f"Warning: Failed to store embeddings in ChromaDB: {e}")

    # 5. Read back stored text from PostgreSQL when available, then prompt AI agents
    eval_resume_text = resume_text
    eval_jd_text = jd_text
    if saved_resume:
        stored_record = get_resume_by_id(saved_resume.id)
        if stored_record:
            eval_resume_text = stored_record.resume_text
            eval_jd_text = stored_record.jd_text

    try:
        result = run_resume_pipeline(
            eval_resume_text,
            eval_jd_text
        )
    except Exception as e:
        print(f"Error in resume pipeline: {e}")
        if saved_resume:
            try:
                update_resume_analysis(
                    resume_id=saved_resume.id,
                    match_percentage=0,
                    strengths="",
                    missing_skills="",
                    recommendations="",
                    analysis_json={"status": "failed", "error": str(e)}
                )
            except Exception:
                pass
        return JSONResponse(
            status_code=500,
            content={"error": f"Resume analysis pipeline failed: {str(e)}"}
        )

    analysis = result["analysis"]

    # 6. Persist final AI evaluation results back into the PostgreSQL record
    if saved_resume:
        try:
            update_resume_analysis(
                resume_id=saved_resume.id,
                match_percentage=analysis.get("match_percentage", 0),
                strengths="\n".join(analysis.get("strengths", [])),
                missing_skills="\n".join(analysis.get("missing_skills", [])),
                recommendations="\n".join(analysis.get("recommendations", [])),
                analysis_json=analysis
            )
        except Exception as e:
            print(f"Warning: Failed to update resume evaluation in PostgreSQL: {e}")

    active_model = OLLAMA_MODEL if LLM_PROVIDER == "ollama" else MODEL_NAME

    return {
        "analysis": result.get("analysis"),
        "interview_questions": result.get("interview_questions"),
        "learning_roadmap": result.get("learning_roadmap"),
        "telemetry": {
            "resume_id": record_id,
            "stored_in_postgres": postgres_stored,
            "stored_in_chromadb": chromadb_stored,
            "llm_provider": LLM_PROVIDER,
            "model_name": active_model,
            "embedding_model": get_embedding_model_label(),
            "token_evaluation": token_evaluation
        }
    }

@app.post("/search")
async def search_resume(request: SearchRequest):
    try:
        answer = answer_with_rag(request.query)
        return {
            "query": request.query,
            "answer": answer
        }
    except Exception as e:
        return {
            "query": request.query,
            "answer": f"Error performing semantic search: {e}"
        }

@app.post("/sync-embeddings")
async def sync_embeddings():
    """
    Sync existing resumes from PostgreSQL into ChromaDB.
    """
    try:
        result = sync_postgres_to_chroma()
        return {
            "status": "success",
            "result": result
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }