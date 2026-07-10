# Prompt Doctor — Specification Document

## Overview

**Prompt Doctor** is a Streamlit-based interactive lab where the user writes prompts that are graded by an AI examiner (another prompt). The user climbs a five-level ladder of prompt-engineering difficulty, with each level demanding a new technique. The app provides a two-panel layout: a prompt editor on the left and an examiner verdict + live output on the right.

**Duration:** 60 minutes  
**Stack:** Streamlit + OpenRouter  
**Starting Point:** Provided scaffold  
**Constraint:** No RAG · no tools · prompt-only

---

## Core Concept

Unlike a typical quiz app (Day 1), Prompt Doctor (Day 2) flips the lens: **the prompt itself is the thing you build, grade, and improve** — and the grader is another prompt you write.

| | Document Quiz (Day 1) | Prompt Doctor (Day 2) |
|---|---|---|
| **What you build** | An app with an LLM inside | A prompt that grades prompts |
| **Who gets evaluated** | The uploaded document / test-taker | Your own prompting skill |
| **The hard part** | App plumbing + one working prompt | The prompt — there's nothing else |
| **Shape of the work** | Single-shot: generate → grade → done | A five-level climb: pass, then harder |

---

## The Role-Reversal Loop

**You** = the patient. **The AI** = the doctor — but this doctor **only diagnoses**. Every cure is a prompt you type yourself.

1. **Pick your domain.** Legal, healthcare, customer support, your own side project — anything you care about.
2. **Read the level's task.** The app states a task in your domain and shows a sample input.
3. **Write a prompt.** Your prompt, your words — no templates handed to you.
4. **The examiner runs and grades it.** It executes your prompt on the sample input, then scores the prompt against the level's principles.
5. **Read the verdict.** Per-principle ✓ / ✗, the exact weak spot quoted back to you, one pointed question, and the live model output.
6. **Revise and resubmit.** Tighten the prompt and watch the output clean up as the score turns green.
7. **Advance.** Pass, and the next level returns the same task — harder.

### The One Rule

The examiner is **forbidden** from writing or rewriting your prompt. It may quote your weak phrase, name the principle you missed, and ask a question — but the words of the fix are always yours.

---

## The Five-Level Ladder

| Lvl | Name | What it forces you to add | You pass when… |
|---|---|---|---|
| 1 | **Basic** | Role + a clear, complete instruction | The response is on-task and correct — no rambling, no missing the ask. |
| 2 | **Structured** | An explicit output format / schema | Output is valid JSON matching the schema on every run. |
| 3 | **Few-shot** | Worked examples for an ambiguous case | Your examples make the model nail a case it kept getting wrong. |
| 4 | **Reasoning** | Chain-of-thought on a multi-step version | A trickier, edge-case-laden task comes out right with visible reasoning. |
| 5 | **Robust** | Defensive constraints | Your prompt survives a messy / adversarial input the examiner throws at it. |

---

## App Architecture

```
prompt_doctor/
├── app.py         # Streamlit shell — two-panel layout (provided)
├── levels.py      # The 5-level ladder + one sample input per level (provided)
├── runner.py      # Runs the student's prompt on the level's sample input (provided)
├── examiner.py    # ← YOU BUILD THIS: the examiner prompt + the grading call
└── .env           # OPENROUTER_API_KEY=...
```

### `app.py` — Streamlit Shell (Provided)
- Two-panel layout:
  - **Left panel:** Prompt editor, domain picker, level tracker
  - **Right panel:** Examiner verdict (✓ / ✗ per principle) + live output
- Layout must be left as-is.

### `levels.py` — Level Definitions (Provided)
- Contains the 5 level definitions with one sample input per level.

### `runner.py` — Prompt Runner (Provided)
- Runs the user's prompt on the level's sample input and returns the output.

### `examiner.py` — The Examiner Prompt (TO BE BUILT)
- Contains the system prompt that grades student prompts.
- Must encode every principle from the lab.

---

## The Examiner Prompt Specification

The examiner is itself a master-class prompt that must encode:

| Requirement | Description |
|---|---|
| **Role** | A strict-but-fair prompt-engineering examiner — set the persona explicitly. |
| **Scope** | Judge ONLY the principles for the current level (passed in), in its own words — specific, never generic. |
| **Evidence** | For every failed principle, quote the exact weak phrase or name what is missing. |
| **Coaching, not curing** | Exactly one pointed question per gap — and never an example fix. |
| **Reasoning** | Think step by step before the verdict (chain-of-thought), then emit only the JSON. |
| **Structured output** | Return the defined JSON schema so the app can render the panel reliably. |

### Starting Skeleton

```python
# examiner.py — you write the prompt; it grades theirs.

EXAMINER_SYSTEM = """
You are the Examiner: a strict but fair prompt-engineering assessor.

Grade STUDENT_PROMPT for LEVEL {level}. Judge ONLY these principles:

{principles_for_this_level}

Obey these rules:
1. Judge against the principles in your OWN words — be specific.
2. For each failed principle, quote the exact weak phrase (or name what's missing).
3. Ask ONE pointed question that leads to the fix.
4. NEVER write, rewrite, or give an example of a corrected prompt. Diagnose only.
5. Reason step by step, THEN output ONLY the JSON verdict.
"""
```

**TODO items:**
- [ ] Inject the level's principles + the student's prompt
- [ ] Call OpenRouter (pin ONE capable judge model so grading stays consistent)
- [ ] Parse the JSON verdict and hand it back to `app.py`

### Verdict JSON Schema

```json
{
  "level": 2,
  "principles": [
    {
      "name": "output_format",
      "pass": false,
      "weakness": "no schema given; 'just give the results' is open-ended",
      "question": "What exact fields and types must the model return every time?"
    }
  ],
  "ran_ok": true,
  "verdict": "revise"
  // "verdict": "pass" once every principle is green
}
```

---

## User Flow

1. User opens the Streamlit app.
2. Picks a domain from the domain picker (left panel).
3. Reads the current level's task and sample input.
4. Writes a prompt in the editor.
5. Clicks submit → the app runs the prompt on the sample input & the examiner grades it.
6. Right panel shows:
   - Per-principle ✓ / ✗ with quoted weakness + question
   - Live model output
7. User revises prompt and resubmits until all principles pass.
8. Level advances; repeat from step 3.
9. Goal: clear at least Levels 1–3 by end of session.

---

## Stretch Goals

1. **Examiner on trial.** Send the same prompt to two different judge models and compare verdicts.
2. **Running scorecard.** Have the examiner name which Day-2 principle each gap maps to and keep a tally across levels.
3. **Temperature lab.** Show winning prompt's output at temperature 0 vs 1.
4. **Leaderboard.** Fewest revisions to reach Level 5.

---

## Success Criteria (Done by 3:00)

- [ ] A domain is picked and at least Levels 1–3 are cleared.
- [ ] The user can explain — in today's vocabulary — what the examiner checks at each level and why it refused to write the prompt for them.
- [ ] The examiner returns a clean JSON verdict every time.
- [ ] The on-screen ✓ / ✗ panel updates as the user revises.
- [ ] One prompt per cleared level is saved — the user's prompt toolkit, earned the hard way.

---

## Key Principles Enforced by the Examiner (Day 2)

- **Role** — Clear persona and context
- **Instruction** — Complete, unambiguous direction
- **Output Format** — Structured schema adherence
- **Few-shot** — Worked examples for ambiguous cases
- **Chain-of-Thought** — Step-by-step reasoning for multi-step tasks
- **Defensive Constraints** — Robustness against adversarial/messy input