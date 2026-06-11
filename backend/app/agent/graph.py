from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.agent.nodes.food import recommend_food
from app.agent.nodes.profile import ask_missing, collect_preferences, extract_profile
from app.agent.nodes.route import generate_routes
from app.agent.nodes.search import search_guides
from app.agent.state import REQUIRED_FIELDS, TravelState


def check_missing_fields(state: TravelState) -> str:
    profile = state.user_profile
    for field in REQUIRED_FIELDS:
        if not profile.get(field):
            return "ask_missing"
    return "collect_preferences"


def build_graph() -> StateGraph:
    graph = StateGraph(TravelState)

    graph.add_node("extract_profile", extract_profile)
    graph.add_node("ask_missing", ask_missing)
    graph.add_node("collect_preferences", collect_preferences)
    graph.add_node("search_guides", search_guides)
    graph.add_node("generate_routes", generate_routes)
    graph.add_node("recommend_food", recommend_food)

    graph.set_entry_point("extract_profile")

    graph.add_conditional_edges("extract_profile", check_missing_fields)
    graph.add_edge("ask_missing", "extract_profile")
    graph.add_edge("collect_preferences", "search_guides")
    graph.add_edge("search_guides", "generate_routes")
    graph.add_edge("generate_routes", "recommend_food")
    graph.add_edge("recommend_food", END)

    return graph


checkpointer = MemorySaver()
compiled_graph = build_graph().compile(checkpointer=checkpointer)
