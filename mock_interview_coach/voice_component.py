"""Browser speech synthesis & recognition component backed by frontend/index.html."""
from __future__ import annotations

from pathlib import Path
import streamlit.components.v1 as components

_FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
_voice_component = components.declare_component("voice_interview_ui", path=str(_FRONTEND_DIR))


def voice_input(speak: str = "", nonce: str = "", listen: bool = False, lang: str = "en-IN") -> dict | None:
    """Render the full voice interview UI (Check Microphone, Start Voice Interview, live transcript sync, I'm done answering)."""
    if not speak and not listen:
        return None
    val = _voice_component(speak=speak or "", nonce=nonce or "", listen=bool(listen), lang=lang, default=None, key=f"voice_ui_{nonce}")
    if isinstance(val, dict):
        return val
    return None
