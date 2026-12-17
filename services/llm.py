import os
import time

from dotenv import load_dotenv
from groq import Groq, RateLimitError, APIError

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-oss-120b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


def ask_groq(prompt, max_tokens=1500, temperature=0, retries=3):
    """
    Sends prompt to Groq Free LLM with token budgeting and automatic rate-limit backoff.
    """
    if not groq_client:
        raise ValueError("GROQ_API_KEY is not configured in .env")

    for attempt in range(retries):
        try:
            params = {
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": temperature
            }
            if max_tokens:
                params["max_tokens"] = max_tokens

            response = groq_client.chat.completions.create(**params)
            return response.choices[0].message.content

        except RateLimitError as e:
            wait_time = (attempt + 1) * 3
            print(f"Warning: Groq RateLimit hit (attempt {attempt + 1}/{retries}). Waiting {wait_time}s... Error: {e}")
            if attempt < retries - 1:
                time.sleep(wait_time)
            else:
                raise RuntimeError(f"Groq API rate limit exceeded after {retries} retries: {e}")
        except APIError as e:
            if attempt < retries - 1 and ("rate" in str(e).lower() or "tpm" in str(e).lower()):
                wait_time = (attempt + 1) * 3
                print(f"Warning: Groq rate limit issue. Waiting {wait_time}s... Error: {e}")
                time.sleep(wait_time)
            else:
                print(f"Groq API Error: {e}")
                raise RuntimeError(f"Groq API Error: {e}")
        except Exception as e:
            print(f"LLM Error: {e}")
            raise RuntimeError(f"LLM Error: {e}")


def ask_ollama(prompt, max_tokens=1500, temperature=0):
    """
    Sends prompt to local Ollama instance for 100% local, offline inference.
    """
    try:
        from ollama import Client as OllamaClient
        ollama_client = OllamaClient(host=OLLAMA_HOST)
        options = {"temperature": temperature}
        if max_tokens:
            options["num_predict"] = max_tokens

        response = ollama_client.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options=options
        )
        return response["message"]["content"]
    except Exception as e:
        raise RuntimeError(
            f"Ollama inference error with model '{OLLAMA_MODEL}' at {OLLAMA_HOST}: {e}. "
            f"Please ensure Ollama is running and model '{OLLAMA_MODEL}' is installed (e.g. 'ollama pull {OLLAMA_MODEL}')."
        )


def ask_llm(prompt, max_tokens=1500, temperature=0):
    """
    Unified LLM router supporting Groq Free Models and Local Ollama Models.
    Switch provider via LLM_PROVIDER in .env ('groq' or 'ollama').
    """
    provider = os.getenv("LLM_PROVIDER", LLM_PROVIDER).lower()

    if provider == "ollama":
        return ask_ollama(prompt, max_tokens=max_tokens, temperature=temperature)

    # Default to Groq Free Tier
    try:
        return ask_groq(prompt, max_tokens=max_tokens, temperature=temperature)
    except Exception as e:
        fallback_to_ollama = os.getenv("FALLBACK_TO_OLLAMA", "false").lower() in ("true", "1")
        if fallback_to_ollama:
            print(f"Warning: Groq failed ({e}). Falling back to local Ollama...")
            return ask_ollama(prompt, max_tokens=max_tokens, temperature=temperature)
        raise