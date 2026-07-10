"""
Runner — executes the student's prompt on the level's sample input.
Uses OpenRouter to get a real model response.
"""

import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

# Single model for everything — set in .env as MODEL
MODEL = os.getenv("MODEL", "openai/gpt-4o-mini")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")


def run_student_prompt(student_prompt: str, sample_input: str) -> str:
    """
    Execute the student's prompt on the given sample input using OpenRouter.
    Returns the model's text output.
    """
    if not OPENROUTER_API_KEY:
        return "[ERROR: OPENROUTER_API_KEY not set. Add it to your .env file.]"

    try:
        response = requests.post(
            f"{OPENROUTER_BASE}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": student_prompt
                    },
                    {
                        "role": "user",
                        "content": sample_input
                    }
                ],
                "temperature": 0.3,
                "max_tokens": 1500,
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return content.strip()
    except requests.exceptions.Timeout:
        return "[ERROR: Request timed out. Please try again.]"
    except requests.exceptions.RequestException as e:
        return f"[ERROR: API request failed: {str(e)}]"
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        return f"[ERROR: Failed to parse API response: {str(e)}]"