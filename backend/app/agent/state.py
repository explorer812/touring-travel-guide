import operator
from typing import Annotated

from langgraph.graph.message import add_messages
from pydantic import BaseModel, ConfigDict, Field

REQUIRED_FIELDS = ["destination", "days", "people_count"]

PREFERENCE_OPTIONS = {
    "month": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "type": ["亲子", "情侣", "朋友", "个人"],
    "rhythm": ["悠闲", "正常", "特种兵"],
    "budget": ["低", "中", "高"],
    "style": ["热门必去", "便捷交通"],
    "food": ["口味优先", "不想排队", "距离优先"],
}

PREFERENCE_DEFAULTS = {
    "month": "系统当时月份",
    "type": "朋友",
    "rhythm": "正常",
    "budget": "中",
    "style": "便捷交通",
    "food": "距离优先",
}

FIELD_NAMES = {
    "destination": "目的地",
    "days": "游玩天数",
    "people_count": "出行人数",
    "month": "出行月份",
    "type": "出行类型",
    "rhythm": "出行节奏",
    "budget": "出行预算",
    "style": "风格偏好",
    "food": "美食偏好",
}

RHYTHM_MAX_HOURS = {
    "悠闲": 6.0,
    "正常": 8.0,
    "特种兵": 10.0,
}

STYLE_WEIGHTS = {
    "热门必去": {"hot": 0.7, "transport": 0.3},
    "便捷交通": {"hot": 0.3, "transport": 0.7},
}


class TravelState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    messages: Annotated[list, add_messages] = Field(default_factory=list)
    user_input: str = ""
    user_profile: dict = Field(default_factory=dict)
    raw_notes: list = Field(default_factory=list)
    poi_frequencies: dict = Field(default_factory=dict)
    poi_daytime_map: dict = Field(default_factory=dict)
    poi_duration_map: dict = Field(default_factory=dict)
    transfer_matrix: dict = Field(default_factory=dict)
    poi_locations: dict = Field(default_factory=dict)
    route_plan: dict = Field(default_factory=dict)
    food_plan: dict = Field(default_factory=dict)
    itinerary: dict = Field(default_factory=dict)
    alternative_plans: list = Field(default_factory=list)
    planning_log: Annotated[list, operator.add] = Field(default_factory=list)
