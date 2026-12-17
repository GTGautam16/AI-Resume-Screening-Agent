import os
import unittest
from pathlib import Path

from services.pdf_reader import (
    extract_text_from_pdf,
    clean_text,
    preprocess_resume,
    preprocess_job_description
)
from agents.planner import run_resume_pipeline
from fastapi.testclient import TestClient
from api.main import app

class TestLargeDocumentPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.resume_path = Path("uploads/Gautam_Gupta_Resume.pdf")
        cls.boomlet_jd_path = Path("uploads/Software Engineer -  Boomlet.pdf")

    def test_01_token_reduction_preprocessing(self):
        """Verify intelligent preprocessing drastically reduces tokens on 1.45MB 187-page JD."""
        self.assertTrue(self.boomlet_jd_path.exists(), "Boomlet PDF must exist")
        raw_jd_text = extract_text_from_pdf(self.boomlet_jd_path, max_pages=15)
        raw_words = len(raw_jd_text.split())
        
        preprocessed_jd = preprocess_job_description(raw_jd_text)
        preprocessed_words = len(preprocessed_jd.split())
        
        print(f"\n[Token Reduction] Raw JD words: {raw_words} -> Preprocessed words: {preprocessed_words}")
        self.assertLess(preprocessed_words, 1500, "Preprocessed JD should be well within token budget")
        self.assertIn("PHP", preprocessed_jd, "Must preserve mandatory skills like PHP")
        self.assertIn("MySQL", preprocessed_jd, "Must preserve mandatory skills like MySQL")

    def test_02_all_four_agents_with_large_jd(self):
        """Verify that all four LangGraph agents execute successfully on the preprocessed 1.45MB JD."""
        raw_resume = extract_text_from_pdf(self.resume_path, max_pages=15)
        raw_jd = extract_text_from_pdf(self.boomlet_jd_path, max_pages=15)
        
        resume_text = preprocess_resume(raw_resume)
        jd_text = preprocess_job_description(raw_jd)
        
        result = run_resume_pipeline(resume_text, jd_text)
        
        # 1. Parser verification
        self.assertIn("parsed_resume", result)
        self.assertIn("parsed_jd", result)
        self.assertIsInstance(result["parsed_resume"], str)
        self.assertIsInstance(result["parsed_jd"], str)
        self.assertGreater(len(result["parsed_resume"]), 50)
        self.assertGreater(len(result["parsed_jd"]), 50)
        
        # 2. Scorer verification
        self.assertIn("analysis", result)
        analysis = result["analysis"]
        self.assertIn("match_percentage", analysis)
        self.assertIn("strengths", analysis)
        self.assertIn("missing_skills", analysis)
        self.assertIn("recommendations", analysis)
        self.assertIsInstance(analysis["match_percentage"], (int, float))
        
        # 3. Interviewer verification
        self.assertIn("interview_questions", result)
        questions = result["interview_questions"]
        self.assertIsInstance(questions, str)
        self.assertGreater(len(questions), 50)
        
        # 4. Roadmap verification
        self.assertIn("learning_roadmap", result)
        roadmap = result["learning_roadmap"]
        self.assertIsInstance(roadmap, str)
        self.assertGreater(len(roadmap), 50)
        
        print(f"\n[LangGraph Success] Match: {analysis['match_percentage']}%")
        print(f"Top Strengths: {analysis['strengths'][:2]}")
        print(f"Missing Skills: {analysis['missing_skills'][:2]}")

    def test_03_fastapi_multipart_with_large_pdf(self):
        """Verify that FastAPI POST /analyze successfully ingests the 1.45MB PDF without Groq 413 error."""
        with open(self.resume_path, "rb") as r_file, open(self.boomlet_jd_path, "rb") as j_file:
            files = {
                "resume": ("Gautam_Gupta_Resume.pdf", r_file, "application/pdf"),
                "jd": ("Software Engineer -  Boomlet.pdf", j_file, "application/pdf")
            }
            resp = self.client.post("/analyze", files=files)
            self.assertEqual(resp.status_code, 200, f"API failed: {resp.text}")
            data = resp.json()
            self.assertIn("analysis", data)
            self.assertIn("interview_questions", data)
            self.assertIn("learning_roadmap", data)

if __name__ == "__main__":
    unittest.main()
