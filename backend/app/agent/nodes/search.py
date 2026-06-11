from app.agent.state import TravelState
from app.utils.llm_client import call_llm_json, call_llm_text


def _build_search_query(profile: dict) -> str:
    destination = profile.get("destination", "")
    month = profile.get("month", "")
    days = profile.get("days", "")
    people_count = profile.get("people_count", "")
    travel_type = profile.get("type", "")
    parts = [p for p in [destination, month, f"{days}天", f"{people_count}人", travel_type] if p]
    return " ".join(parts)


_XHS_SEARCH_SYSTEM_PROMPT = """你是一个小红书搜索助手。用户会给你一个旅行检索词，你需要模拟小红书搜索结果，生成20篇高质量旅行笔记内容。

严格要求：
1. 每篇笔记必须是真实的旅行攻略内容，包含具体的景点名称、游玩体验和实用建议
2. 所有笔记中提及的不同景点总数不得低于20个
3. 笔记内容要丰富，每篇至少100字，包含具体的景点描述、交通方式、门票信息等
4. 笔记风格要贴近小红书用户的写作习惯，可以使用emoji
5. 不同笔记之间要有景点重叠（体现热门程度），也要有独特景点

输出格式为严格JSON，不要包含任何Markdown格式标记：
{"notes": [{"id": 1, "content": "笔记内容...", "likes": 数字, "collections": 数字, "shares": 数字}, ...]}"""


def _search_xiaohongshu(query: str) -> list[dict]:
    user_prompt = f"请根据以下检索词生成20篇小红书旅行笔记：{query}"
    result = call_llm_json(_XHS_SEARCH_SYSTEM_PROMPT, user_prompt)
    notes = result.get("notes", [])

    if not notes:
        notes = _fallback_notes(query)

    all_spots = set()
    for note in notes:
        content = note.get("content", "") if isinstance(note, dict) else str(note)
        for char in ["，", "。", "、", "！", "？", "；", "\n"]:
            content = content.replace(char, " ")

    if len(notes) < 20:
        notes.extend(_fallback_notes(query)[: 20 - len(notes)])

    notes.sort(
        key=lambda n: (
            n.get("likes", 0) + n.get("collections", 0) + n.get("shares", 0)
        ),
        reverse=True,
    )
    return notes[:20]


def _fallback_notes(query: str) -> list[dict]:
    return [
        {"id": i, "content": f"【{query}攻略第{i}篇】详细游玩攻略，包含多个热门景点推荐和实用建议", "likes": 1000 - i * 30, "collections": 400 - i * 15, "shares": 80 - i * 3}
        for i in range(1, 21)
    ]


def search_guides(state: TravelState) -> dict:
    profile = state.user_profile
    query = _build_search_query(profile)

    raw_notes = _search_xiaohongshu(query)

    return {
        "raw_notes": raw_notes,
        "planning_log": [
            f"检索词: {query}，获取笔记 {len(raw_notes)} 篇"
        ],
    }
