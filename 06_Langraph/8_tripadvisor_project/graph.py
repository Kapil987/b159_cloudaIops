"""
Chapter 8: a trip planner. One router, up to three specialists running in parallel, one merged answer.

This is the graph from trip_planner.py, written the way the other chapters' graph.py files are, so the app
can use it. There are two differences, and nothing else:

  1. The model is passed into build_graph(llm) instead of being created when the file is imported.
  2. The three specialist nodes return ONLY their own result, for example {"hotel_result": ...}.
     trip_planner.py returns the whole state from every node. That works while one node runs at a time,
     but when hotel, restaurant and review run in parallel they would all write `question`, `route` and
     `city` in the same step, and LangGraph refuses with InvalidUpdateError ("Can receive only one value
     per step"). Returning only your own key is how parallel nodes avoid stepping on each other.

    START -> router -+-> hotel ------+
                     +-> restaurant -+-> final -> END
                     +-> review -----+

The new idea is in choose_routes(): returning a LIST of node names makes LangGraph run them all in the same
step, in parallel, with no threading code of our own.
"""
import os
from typing import TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph

load_dotenv()  # reads GROQ_API_KEY from a .env file

MODEL = os.getenv("LLM_MODEL", "groq:qwen/qwen3.8-27b")  # the model trip_planner.py uses


class TravelState(TypedDict):
    question: str
    route: list[str]
    city: str
    hotel_result: str
    restaurant_result: str
    review_result: str
    final_answer: str


HOTELS = {
    "paris": "Hotel Lumiere Rive Gauche -- boutique, 4-star, walkable to the Louvre.",
    "tokyo": "Shinjuku Skyline Inn -- modern, 3-star, right next to the station.",
    "goa": "Palm Grove Beach Resort -- 4-star, beachfront, good off-season rates.",
}
RESTAURANTS = {
    "paris": "Le Petit Bistro -- classic French, mid-range, reserve ahead on weekends.",
    "tokyo": "Ichiran Ramen Shinjuku -- solo-booth ramen, no reservation needed.",
    "goa": "Fisherman's Wharf -- seafood, beachside, best at sunset.",
}
REVIEWS = {
    "paris": "4.3/5 average -- travelers love the walkability, complain about summer crowds.",
    "tokyo": "4.6/5 average -- praised for cleanliness and transit access.",
    "goa": "4.1/5 average -- great beaches, mixed reviews on monsoon-season service.",
}


def _lookup(data: dict[str, str], city: str) -> str:
    return data.get(city.lower().strip(), f"No data on file for '{city}' -- try Paris, Tokyo, or Goa.")


def make_llm():
    """The chat model trip_planner.py uses. Needs GROQ_API_KEY."""
    from langchain.chat_models import init_chat_model
    return init_chat_model(MODEL)


def build_graph(llm):
    def route_node(state: TravelState) -> TravelState:
        """One LLM call does two jobs: pick which specialist(s) to run, AND
        pull out the city -- so the specialist nodes below can be plain,
        fast dictionary lookups with no LLM call of their own."""
        prompt = (
            "You are a travel-question router. Reply with EXACTLY two lines, nothing else.\n"
            "Line 1: a comma-separated list chosen from hotel, restaurant, review "
            "(use all three if it's a general trip-planning question).\n"
            "Line 2: just the city name mentioned in the question.\n\n"
            f"Question: {state['question']}"
        )
        lines = llm.invoke(prompt).content.strip().split("\n")
        categories = [c.strip().lower() for c in lines[0].split(",") if c.strip() in {"hotel", "restaurant", "review"}]
        city = lines[1].strip() if len(lines) > 1 else ""
        return {**state, "route": categories or ["hotel", "restaurant", "review"], "city": city}

    # The three specialists return only their own key (see difference 2 at the top of the file).
    def hotel_node(state: TravelState) -> dict:
        return {"hotel_result": _lookup(HOTELS, state["city"])}

    def restaurant_node(state: TravelState) -> dict:
        return {"restaurant_result": _lookup(RESTAURANTS, state["city"])}

    def review_node(state: TravelState) -> dict:
        return {"review_result": _lookup(REVIEWS, state["city"])}

    def final_node(state: TravelState) -> TravelState:
        parts = []
        if state.get("hotel_result"):
            parts.append(f"Hotel: {state['hotel_result']}")
        if state.get("restaurant_result"):
            parts.append(f"Restaurant: {state['restaurant_result']}")
        if state.get("review_result"):
            parts.append(f"Reviews: {state['review_result']}")
        return {**state, "final_answer": "\n".join(parts)}

    def choose_routes(state: TravelState) -> list[str]:
        # Returning a LIST of node names here is what triggers LangGraph's
        # native fan-out: all listed nodes run in the same superstep, in
        # parallel, with zero threading code of our own.
        return state["route"]

    builder = StateGraph(TravelState)
    builder.add_node("router", route_node)
    builder.add_node("hotel", hotel_node)
    builder.add_node("restaurant", restaurant_node)
    builder.add_node("review", review_node)
    builder.add_node("final", final_node)

    builder.add_edge(START, "router")
    builder.add_conditional_edges("router", choose_routes, ["hotel", "restaurant", "review"])
    builder.add_edge("hotel", "final")
    builder.add_edge("restaurant", "final")
    builder.add_edge("review", "final")
    builder.add_edge("final", END)

    return builder.compile()


if __name__ == "__main__":
    # Quick test without the app:  uv run python 8_tripadvisor_project/graph.py   (needs GROQ_API_KEY)
    graph = build_graph(make_llm())
    for question in ["What's a good hotel in Tokyo?",
                     "Plan my trip to Goa -- I need a hotel, a place to eat, and how good the reviews are."]:
        print(f"\nQ: {question}")
        print(graph.invoke({"question": question})["final_answer"])
