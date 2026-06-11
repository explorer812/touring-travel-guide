from datetime import datetime

from langgraph.types import interrupt

from app.agent.state import (
    FIELD_NAMES,
    PREFERENCE_DEFAULTS,
    PREFERENCE_OPTIONS,
    REQUIRED_FIELDS,
    TravelState,
)
from app.utils.llm_client import call_llm_json


EXTRACT_PROFILE_PROMPT = """你是一个旅行信息提取助手。你的任务是从用户的对话中提取旅行规划所需的关键信息。

需要提取的字段：
1. destination（目的地）：用户想去旅行的城市或地区名称
2. days（游玩天数）：用户计划旅行的天数，必须是整数
3. people_count（出行人数）：出行的人数，必须是整数
4. month（出行月份）：用户提到的出行月份
5. type（出行类型）：从"个人/朋友/家庭/情侣"中选择
6. rhythm（出行节奏）：从"悠闲/正常/特种兵"中选择
7. budget（出行预算）：从"低/中/高"中选择
8. style（出行风格）：从"热门必去/便捷交通"中选择
9. food（美食偏好）：从"口味优先/不想排队/距离优先"中选择

提取规则：
1. 只提取用户明确表达的信息，未提及的字段留空字符串""
2. 从上下文推断合理值（如"我们两个人"→people_count=2, type="朋友"）
3. "特种兵式旅游"→rhythm="特种兵"
4. "穷游"→budget="低"，"不差钱"→budget="高"
5. "不想排队"→food="不想排队"
6. 目的地要提取标准城市名称

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"destination": "", "days": "", "people_count": "", "month": "", "type": "", "rhythm": "", "budget": "", "style": "", "food": ""}"""


def _extract_with_llm(user_input: str, existing_profile: dict) -> dict:
    context_parts = []
    if existing_profile:
        known = {k: v for k, v in existing_profile.items() if v}
        if known:
            context_parts.append(f"已知的用户信息: {known}")

    context_parts.append(f"用户最新输入: {user_input}")
    full_context = "\n".join(context_parts)

    result = call_llm_json(EXTRACT_PROFILE_PROMPT, full_context)

    profile = dict(existing_profile)

    field_mapping = {
        "destination": str,
        "days": int,
        "people_count": int,
        "month": str,
        "type": str,
        "rhythm": str,
        "budget": str,
        "style": str,
        "food": str,
    }

    for field, converter in field_mapping.items():
        value = result.get(field, "")
        if value and str(value).strip():
            try:
                profile[field] = converter(value) if converter != str else str(value).strip()
            except (ValueError, TypeError):
                pass

    return profile


def extract_profile(state: TravelState) -> dict:
    user_input = state.user_input
    existing_profile = state.user_profile

    all_messages = state.messages
    full_context = user_input
    if all_messages:
        msg_contents = []
        for m in all_messages:
            if isinstance(m, dict):
                msg_contents.append(m.get("content", ""))
            else:
                msg_contents.append(getattr(m, "content", str(m)))
        full_context = " ".join(msg_contents) + " " + user_input

    profile = _extract_with_llm(full_context, existing_profile)

    return {
        "user_profile": profile,
        "planning_log": [f"LLM从用户输入提取画像: {profile}"],
    }


def ask_missing(state: TravelState) -> dict:
    profile = state.user_profile
    missing = [f for f in REQUIRED_FIELDS if not profile.get(f)]

    missing_names = [FIELD_NAMES.get(f, f) for f in missing]
    question = f"请告诉我您的{'、'.join(missing_names)}，以便我为您规划行程。"

    user_response = interrupt({
        "type": "ask_missing",
        "question": question,
        "missing_fields": missing,
    })

    return {
        "user_input": str(user_response),
        "messages": [
            {"role": "assistant", "content": question},
            {"role": "user", "content": str(user_response)},
        ],
        "planning_log": [f"缺失信息追问: {missing_names}，用户回复: {user_response}"],
    }


def collect_preferences(state: TravelState) -> dict:
    profile = dict(state.user_profile)

    known_prefs = {k: v for k, v in profile.items() if k in PREFERENCE_OPTIONS and v}
    unknown_prefs = {
        k: v for k, v in PREFERENCE_OPTIONS.items() if k not in known_prefs
    }

    if unknown_prefs:
        form = {}
        for key, options in unknown_prefs.items():
            form[key] = {
                "label": FIELD_NAMES.get(key, key),
                "options": options,
                "default": PREFERENCE_DEFAULTS.get(key, ""),
            }

        user_response = interrupt({
            "type": "preference_form",
            "form": form,
            "message": "请选择您的出行偏好（也可以点击「忽略」跳过，将使用默认值）",
        })

        if user_response is None or user_response == "skip":
            for key in unknown_prefs:
                profile[key] = PREFERENCE_DEFAULTS.get(key, "")
        else:
            for key, value in (user_response or {}).items():
                profile[key] = value
            for key in unknown_prefs:
                if key not in (user_response or {}):
                    profile[key] = PREFERENCE_DEFAULTS.get(key, "")

    for key, default in PREFERENCE_DEFAULTS.items():
        if key not in profile or not profile[key]:
            profile[key] = default

    if profile.get("month") == "系统当时月份":
        profile["month"] = f"{datetime.now().month}月"

    people_count = profile.get("people_count", 1)
    if people_count and int(people_count) <= 1:
        if not profile.get("type") or profile["type"] == "朋友":
            profile["type"] = "个人"
    else:
        if not profile.get("type") or profile["type"] == "个人":
            profile["type"] = "朋友"

    return {
        "user_profile": profile,
        "planning_log": [f"偏好采集完成: {profile}"],
    }
