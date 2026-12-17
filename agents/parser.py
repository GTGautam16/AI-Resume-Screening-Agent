from services.llm import ask_llm

def parse_resume(resume_text):
    """
    Extracts a high-density, compact candidate profile from the resume.
    """
    prompt = f"""
        You are an expert Resume Parser.

        Extract the core candidate profile from this resume:
        - Candidate Name & Title
        - Core Technical Skills & Frameworks
        - Summary of Work Experience (Roles, Technologies, Key Achievements)
        - Education & Relevant Certifications
        - Notable Projects

        Resume:
        {resume_text}

        Return a concise, high-density structured summary (maximum 300 words).
    """

    return ask_llm(prompt, max_tokens=1500)

def parse_job_description(jd_text):
    """
    Extracts a high-density, compact requirements summary from the Job Description.
    """
    prompt = f"""
        You are an expert Technical Recruiter.

        Extract the key job requirements from this Job Description:
        - Position Title & Experience Level
        - Mandatory / Required Technical Skills & Tools
        - Preferred / Good-to-Have Skills
        - Primary Responsibilities & Key Deliverables
        - Education or Eligibility Requirements

        Job Description:
        {jd_text}

        Return a concise, high-density structured summary (maximum 300 words).
    """

    return ask_llm(prompt, max_tokens=1500)