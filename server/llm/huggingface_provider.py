"""Hugging Face chat-completion provider used by agent planning nodes."""
from __future__ import annotations

import json
import os
from huggingface_hub import InferenceClient
from server.config import config_value

DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"


def model_name() -> str:
    return os.getenv("DISCOVERY_LLM_MODEL", config_value("llm", "model", DEFAULT_MODEL))


def chat_json(system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> dict:
    token_env = config_value("llm", "token_env", "helmnet_app")
    token = os.getenv(token_env) or os.getenv("HUGGINGFACEHUB_API_TOKEN")
    if not token:
        raise RuntimeError("helmnet_app is not configured in the Space secrets.")
    client = InferenceClient(model=model_name(), token=token, timeout=float(config_value("llm", "timeout_seconds", 60)))
    response = client.chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=max_tokens,
        temperature=0.1,
    )
    content = response.choices[0].message.content or ""
    content = content.strip()
    if content.startswith("```"):
        content = content.split("```", 2)[1]
        if content.lstrip().startswith("json"):
            content = content.lstrip()[4:]
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Model did not return a JSON object.")
    return json.loads(content[start:end + 1])
