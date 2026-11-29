"""
Chapter 2, visual: change Priya's payout currency and watch the graph pick a branch.

Run from the 06_Langraph folder:
    uv run streamlit run 2_graph_with_condition/app.py
"""
import sys
from pathlib import Path

# Streamlit puts THIS folder on the import path (so `import graph` finds graph.py here).
# We add the folder above it, so `visual_common` can be found too.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import graph as chapter
from visual_common.trace import graph_size_control, show_graph, run_with_trace, show_source, show_state_step

st.set_page_config(page_title="Chapter 2: A graph that chooses", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 2: A graph that chooses a path")
# st.caption() is small, grey text. st.markdown() is normal body text, one size up and full colour.
# For bigger still, use st.markdown("### ...") or st.subheader(...).
st.markdown("Priya wants her payout in INR or EUR. Change her choice and see which branch runs. "
            "Notebook: `2_graph_with_condition.ipynb`")

controls, picture = st.columns([5, 6], gap="large")

with controls:
    st.subheader("Priya's payout")
    amount = st.number_input("Her balance before the bonus (USD)", min_value=0, max_value=1_000_000, value=42000, step=1000)
    currency = st.radio(
        "Pay out in",
        ["INR", "EUR", "GBP"],
        horizontal=True,
        format_func=lambda c: "GBP (not supported, try it)" if c == "GBP" else c,
    )

# Run the graph. run_with_trace() is graph.stream() with the steps recorded.
trace = run_with_trace(chapter.graph, {"amount_usd": amount, "target_currency": currency})
steps, error = trace["steps"], trace["error"]

with controls:
    if error is None:
        final = trace["final"]
        st.metric(f"Priya receives ({currency})", f"{final['total']:,.2f}")

        rate = {"INR": chapter.INR_PER_USD, "EUR": chapter.EUR_PER_USD}[currency]
        st.markdown("**How this number is made**")
        st.markdown(
            f"1. `calc_total_node` adds the year-end bonus: {amount:,} + {chapter.BONUS_USD:,} (the bonus) = **{final['total_usd']:,} USD**\n"
            f"2. `convert_to_{currency.lower()}_node` converts: {final['total_usd']:,} × {rate} ({currency} per USD) "
            f"= **{final['total']:,.2f} {currency}**")
        st.caption("The bonus and the rates are fixed numbers written in graph.py. The bonus and the INR rate are the "
                   "same as in chapter 1, so the same balance gives the same rupee amount in both chapters.")

        route = chapter.choose_conversion(steps[0]["after"])
        st.info(
            f"After `calc_total_node`, LangGraph called `choose_conversion(state)`. "
            f"It returned **'{route}'**, and the routing table sends '{route}' to `{chapter.ROUTES[route]}`."
        )
    else:
        st.error(f"The run stopped with `{type(error).__name__}: {error}`")
        st.markdown(
            f"`calc_total_node` ran fine. Then `choose_conversion` returned **'{currency}'**, "
            f"and the routing table only knows {', '.join(repr(k) for k in chapter.ROUTES)}. "
            "`Literal[\"INR\", \"EUR\"]` in the state is a hint for your editor. "
            "Python did not check it while running (that was chapter 0)."
        )

with picture:
    st.subheader("The path this run took")
    show_graph(chapter.graph, steps, finished=error is None)
    st.caption("Coloured boxes and arrows are the path taken. Grey ones did not run. Dashed lines are a choice: the routing function picks one.")

st.subheader("Step by step")
st.caption("What each node changed in the state. Changed fields are in bold.")
if steps:
    for number, step in enumerate(steps, 1):
        show_state_step(number, step)
else:
    st.write("No node ran.")

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Switch between INR and EUR. Which node goes grey?\n"
        "- Pick GBP. How far did the graph get, and where did it fail?\n"
        "- In `graph.py`, add `\"GBP\": \"convert_to_gbp_node\"` to `ROUTES` and write that node. "
        "What else has to change?"
    )

st.info(
    "**What this graph cannot do yet.** Every node is a plain Python function, so the same input "
    "always gives the same output. What if a node had to *think* and reply in natural language? "
    "Chapter 3 puts a language model inside a node."
)
