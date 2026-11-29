"""
Chapter 8, visual: a router picks the specialists, they run in parallel, and one step merges their answers.

Run from the 06_Langraph folder (needs GROQ_API_KEY in a .env file):
    uv run streamlit run 8_tripadvisor_project/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import graph as chapter
from visual_common.trace import (
    graph_size_control, group_supersteps, llm_or_stop, message_text, run_with_trace, show_graph, show_source)

st.set_page_config(page_title="Chapter 8: Trip planner", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 8: A trip planner with parallel specialists")
st.markdown("A router reads the question and picks which specialists to call. They run at the same time, "
            "and a final step merges what they found. Project: `trip_planner.py`")

llm = llm_or_stop(chapter)

SPECIALISTS = {"hotel": "Hotel", "restaurant": "Restaurant", "review": "Reviews"}


class RecordingLLM:
    """Wraps the model and remembers what the router sent and what came back, so the page can show it.
    The graph does not know the difference: it still just calls llm.invoke(prompt)."""

    def __init__(self, model):
        self.model = model
        self.calls: list[dict] = []

    def invoke(self, prompt, *args, **kwargs):
        reply = self.model.invoke(prompt, *args, **kwargs)
        self.calls.append({"prompt": prompt, "reply": message_text(reply)})
        return reply


recorder = RecordingLLM(llm)
graph = chapter.build_graph(recorder)

QUESTIONS = {
    "One specialist: a hotel": "What's a good hotel in Tokyo?",
    "Two specialists": "Where can I eat in Paris, and how good are the reviews?",
    "All three: plan a trip": "Plan my trip to Goa -- I need a hotel, a place to eat, and how good the reviews are.",
    "A city with no data": "What's a good hotel in Rome?",
}

top, _ = st.columns([7, 3])
with top:
    choice = st.selectbox("Start from an example", list(QUESTIONS))
    question = st.text_area("Your question", value=QUESTIONS[choice], key=f"q-{choice}", height=80)
    run = st.button("Run the graph", type="primary")

if run and question.strip():
    with st.spinner("Running..."):
        trace = run_with_trace(graph, {"question": question})
    st.session_state["last"] = {"question": question, "trace": trace, "model_calls": list(recorder.calls)}

last = st.session_state.get("last")
if last:
    trace, steps = last["trace"], last["trace"]["steps"]
    final = trace["final"]
    st.subheader("What happened")
    if trace["error"] is not None:
        st.error(f"`{type(trace['error']).__name__}: {trace['error']}`")
        st.stop()

    groups = group_supersteps(steps)
    ran = [s["node"] for s in steps if s["node"] in SPECIALISTS]
    a, b, c = st.columns(3)
    a.metric("Model calls", len(last["model_calls"]), help="Only the router uses the model. The specialists are plain lookups.")
    b.metric("Specialists run", len(ran))
    c.metric("Steps", len(groups), help="LangGraph runs all the nodes of one step together.")

    # ---- 1. the router ----
    st.markdown("#### 1. The router decides")
    st.markdown(f"Specialists chosen: **{', '.join(final.get('route', [])) or 'none'}**. "
                f"City found: **{final.get('city') or '(none)'}**.")
    with st.expander("What the router was asked, and what it said"):
        for call in last["model_calls"]:
            st.markdown("**Asked**")
            st.code(call["prompt"], language="text", wrap_lines=True)
            st.markdown("**Answered**")
            st.code(call["reply"], language="text", wrap_lines=True)
        st.caption("The code reads line 1 as the list of specialists and line 2 as the city. "
                   "If the model answers in some other shape, it falls back to calling all three.")

    # ---- 2. the path, and the run order ----
    st.markdown("#### 2. The specialists run in parallel")
    picture, order = st.columns([5, 5], gap="large")
    with picture:
        show_graph(graph, steps)
        st.caption("Coloured boxes and arrows are the path taken. Grey ones did not run.")
    with order:
        st.markdown("**Run order**")
        for number, group in enumerate(groups, 1):
            with st.container(border=True):
                if len(group) > 1:
                    st.markdown(f"**Step {number}: {len(group)} nodes at the same time**")
                else:
                    st.markdown(f"**Step {number}**")
                for column, step in zip(st.columns(len(group)), group):
                    before = step["before"]
                    added = {k: v for k, v in step["update"].items() if k not in before or before[k] != v}
                    with column:
                        st.markdown(f"`{step['node']}`")
                        for key, value in added.items():
                            text = ", ".join(value) if isinstance(value, list) else str(value)
                            st.caption(f"{key}: {text}")
        if len(ran) > 1:
            st.success(f"{', '.join(ran)} all ran in step 2, in parallel. There is no threading code in the project: "
                       "the router returned a list of node names, and LangGraph did the rest.")

    # ---- 3. what each specialist found ----
    st.markdown("#### 3. What each specialist found")
    for column, (key, label) in zip(st.columns(3, gap="medium"), SPECIALISTS.items()):
        with column, st.container(border=True):
            st.markdown(f"**{label}**")
            result = final.get(f"{key}_result")
            if result:
                st.markdown(result)
            else:
                st.caption("Not called for this question.")

    # ---- 4. the merged answer ----
    st.markdown("#### 4. The final answer")
    with st.container(border=True):
        st.markdown(final.get("final_answer", "").replace("\n", "  \n") or "(nothing to show)")
    st.caption("`final` only joins the specialists' results into one text. It does not call the model.")

with st.expander("Where the specialists get their answers"):
    st.markdown("Each specialist is a dictionary lookup on the city the router found. There is no model behind them.")
    st.table([{"city": city.title(), "hotel": chapter.HOTELS[city], "restaurant": chapter.RESTAURANTS[city],
               "reviews": chapter.REVIEWS[city]} for city in chapter.HOTELS])

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Run the one-specialist example, then the all-three one. Which branches of the picture light up each time?\n"
        "- In **Run order**, which step has three nodes? What does that mean for how they ran?\n"
        "- Ask about Rome. What do the specialists say, and why?\n"
        "- In `graph.py`, make `hotel_node`, `restaurant_node` and `review_node` return `{**state, ...}` like "
        "`trip_planner.py` does, then run the all-three question. What error do you get, and why?\n"
        "- What would you gain or lose if each specialist made its own model call instead of a dictionary lookup?"
    )

st.info(
    "**What this does not do.** The specialists read three tiny dictionaries. A real assistant has to read live "
    "data: documents, databases, and a different client's data for every user, without mixing them up. "
    "That is Chapter 9, the law firm contract assistant: documents, a database, a router and a web app."
)
