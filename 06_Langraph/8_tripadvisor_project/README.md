# TripAdvisor Trip Planner — Simplified

A much smaller version of the `24_tripadvisor_langgraph_poc` /
`25_tripadvisor_parallel_gui` projects elsewhere in this repo, built for
this course. Same core idea — route a travel question to one or more
specialist agents (hotel, restaurant, review), then merge their answers —
with everything that isn't the actual lesson stripped out.

## What's simpler here, and why

| Original project | This version | Why |
|---|---|---|
| Real TripAdvisor API key + Azure OpenAI (Foundry) | Groq only, canned place data (Paris/Tokyo/Goa) | One API key, matches the rest of this course, zero extra signup |
| Manual `ThreadPoolExecutor` to run 3 agents "in parallel" | LangGraph's own native fan-out (a conditional edge returning a *list* of node names) | No threading code to write or debug — LangGraph does this for you |
| Full FastAPI app + Server-Sent Events + Docker + static frontend | One plain Python script | The lesson is the *graph*, not the web app around it |
| 3 separate LLM calls (one per specialist agent) | 1 LLM call total (router picks the route AND extracts the city; specialists are plain dict lookups) | Fewer moving parts, faster, and it separates "the LLM decides" from "code executes" — same split you already saw in `4_tool_call.ipynb` |

## Setup

```bash
uv sync
```

Copy `.env.example` to `.env` and add your Groq key:
```env
GROQ_API_KEY=your_groq_key
```

## Run

```bash
uv run python trip_planner.py
```

You should see two example questions run — one that only needs the hotel
specialist, and one general "plan my trip" question that fans out to all
three specialists at once, then merges into a final combined answer.

## See it run: the visual app

```bash
uv run streamlit run 8_tripadvisor_project/app.py
```

Run this from the `06_Langraph` folder, not from this one. It uses that folder's environment, which has Streamlit, and needs `GROQ_API_KEY` in its `.env`. Without a key the app tells you so and stops.

What to watch for:

- **The router's decision.** Which specialists it chose and which city it found. Open "What the router was asked, and what it said" to see the exact prompt and the model's raw two-line reply.
- **The picture.** Run the one-specialist example, then the all-three one. Only the chosen branches light up.
- **Run order.** "Step 2: 3 nodes at the same time" is the whole idea of this chapter. The router returned a list of node names, and LangGraph ran them in one step. There is no threading code anywhere.
- **Model calls: 1.** The router is the only model call. The specialists are dictionary lookups, and `final` just joins their text.
- **A city with no data.** Ask about Rome and see what each specialist says.

The app uses [graph.py](graph.py), which is the graph from `trip_planner.py` with two changes:

1. The model is passed into `build_graph(llm)` instead of being created when the file is imported, so the app can show a clear message when your key is missing.
2. **The three specialist nodes return only their own result**, for example `{"hotel_result": ...}`. `trip_planner.py` returns the whole state from every node. With the LangGraph version in the `06_Langraph` folder (1.2.24), that stops the "all three" question with `InvalidUpdateError: At key 'question': Can receive only one value per step`, because three nodes running in parallel all write `question`, `route` and `city` in the same step. The one-specialist question still works. Returning only your own key is how parallel nodes avoid this. `trip_planner.py` itself has not been changed.

Try the failure yourself: in `graph.py`, make the three specialists return `{**state, ...}` and run the all-three question.

## Where this fits

This sits right after `7_HITL.py` — it's a chance to combine conditional
routing (`2_graph_with_condition.ipynb`), tool-style lookups
(`4_tool_call.ipynb`), and parallel fan-out (new here) into one small
project, before moving on to `07_Observability_Evaluation_Authentication`.
