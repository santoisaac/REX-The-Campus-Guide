try:
    import google.generativeai as genai
    import os
    _genai_available = True
except Exception:
    genai = None
    _genai_available = False

if _genai_available:
    try:
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        model = genai.GenerativeModel("gemini-2.5-flash")
    except Exception:
        model = None

def ask_gemini(prompt):
    if not _genai_available or model is None:
        return ""  # empty response when Gemini not available
    response = model.generate_content(prompt)
    return getattr(response, 'text', '')