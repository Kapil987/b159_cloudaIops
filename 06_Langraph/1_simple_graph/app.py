"""
Chapter 1, visual: walk through a graph one step at a time.

Run from the 06_Langraph folder (no API key needed):
    uv run streamlit run 1_simple_graph/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import graph as chapter
from visual_common.trace import graph_size_control, run_with_trace, show_graph, show_json, show_source, show_state_step

st.set_page_config(page_title="Chapter 1: A simple graph", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 1: A simple graph")
# st.caption() is small, grey text. st.markdown() is normal body text, one size up.
# For bigger still, use st.markdown("### ...") or st.subheader(...).
st.markdown("Priya's USD balance gets her bonus added, then is converted to INR. Move the slider to see the state "
            "at each moment of the run. Notebook: `1_simple_graph.ipynb`")

amount = st.number_input("Priya's balance before the bonus (USD)", min_value=0, max_value=10_000_000, value=42000, step=1000)

# graph.stream() underneath: we record each step of the run.
trace = run_with_trace(chapter.graph, {"amount_usd": amount})
steps, final = trace["steps"], trace["final"]

if trace["error"] is not None:
    st.error(f"The run stopped with `{type(trace['error']).__name__}: {trace['error']}`")
    st.stop()

st.metric("Priya's wire (INR)", f"{final['total_inr']:,.0f}")

st.markdown("**How this number is made**")
st.markdown(
    f"1. `calc_total_node` adds the year-end bonus: {amount:,} + {chapter.BONUS_USD:,} (the bonus) = **{final['total_usd']:,} USD**\n"
    f"2. `convert_to_inr_node` converts to rupees: {final['total_usd']:,} × {chapter.INR_PER_USD} (INR per USD) "
    f"= **{final['total_inr']:,} INR**")
st.caption("The bonus and the rate are fixed numbers written in graph.py (`BONUS_USD` and `INR_PER_USD`). "
           "Change them there and the result changes.")

st.subheader("Walk through the run")
stops = ["Input, before any node", *[f"After {s['node']}" for s in steps]]
stop = st.select_slider("Where in the run?", options=stops, value=stops[-1])
position = stops.index(stop)

picture, state_view = st.columns([5, 5], gap="large")
with picture:
    show_graph(chapter.graph, steps[:position], finished=position == len(steps))
    nxt = steps[position]["node"] if position < len(steps) else "END"
    st.caption(f"Coloured boxes are the steps done so far. Grey ones are still to come. Next up: **{nxt}**.")
with state_view:
    st.markdown("**The state at this moment**")
    show_json(trace["initial"] if position == 0 else steps[position - 1]["after"])
    st.caption("State is one dictionary. Each node reads it, fills in a field, and hands it on.")

st.subheader("What each node changed")
st.caption("Changed fields are in bold.")
for number, step in enumerate(steps, 1):
    show_state_step(number, step)

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Move the slider from the first stop to the last. Which field is filled in by which node?\n"
        "- In `graph.py`, change `BONUS_USD`. Which stop of the slider changes?\n"
        "- Swap the two middle edges so `convert_to_inr_node` runs first. What error do you get, and which field is missing?\n"
        "- Add a third node that adds a 2% fee. What do you need to change in the state, the nodes and the edges?"
    )

st.info(
    "**What this graph cannot do yet.** It is a straight line. Every run takes exactly the same path, "
    "whatever the data says. What if the next step should depend on the data, say INR for one person and EUR for another? "
    "Chapter 2 adds that choice."
)
