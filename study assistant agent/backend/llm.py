"""Thin wrapper around the Gemini API.

Every prompting technique in this project goes through call_llm(), so the
only place that knows about Gemini is this file.

Settings (read from backend/.env):
    GEMINI_API_KEY  - your Google AI Studio key
    GEMINI_MODEL    - model name shown in AI Studio (default below)
    MOCK_LLM=1      - skip the real API and return a placeholder reply
"""

import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "gemini-3.8-flash"


class LLMError(Exception):
    """Raised when the model cannot be reached or returns nothing."""


def is_mock_mode():
    return (
        os.getenv("MOCK_LLM", "").strip() == "1"
        or not os.getenv("GEMINI_API_KEY", "").strip()
    )


def call_llm(messages, system=None):
    """Send a conversation to the model and return its text reply.

    messages: list of {"role": "user" | "model", "text": "..."}
              (a plain string is treated as one user message)
    system:   optional system instruction (used for role prompting / FAQ)
    """
    if isinstance(messages, str):
        messages = [{"role": "user", "text": messages}]

    if is_mock_mode():
        return _mock_reply(messages, system)

    # Imported here so mock mode works even if the SDK is not installed.
    from google import genai
    from google.genai import types

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    try:
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY").strip())

        contents = [
            types.Content(
                role=m["role"],
                parts=[types.Part.from_text(text=m["text"])],
            )
            for m in messages
        ]

        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=0.4,
                max_output_tokens=800,
            ),
        )
        text = (response.text or "").strip()
    except Exception as error:  # network, quota (429), bad key, bad model...
        raise LLMError(_friendly(error)) from error

    if not text:
        raise LLMError("The model returned an empty reply. Try rephrasing.")
    return text


def _friendly(error):
    message = str(error)
    lowered = message.lower()
    if "429" in message or "quota" in lowered or "resource_exhausted" in lowered:
        return "Gemini free-tier limit reached. Wait a minute and try again."
    if "api key" in lowered or "401" in message or "403" in message:
        return "Gemini rejected the API key. Check GEMINI_API_KEY in backend/.env."
    if "404" in message or "not found" in lowered:
        return (
            "Model not found. Set GEMINI_MODEL in backend/.env to a model "
            "name listed in Google AI Studio."
        )
    return "Could not reach Gemini: " + message[:200]


def _mock_reply(messages, system):
    question = messages[-1]["text"]
    return (
        "[MOCK MODE - no API call was made]\n"
        "Set GEMINI_API_KEY in backend/.env (and remove MOCK_LLM=1) to get "
        "real answers.\n\n"
        f"The prompt ended with: {question[:150]}"
    )
