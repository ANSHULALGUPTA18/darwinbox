"""Optional LLM polish for the screening questions (Groq free tier).

The app never *needs* this. Scoring is local; the LLM only rewrites the three
rule-based questions to sound more natural and specific. Its output is
validated and thrown away if it drifts:

  * must be valid JSON with exactly 3 questions
  * each question must keep the same target as the rule-based one
  * a skill-targeted question must still name that skill
  * length must be sane

If anything fails we fall back to the rule-based questions and say so.
"""
from __future__ import annotations

import json
import os
import re

import requests

from .questions import Question

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

_SYSTEM = (
    "You help technical recruiters run screening calls. You rewrite draft screening questions "
    "so they are specific, conversational and answerable in 2-3 minutes. Never invent skills, "
    "employers or numbers that are not in the input. Reply with JSON only."
)


class LLMError(Exception):
    pass


def _prompt(drafts: list[Question], role: str, resume_excerpt: str) -> str:
    items = [{"target": q.target, "why": q.reason, "draft": q.text} for q in drafts]
    return (
        f"Role: {role}\n\n"
        f"Resume excerpt (for context only):\n{resume_excerpt[:2500]}\n\n"
        f"Draft questions:\n{json.dumps(items, indent=2)}\n\n"
        "Rewrite each draft. Keep the same order and the same 'target'. If the target is a skill, "
        "the question must mention that skill by name. One question per item, max 60 words.\n"
        'Return: {"questions": [{"target": "...", "question": "..."}, ...]}'
    )


def _validate(payload: str, drafts: list[Question]) -> list[Question]:
    match = re.search(r"\{.*\}", payload, re.DOTALL)
    if not match:
        raise LLMError("response was not JSON")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise LLMError(f"invalid JSON ({exc.msg})") from exc

    items = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(items, list) or len(items) != len(drafts):
        raise LLMError(f"expected {len(drafts)} questions")

    out = []
    for draft, item in zip(drafts, items):
        if not isinstance(item, dict):
            raise LLMError("malformed question entry")
        text = str(item.get("question", "")).strip()
        if str(item.get("target", "")).strip().lower() != draft.target.lower():
            raise LLMError(f"model changed the target of a question ({draft.target})")
        if not 20 <= len(text) <= 500:
            raise LLMError("question length out of range")
        if draft.target not in ("claim", "experience") and draft.target.lower() not in text.lower():
            raise LLMError(f"rewritten question dropped the skill '{draft.target}'")
        out.append(Question(text, draft.reason, draft.target))
    return out


def polish_questions(
    drafts: list[Question], role: str, resume_text: str, api_key: str, timeout: int = 20
) -> list[Question]:
    if not api_key:
        raise LLMError("no API key")
    try:
        resp = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": DEFAULT_MODEL,
                "temperature": 0.3,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": _prompt(drafts, role, resume_text)},
                ],
            },
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise LLMError(f"network error: {exc.__class__.__name__}") from exc

    if resp.status_code == 401:
        raise LLMError("API key was rejected")
    if resp.status_code == 429:
        raise LLMError("rate limited by the free tier")
    if resp.status_code >= 400:
        raise LLMError(f"HTTP {resp.status_code}")

    try:
        content = resp.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError) as exc:
        raise LLMError("unexpected response shape") from exc
    return _validate(content, drafts)
