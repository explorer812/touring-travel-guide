from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agent.graph import compiled_graph
from app.agent.nodes.food import (
    step1_classify_meal_tags,
    step6_build_food_plan,
    step7_build_itinerary,
)
from app.agent.state import TravelState
from app.utils.cache_manager import cache_manager

app = FastAPI(title="Travel Agent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    thread_id: str
    user_input: str


class ResumeRequest(BaseModel):
    thread_id: str
    response: str | dict | None = None


class ReplacePlanRequest(BaseModel):
    thread_id: str
    plan_index: int = 0


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.post("/chat")
async def chat(req: ChatRequest):
    cache_manager.clear_all()
    config = {"configurable": {"thread_id": req.thread_id}}
    result = compiled_graph.invoke(
        {"user_input": req.user_input, "messages": []}, config
    )
    return _format_state_response(req.thread_id, result, config)


@app.post("/resume")
async def resume(req: ResumeRequest):
    from langgraph.types import Command

    config = {"configurable": {"thread_id": req.thread_id}}
    result = compiled_graph.invoke(Command(resume=req.response), config)
    return _format_state_response(req.thread_id, result, config)


@app.post("/replace_plan")
async def replace_plan(req: ReplacePlanRequest):
    config = {"configurable": {"thread_id": req.thread_id}}
    new_state = replace_total_plan(req.thread_id, req.plan_index)
    return {
        "thread_id": req.thread_id,
        "status": "plan_replaced",
        "plan_index_used": req.plan_index,
        "remaining_alternatives": len(new_state.alternative_plans),
        "route_plan": new_state.route_plan,
        "food_plan": new_state.food_plan,
        "itinerary": new_state.itinerary,
        "alternative_plans_count": len(new_state.alternative_plans),
    }


def replace_total_plan(thread_id: str, plan_index: int = 0) -> TravelState:
    config = {"configurable": {"thread_id": thread_id}}
    current_state = compiled_graph.get_state(config)

    if not current_state or not current_state.values:
        raise HTTPException(status_code=404, detail="未找到该会话的状态")

    values = current_state.values
    alternative_plans = values.get("alternative_plans", [])

    if not alternative_plans:
        raise HTTPException(status_code=400, detail="没有可用的备选方案")

    if plan_index < 0 or plan_index >= len(alternative_plans):
        raise HTTPException(
            status_code=400,
            detail=f"方案索引越界: plan_index={plan_index}, 可用范围 0~{len(alternative_plans) - 1}",
        )

    new_route_plan = alternative_plans.pop(plan_index)

    old_route_plan = values.get("route_plan", {})
    alternative_plans.insert(len(alternative_plans), old_route_plan)

    profile = values.get("user_profile", {})
    poi_locations = values.get("poi_locations", {})

    meal_tags = step1_classify_meal_tags(new_route_plan)
    new_food_plan = step6_build_food_plan(new_route_plan, meal_tags, profile, poi_locations)
    new_itinerary = step7_build_itinerary(new_route_plan, new_food_plan)

    updates = {
        "route_plan": new_route_plan,
        "food_plan": new_food_plan,
        "itinerary": new_itinerary,
        "alternative_plans": alternative_plans,
        "planning_log": [
            f"整体方案替换为备选方案{plan_index + 1}，原方案已加入备选池",
        ],
    }

    compiled_graph.update_state(config, updates)

    updated_state = compiled_graph.get_state(config)
    return TravelState(**updated_state.values)


def _format_state_response(thread_id: str, result: dict, config: dict) -> dict:
    has_interrupt = "__interrupt__" in result

    state = compiled_graph.get_state(config)
    values = state.values

    response = {
        "thread_id": thread_id,
        "interrupted": has_interrupt,
    }

    if has_interrupt:
        interrupt_info = result["__interrupt__"][0].value
        response["interrupt_type"] = interrupt_info.get("type", "unknown")
        response["interrupt_data"] = interrupt_info
        response["user_profile"] = values.get("user_profile", {})
    else:
        response["user_profile"] = values.get("user_profile", {})
        response["route_plan"] = values.get("route_plan", {})
        response["food_plan"] = values.get("food_plan", {})
        response["itinerary"] = values.get("itinerary", {})
        response["alternative_plans_count"] = len(values.get("alternative_plans", []))
        response["planning_log"] = values.get("planning_log", [])
        response["travel_title"] = values.get("travel_title", "")

    return response
