from typing import TypedDict

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.graph import END, START, StateGraph

load_dotenv()
llm = init_chat_model("groq:qwen/qwen3.8-27b")

# ---------- State ----------
class TravelState(TypedDict):
    question: str
    route: list[str]
    city: str
    hotel_result: str
    restaurant_result: str
    review_result: str
    final_answer: str

# ---------- Fake data ----------
DATA = {
    "hotel": {
        "paris": "Hotel Lumiere -- boutique, 4-star, near the Louvre.",
        "tokyo": "Shinjuku Skyline Inn -- 3-star, next to the station.",
        "goa":   "Palm Grove Resort -- 4-star, beachfront.",
    },
    "restaurant": {
        "paris": "Le Petit Bistro -- classic French, reserve ahead.",
        "tokyo": "Ichiran Ramen -- solo-booth ramen.",
        "goa":   "Fisherman's Wharf -- seafood, best at sunset.",
    },
    "review": {
        "paris": "4.3/5 -- walkable, crowded in summer.",
        "tokyo": "4.6/5 -- clean, great transit.",
        "goa":   "4.1/5 -- great beaches, weak monsoon service.",
    },
}

def lookup(kind: str, city: str) -> str:
    return DATA[kind].get(city.lower().strip(), f"No data for '{city}'.")

# ---------- Nodes (each returns ONLY what it changes) ----------
def router_node(state: TravelState):
    prompt = (
        "Reply with exactly two lines.\n"
        "Line 1: comma-separated list from: hotel, restaurant, review "
        "(all three for general trip planning).\n"
        "Line 2: the city name.\n\n"
        f"Question: {state['question']}"
    )
    line1, line2 = llm.invoke(prompt).content.strip().split("\n")[:2]

    valid = {"hotel", "restaurant", "review"}
    route = [x.strip().lower() for x in line1.split(",") if x.strip().lower() in valid]

    return {"route": route or list(valid), "city": line2.strip()}

def hotel_node(state: TravelState):
    return {"hotel_result": lookup("hotel", state["city"])}

def restaurant_node(state: TravelState):
    return {"restaurant_result": lookup("restaurant", state["city"])}

def review_node(state: TravelState):
    return {"review_result": lookup("review", state["city"])}

def final_node(state: TravelState):
    parts = []
    if state.get("hotel_result"):
        parts.append("Hotel: " + state["hotel_result"])
    if state.get("restaurant_result"):
        parts.append("Restaurant: " + state["restaurant_result"])
    if state.get("review_result"):
        parts.append("Reviews: " + state["review_result"])
    return {"final_answer": "\n".join(parts)}

# ---------- Routing function ----------
def choose_routes(state: TravelState):
    return state["route"]          # list -> runs those nodes in parallel

# ---------- Graph ----------
builder = StateGraph(TravelState)
builder.add_node("router", router_node)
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

graph = builder.compile()

# ---------- Run ----------
if __name__ == "__main__":
    result = graph.invoke({"question": "Plan my trip to Goa: hotel, food, reviews"})
    print(result["final_answer"])