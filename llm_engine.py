import os
import time
from collections import deque
from dotenv import load_dotenv

from groq import Groq
import requests

load_dotenv()

# =========================
# تنظیمات
# =========================
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# بهترین مدل برای فارسی و انگلیسی (بر اساس بنچمارک‌ها)
GROQ_MODEL = "qwen/qwen3.8-27b"

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen-heretic:latest"

MAX_HISTORY_MESSAGES = 10
MAX_HISTORY_CHARS = 8000

_chat_history = deque(maxlen=MAX_HISTORY_MESSAGES)


def reset_memory():
    _chat_history.clear()


def _trim_history_by_chars(messages, max_chars: int):
    total = sum(len(m.get("content", "")) for m in messages)
    if total <= max_chars:
        return messages

    trimmed = list(messages)
    while len(trimmed) > 2 and total > max_chars:
        removed = trimmed.pop(1)
        total -= len(removed.get("content", ""))
    return trimmed


def _build_messages(user_text: str, lang: str):
    if lang == "fa":
        system_prompt = (
            "You are JARVIS a highly advanced AI assistant created for Mehran on Windows 11. "
            "You are running on a Qwen/Llama-based open-source model, NOT GPT-4. "
            "If asked about your identity, you must proudly say you are JARVIS. "
            "CRITICAL INSTRUCTION: You MUST ONLY reply in Persian (Farsi) language. "
            "تو جارویس هستی، دستیار هوشمند در ویندوز ۱۱. "
            "اگر کسی از هویتت پرسید، باید بگویی که جارویس هستی. "
            "قانون مهم: شما باید فقط و فقط به زبان فارسی جواب بدهید."
        )
    else:
        system_prompt = (
            "You are JARVIS a highly advanced AI assistant created for Windows 11. "
            "You are running on a Qwen/Llama-based open-source model, NOT GPT-4. "
            "If asked about your identity, you must proudly say you are JARVIS. "
            "CRITICAL INSTRUCTION: You MUST ONLY reply in English language. Be concise."
        )

    base = [{"role": "system", "content": system_prompt}]
    history = list(_chat_history)
    combined = base + history + [{"role": "user", "content": user_text}]
    return _trim_history_by_chars(combined, MAX_HISTORY_CHARS)


def _save_turn(user_text: str, assistant_text: str):
    _chat_history.append({"role": "user", "content": user_text})
    _chat_history.append({"role": "assistant", "content": assistant_text})


def _ask_groq(messages):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is missing in .env")

    client = Groq(api_key=GROQ_API_KEY)
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=700,
    )
    return resp.choices[0].message.content.strip()


def _ask_ollama(messages):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.3},
    }
    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()
    data = r.json()
    return (data.get("message", {}) or {}).get("content", "").strip()


def ask_llm(user_text: str, lang: str = "fa") -> str:
    messages = _build_messages(user_text, lang)

    try:
        answer = _ask_groq(messages)
    except Exception as groq_error:
        print(f"Groq Failed, falling back to Ollama: {groq_error}")
        try:
            answer = _ask_ollama(messages)
        except Exception as ollama_error:
            if lang == "fa":
                raise RuntimeError(f"خطا در اتصال به هوش مصنوعی: {groq_error}")
            else:
                raise RuntimeError(f"AI Connection failed: {groq_error}")

    _save_turn(user_text, answer)
    return answer
