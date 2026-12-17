import os
import socket

from dotenv import load_dotenv

from sqlalchemy import and_
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.schemas import Base, Resume

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
else:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    if DB_HOST == "postgres":
        try:
            socket.gethostbyname(DB_HOST)
        except socket.gaierror:
            DB_HOST = "localhost"

    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "resume_agent")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "gtpostgresql")

    DATABASE_URL = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def init_db():
    Base.metadata.create_all(bind=engine)

def save_resume(
    resume_path,
    jd_path,
    resume_text,
    jd_text,
    match_percentage,
    strengths,
    missing_skills,
    recommendations,
    analysis_json
):
    from models.schemas import Resume

    session = SessionLocal()

    try:
        resume = Resume(
            resume_path=str(resume_path),
            jd_path=str(jd_path),
            resume_text=resume_text,
            jd_text=jd_text,
            match_percentage=match_percentage,
            strengths=strengths,
            missing_skills=missing_skills,
            recommendations=recommendations,
            analysis_json=analysis_json
        )

        session.add(resume)
        session.commit()

        session.refresh(resume)

        return resume

    finally:
        session.close()

def create_initial_resume(resume_path, jd_path, resume_text, jd_text):
    """Store uploaded resume and JD texts in PostgreSQL before LLM evaluation."""
    return save_resume(
        resume_path=resume_path,
        jd_path=jd_path,
        resume_text=resume_text,
        jd_text=jd_text,
        match_percentage=0,
        strengths="",
        missing_skills="",
        recommendations="",
        analysis_json={"status": "processing"}
    )


def get_resume_by_id(resume_id):
    """Fetch a single resume evaluation record by primary key."""
    from models.schemas import Resume

    session = SessionLocal()
    try:
        return session.query(Resume).filter(Resume.id == resume_id).first()
    finally:
        session.close()


def update_resume_analysis(
    resume_id,
    match_percentage,
    strengths,
    missing_skills,
    recommendations,
    analysis_json
):
    """Update an existing resume record with AI agent evaluation results."""
    from models.schemas import Resume

    session = SessionLocal()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            return None

        resume.match_percentage = match_percentage
        resume.strengths = strengths
        resume.missing_skills = missing_skills
        resume.recommendations = recommendations
        resume.analysis_json = analysis_json

        session.commit()
        session.refresh(resume)
        return resume
    finally:
        session.close()


def get_all_resumes():
    from models.schemas import Resume

    session = SessionLocal()

    try:
        resumes = (
            session.query(Resume)
            .order_by(Resume.created_at.desc(), Resume.id.desc())
            .all()
        )
        return resumes

    finally:
        session.close()

def resume_exists(resume_path,jd_path):
    from models.schemas import Resume

    session = SessionLocal()

    try:
        resume = (
            session.query(Resume)
            .filter(
                and_(
                    Resume.resume_path == str(resume_path),
                    Resume.jd_path == str(jd_path)
                )
            )
            .first()
        )

        return resume

    finally:
        session.close()
