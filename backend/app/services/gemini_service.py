"""Gemini answers grounded in Google Search, so REX can look up live college details.

Needs GEMINI_API_KEY (free from https://aistudio.google.com/apikey) and the
`google-genai` package. Every function returns None when Gemini is unavailable
or fails, so callers can fall back to dataset answers.
"""
import logging
import os

try:
    from google import genai
    from google.genai import types
except Exception:  # package not installed
    genai = None
    types = None

log = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """You are REX, a friendly campus guide that helps students learn about colleges in India and find their way around campuses.

How to answer:
- Use the REX DATA provided first for contact details and campus places. It may be incomplete.
- Use Google Search for anything else: courses, admissions, eligibility, entrance exams, cutoffs, fees, scholarships, hostels, placements, rankings, accreditation, events, and how to get to a campus.
- Prefer official college websites and government sources. Fees, cutoffs and deadlines change every year, so say which year the figures are for and suggest confirming with the college.
- If you can't find something reliable, say so. Never invent phone numbers, fees, dates or names.
- For places on a campus that has a REX campus map, tell the student they can open the campus map in REX for directions.
- Be concise: a short answer first, then key details as short bullet points. Use plain Markdown (bold, bullets, links) and no tables."""

_client = None


def is_available():
    return genai is not None and bool(os.getenv("GEMINI_API_KEY"))


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return _client


def _sources(response):
    """Collect unique web sources from the grounding metadata."""
    sources, seen = [], set()
    for candidate in response.candidates or []:
        metadata = candidate.grounding_metadata
        for chunk in (metadata.grounding_chunks if metadata else None) or []:
            web = chunk.web
            if web and web.uri and web.uri not in seen:
                seen.add(web.uri)
                sources.append({"title": web.title or web.domain or web.uri, "url": web.uri})
    return sources


def ask_with_web(question, context, history=None):
    """Answer `question` using REX `context` plus Google Search.

    `history` is a list of {"role": "user"|"assistant", "content": str} for follow-up questions.
    Returns {"answer": str, "sources": [{"title", "url"}]} or None.
    """
    if not is_available():
        return None
    contents = []
    for turn in history or []:
        role = "model" if turn["role"] == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=turn["content"])]))
    contents.append(types.Content(
        role="user",
        parts=[types.Part.from_text(text=f"REX DATA:\n{context}\n\nQUESTION: {question}")],
    ))
    try:
        response = _get_client().models.generate_content(
            model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                tools=[types.Tool(google_search=types.GoogleSearch())],
                temperature=0.3,
            ),
        )
    except Exception:
        log.exception("Gemini request failed")
        return None
    text = (response.text or "").strip()
    if not text:
        return None
    return {"answer": text, "sources": _sources(response)}
