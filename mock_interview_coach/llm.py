"""Lightweight LLM wrapper supporting optional OpenAI-compatible providers or rule-based fallback."""
from __future__ import annotations

import os
import requests
import config


class LLM:
    def __init__(self):
        self.provider = config.LLM_PROVIDER if config.LLM_PROVIDER in config.PROVIDERS else "none"
        self.enabled = False

    def status(self) -> dict:
        if self.provider == "none":
            return {"ok": False, "provider": "none", "model": "rule-based", "detail": "Rule-based mode"}
        cfg = config.PROVIDERS[self.provider]
        key_env = cfg.get("key_env")
        api_key = os.getenv(key_env, "") if key_env else "local"
        if key_env and not api_key:
            return {"ok": False, "provider": self.provider, "model": cfg["model"], "detail": f"Missing {key_env}"}
        return {"ok": True, "provider": self.provider, "model": cfg["model"], "detail": "Ready"}

    def available(self) -> bool:
        return bool(self.enabled and self.status().get("ok"))

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        if not self.available():
            return ""
        cfg = config.PROVIDERS[self.provider]
        base = cfg["base"].rstrip("/")
        model = cfg["model"]
        key_env = cfg.get("key_env")
        headers = {"Content-Type": "application/json"}
        if key_env:
            key_val = os.getenv(key_env, "")
            if key_val:
                headers["Authorization"] = f"Bearer {key_val}"
        try:
            resp = requests.post(
                f"{base}/chat/completions",
                headers=headers,
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                },
                timeout=config.LLM_TIMEOUT,
            )
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices") or []
                if choices:
                    return (choices[0].get("message") or {}).get("content", "").strip()
        except Exception:
            pass
        return ""
