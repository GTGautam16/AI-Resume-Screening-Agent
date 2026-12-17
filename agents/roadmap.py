from services.llm import ask_llm


def generate_learning_roadmap(parsed_resume, analysis, parsed_jd):

    prompt = f"""
        You are an AI Career Coach.

        Based on the candidate profile, skill gaps identified in the analysis, and target job requirements, create a personalized learning roadmap.

        Candidate Profile:
        {parsed_resume}

        Resume Analysis (Gaps & Recommendations):
        {analysis}

        Target Job Requirements:
        {parsed_jd}

        Create a structured roadmap including:
        1. Priority Skills to learn (closing the identified gaps)
        2. Recommended Technologies & Tools
        3. Relevant Industry Certifications
        4. Practical Hands-on Projects to build
        5. Estimated preparation timeline (weeks/months)

        Keep it structured, actionable and concise.
    """

    response = ask_llm(prompt, max_tokens=2500)

    if not response:
        return "Unable to generate learning roadmap."

    return response