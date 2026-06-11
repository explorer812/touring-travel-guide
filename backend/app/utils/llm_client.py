import json
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek

from app.config import DEEPSEEK_API_KEY

_llm = ChatDeepSeek(
    model="deepseek-chat",
    api_key=DEEPSEEK_API_KEY,
    temperature=0.0,
    max_tokens=4096,
)


def _strip_json_block(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        return match.group(1).strip()
    return text.strip()


def _extract_json_object(text: str) -> str:
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start != -1:
                return text[start:i + 1]
    return text


def _repair_json(text: str) -> str:
    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*]', ']', text)
    text = re.sub(r'[\x00-\x1f]', ' ', text)
    return text


def call_llm_json(system_prompt: str, user_prompt: str, max_retries: int = 2) -> dict:
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    for attempt in range(max_retries + 1):
        response = _llm.invoke(messages)
        raw = response.content
        cleaned = _strip_json_block(raw)
        cleaned = _extract_json_object(cleaned)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            repaired = _repair_json(cleaned)
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                if attempt == max_retries:
                    return {}
    return {}


def call_llm_text(system_prompt: str, user_prompt: str) -> str:
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    response = _llm.invoke(messages)
    return response.content
