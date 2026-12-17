from services.llm import ask_llm


def generate_interview_questions(parsed_resume, parsed_jd):

    prompt = f"""
        You are an AI Technical Interviewer.

        Based on the candidate profile and job requirements, generate targeted interview questions:
        - 5 Technical Questions (probing required skills)
        - 3 HR / Behavioral Questions
        - 2 Project-based Questions (probing candidate's actual projects vs job needs)

        Candidate Profile:
        {parsed_resume}

        Job Requirements:
        {parsed_jd}

        Return concise, high-value questions.
    """

    response = ask_llm(prompt, max_tokens=2000)

    if not response:
        return "Unable to generate interview questions."

    return response