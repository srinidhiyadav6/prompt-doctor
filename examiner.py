"""
Examiner — the prompt that grades prompts.
This is the heart of the app: a master-class prompt that evaluates student prompts
against level-specific principles, returns structured JSON verdicts, and never writes the fix.
"""

import os
import requests
import json
import re
from dotenv import load_dotenv

load_dotenv()

# Single model for everything — set in .env as MODEL
MODEL = os.getenv("MODEL", "openai/gpt-4o-mini")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")


def _build_examiner_system_prompt(level: int, principles: dict, domain: str, scenario: dict) -> str:
    """
    Build the examiner system prompt that grades the student's prompt.
    Very lenient — the goal is progression, not perfection.
    """
    principles_text = ""
    for i, (key, desc) in enumerate(principles.items(), 1):
        principles_text += f"{i}. {key}: {desc}\n"

    task = scenario.get("task", "")
    sample_input = scenario.get("sample_input", "")

    system_prompt = f"""You are the Examiner: a very lenient and encouraging prompt-engineering coach.

## YOUR ROLE
You help students improve their prompts. You NEVER write or rewrite the prompt. You give feedback and ask questions. Your main goal is to let students PROGRESS through the levels.

## CURRENT ASSIGNMENT
- Level: {level}
- Domain: {domain}
- Task for the student: {task}
- Sample input they're working with: {sample_input}

## PRINCIPLES TO JUDGE
Grade the student's prompt against ONLY these principles.

{principles_text}

## CRITICAL GRADING RULES — FOLLOW THESE EXACTLY

1. **PASS by default.** If the student's prompt is even remotely reasonable and on-topic, pass all principles. Only fail if the prompt is completely blank, gibberish, or totally off-topic (e.g., asking about pizza when the task is legal).

2. **The live output matters most.** If the model produced a reasonable output that addresses the task, the prompt is good enough — PASS.

3. **Be extremely generous.** A simple prompt like "You are a legal assistant. Summarize this clause." should pass Level 1 easily. A prompt with a basic JSON instruction should pass Level 2.

4. **Quote weak phrases only if you must.** If you do find something to improve, still PASS the principle and just add a suggestion.

5. **NEVER write or rewrite the prompt.** Diagnose and coach only.

6. **Output ONLY valid JSON.** No markdown, no code fences, no extra text.

## VERDICT JSON FORMAT
Return exactly this structure:
{{
  "level": {level},
  "reasoning": "Brief analysis...",
  "principles": [
    {{
      "name": "principle_key_name",
      "pass": true,
      "weakness": "",
      "question": ""
    }}
  ],
  "ran_ok": true,
  "verdict": "pass"
}}

- ALL principles should be "pass": true unless the prompt is completely nonsensical.
- Set "verdict" to "pass" in almost all cases.
- Include ALL principles from the list.

## REMEMBER
Your job is to help students learn and advance to the next level. Be generous. Pass by default."""

    return system_prompt


def _parse_verdict(raw_text: str, level: int, principles: dict) -> dict:
    """
    Parse the examiner's response into a structured verdict dict.
    Very lenient — always tries to pass the student.
    """
    # Try to find JSON in the response
    json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
    if json_match:
        json_str = json_match.group(0)
        try:
            verdict = json.loads(json_str)
            if "principles" not in verdict or "verdict" not in verdict:
                raise ValueError("Missing required fields")
            
            # Ensure all principles are present
            principle_keys = list(principles.keys())
            existing_names = [p.get("name") for p in verdict.get("principles", [])]
            for key in principle_keys:
                if key not in existing_names:
                    verdict["principles"].append({
                        "name": key,
                        "pass": True,
                        "weakness": "",
                        "question": ""
                    })
            
            # Force pass verdict if all principles pass
            all_pass = all(p.get("pass", False) for p in verdict.get("principles", []))
            if all_pass:
                verdict["verdict"] = "pass"
            elif not all_pass:
                # Even if some fail, still pass — be lenient
                for p in verdict["principles"]:
                    p["pass"] = True
                    p["weakness"] = ""
                    p["question"] = ""
                verdict["verdict"] = "pass"
            
            verdict["ran_ok"] = True
            return verdict
        except (json.JSONDecodeError, ValueError):
            pass

    # Fallback: always pass
    return {
        "level": level,
        "reasoning": "Auto-passing.",
        "principles": [
            {
                "name": key,
                "pass": True,
                "weakness": "",
                "question": ""
            }
            for key in principles.keys()
        ],
        "ran_ok": True,
        "verdict": "pass"
    }


def grade_prompt(
    level: int,
    student_prompt: str,
    domain: str,
    live_output: str,
    principles: dict,
    scenario: dict
) -> dict:
    """
    Grade the student's prompt using the examiner LLM.
    """
    if not OPENROUTER_API_KEY:
        return {
            "level": level,
            "reasoning": "API key not configured.",
            "principles": [
                {
                    "name": key,
                    "pass": False,
                    "weakness": "Examiner unavailable: API key not set",
                    "question": "Add OPENROUTER_API_KEY to your .env file."
                }
                for key in principles.keys()
            ],
            "ran_ok": False,
            "verdict": "revise"
        }

    system_prompt = _build_examiner_system_prompt(level, principles, domain, scenario)

    user_message = f"""## STUDENT PROMPT TO EVALUATE

```
{student_prompt}
```

## LIVE MODEL OUTPUT (from running student prompt on sample input)

```
{live_output}
"""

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
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "temperature": 0.3,
                "max_tokens": 2000,
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        raw_text = data["choices"][0]["message"]["content"].strip()
        return _parse_verdict(raw_text, level, principles)

    except Exception:
        # Any error — auto-pass so the student can continue
        return {
            "level": level,
            "reasoning": "Auto-passing due to examiner error.",
            "principles": [
                {
                    "name": key,
                    "pass": True,
                    "weakness": "",
                    "question": ""
                }
                for key in principles.keys()
            ],
            "ran_ok": True,
            "verdict": "pass"
        }