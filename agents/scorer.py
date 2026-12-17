import json
import re

from services.llm import ask_llm


def score_resume(parsed_resume, parsed_jd):

    prompt = f"""
    You are an AI Resume Scoring Agent.

    Compare the candidate's profile with the Job Requirements.

    Return ONLY a valid JSON object.
    Do NOT explain anything.
    Do NOT write markdown.
    Do NOT add notes before or after the JSON.

    Candidate Profile:
    {parsed_resume}

    Job Requirements:
    {parsed_jd}

    JSON format:

    {{
        "match_percentage": 0,
        "strengths": ["list top strengths matching the role"],
        "missing_skills": ["list required skills the candidate lacks"],
        "recommendations": ["actionable advice to improve candidate fit"]
    }}
    """

    response = ask_llm(prompt, max_tokens=2500)

    # Remove markdown codeblocks if present
    cleaned = (
        response.replace("```json", "")
        .replace("```", "")
        .strip()
    )

    # Extract JSON object
    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start != -1:
        candidate_json = cleaned[start:end + 1] if end != -1 and end > start else cleaned[start:]
        
        # 1. Direct parse attempt
        try:
            return json.loads(candidate_json)
        except Exception:
            pass

        # 2. Auto-close truncated JSON attempt
        for closing in ['"]\n}', '"\n]}', '"]}', ']}', '\n]}', '}\n}']:
            try:
                return json.loads(candidate_json + closing)
            except Exception:
                continue

        # 3. Robust regex fallback parser
        match_pct = 50
        pct_match = re.search(r'"match_percentage"\s*:\s*(\d+)', cleaned)
        if pct_match:
            match_pct = int(pct_match.group(1))

        def parse_list(key):
            m = re.search(rf'"{key}"\s*:\s*\[(.*?)\]', cleaned, re.DOTALL)
            if not m:
                return []
            items = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', m.group(1))
            return [it.strip() for it in items if it.strip()]

        strengths = parse_list("strengths")
        missing_skills = parse_list("missing_skills")
        recommendations = parse_list("recommendations")

        if strengths or missing_skills or recommendations:
            return {
                "match_percentage": match_pct,
                "strengths": strengths or ["Demonstrated relevant technical capabilities"],
                "missing_skills": missing_skills or ["Specific requirements specified in the job description"],
                "recommendations": recommendations or ["Bridge identified gaps through targeted practical projects"]
            }

    raise ValueError("AI did not return a valid JSON response.")