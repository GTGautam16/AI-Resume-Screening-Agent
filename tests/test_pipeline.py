import os
import unittest
from pathlib import Path

from services.pdf_reader import extract_text_from_pdf, clean_text
from agents.planner import run_resume_pipeline
from services.database import save_resume, get_all_resumes, init_db
from services.vector_store import store_resume_embedding, search_similar_resumes, get_embedding_count, sync_postgres_to_chroma
from services.rag import answer_with_rag
from fastapi.testclient import TestClient
from api.main import app

class TestAIResumeScreeningAgent(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Initialize DB tables
        try:
            init_db()
        except Exception as e:
            print("DB init warning:", e)
        cls.client = TestClient(app)
        cls.sample_resume_path = Path("uploads/Gautam Resume.pdf")
        cls.sample_jd_path = Path("uploads/JD-MERN-Developer.pdf")

    def test_01_pdf_reader_and_cleaner(self):
        """Test PDF text extraction and whitespace/newline cleaning."""
        self.assertTrue(self.sample_resume_path.exists(), "Sample resume PDF must exist")
        raw_text = extract_text_from_pdf(self.sample_resume_path)
        self.assertGreater(len(raw_text), 100, "Extracted text should be non-empty")
        cleaned = clean_text(raw_text)
        self.assertNotIn("   ", cleaned, "Cleaned text should not have consecutive spaces")
        self.assertNotIn("\n\n\n", cleaned, "Cleaned text should not have triple newlines")

    def test_02_langgraph_pipeline(self):
        """Test LangGraph multi-agent pipeline (Parser, Scorer, Interviewer, Roadmap)."""
        resume_text = clean_text(extract_text_from_pdf(self.sample_resume_path))
        jd_text = clean_text(extract_text_from_pdf(self.sample_jd_path))
        
        # Run LangGraph pipeline
        result = run_resume_pipeline(resume_text[:2000], jd_text[:1500])
        
        self.assertIn("analysis", result)
        self.assertIn("interview_questions", result)
        self.assertIn("learning_roadmap", result)
        
        analysis = result["analysis"]
        self.assertIn("match_percentage", analysis)
        self.assertIn("strengths", analysis)
        self.assertIn("missing_skills", analysis)
        self.assertIn("recommendations", analysis)
        self.assertIsInstance(analysis["match_percentage"], (int, float))

    def test_03_database_and_vector_persistence(self):
        """Test saving resume to PostgreSQL and storing embedding in ChromaDB."""
        resume_text = "Test Candidate with 5 years Python, LangGraph, ChromaDB and FastAPI experience."
        jd_text = "Looking for Senior AI Engineer with Python, LangGraph and RAG experience."
        
        # Save to PostgreSQL
        saved_resume = save_resume(
            resume_path="uploads/test_resume.pdf",
            jd_path="uploads/test_jd.pdf",
            resume_text=resume_text,
            jd_text=jd_text,
            match_percentage=95,
            strengths="Python\nLangGraph\nChromaDB",
            missing_skills="None",
            recommendations="Keep learning",
            analysis_json={"match_percentage": 95}
        )
        self.assertIsNotNone(saved_resume.id)
        
        # Store embedding in ChromaDB
        initial_count = get_embedding_count()
        store_resume_embedding(resume_id=saved_resume.id, resume_text=resume_text)
        new_count = get_embedding_count()
        self.assertGreaterEqual(new_count, initial_count)

    def test_04_rag_semantic_search(self):
        """Test semantic search retrieval and AI candidate ranking."""
        query = "Python AI engineer with LangGraph and RAG"
        answer = answer_with_rag(query)
        self.assertIsInstance(answer, str)
        self.assertGreater(len(answer), 50)
        self.assertIn("Rank", answer)

    def test_05_api_endpoints(self):
        """Test FastAPI endpoints: GET /, GET /health, POST /search."""
        # GET /
        resp_home = self.client.get("/")
        self.assertEqual(resp_home.status_code, 200)
        self.assertIn("message", resp_home.json())
        
        # GET /health
        resp_health = self.client.get("/health")
        self.assertEqual(resp_health.status_code, 200)
        self.assertEqual(resp_health.json()["status"], "healthy")
        
        # POST /search
        resp_search = self.client.post("/search", json={"query": "Data Analyst"})
        self.assertEqual(resp_search.status_code, 200)
        self.assertIn("answer", resp_search.json())

        # POST /sync-embeddings
        resp_sync = self.client.post("/sync-embeddings")
        self.assertEqual(resp_sync.status_code, 200)
        self.assertEqual(resp_sync.json()["status"], "success")

    def test_06_analyze_multipart_endpoint(self):
        """Test complete POST /analyze multipart flow with PDF upload and auto-indexing."""
        with open(self.sample_resume_path, "rb") as r_file, open(self.sample_jd_path, "rb") as j_file:
            files = {
                "resume": ("sample_resume.pdf", r_file, "application/pdf"),
                "jd": ("sample_jd.pdf", j_file, "application/pdf")
            }
            resp = self.client.post("/analyze", files=files)
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertIn("analysis", data)
            self.assertIn("interview_questions", data)
            self.assertIn("learning_roadmap", data)
            self.assertIn("match_percentage", data["analysis"])

if __name__ == "__main__":
    unittest.main()
