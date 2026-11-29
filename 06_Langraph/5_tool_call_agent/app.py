"""
Chapter 5, visual: close the loop, and watch the agent call a tool, read the result and carry on.

Run from the 06_Langraph folder (needs GROQ_API_KEY in a .env file):
    uv run streamlit run 5_tool_call_agent/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import graph as chapter
from visual_common.trace import graph_size_control, show_graph, llm_or_stop, message_text, run_with_trace, show_message_steps, show_source

st.set_page_config(page_title="Chapter 5: A tool-calling agent", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 5: An agent that loops")
st.markdown("One extra edge sends the tool's result back to the model. Switch it off to see chapter 4 again. "
            "Notebook: `5_tool_call_agent.ipynb`")

llm = llm_or_stop(chapter)

QUESTIONS = {
    "A price (one tool call)": "What is the price of AAPL stock right now?",
    "A general question (no tool)": "Who invented theory of relativity? print person name only",
    "Two prices and some maths": "I'd like to buy 20 AMZN shares at today's price, plus 15 shares of MSFT. What's the combined total cost?",
}

controls, _ = st.columns([7, 3])
with controls:
    choice = st.selectbox("Start from a question from the notebook", list(QUESTIONS))
    question = st.text_area("Your question", value=QUESTIONS[choice], key=f"q-{choice}", height=80)
    loop = st.toggle("Close the loop (the edge from `tools` back to `chatbot`)", value=True)
    run = st.button("Run the graph", type="primary")

graph = chapter.build_graph(llm, loop=loop)

if run and question.strip():
    with st.spinner("Running..."):
        trace = run_with_trace(graph, {"messages": [{"role": "user", "content": question}]})
    st.session_state["last"] = {"trace": trace, "loop": loop}

last = st.session_state.get("last")
if last:
    trace = last["trace"]
    st.subheader("What happened")
    if trace["error"] is not None:
        st.error(f"`{type(trace['error']).__name__}: {trace['error']}`")
    else:
        nodes = [s["node"] for s in trace["steps"]]
        final = trace["final"]["messages"][-1]
        model_calls, tool_runs = nodes.count("chatbot"), nodes.count("tools")
        a, b, c = st.columns(3)
        a.metric("Times the model was called", model_calls)
        b.metric("Times the tools node ran", tool_runs)
        c.metric("Steps in all", len(nodes))

        left, right = st.columns([4, 6], gap="large")
        with left:
            # Draw the graph the run really used, so the loop edge is there only when it was on.
            run_graph = chapter.build_graph(llm, loop=last["loop"])
            show_graph(run_graph, trace["steps"])
            st.caption("Coloured boxes and arrows are the path taken. With the loop on, an arrow goes back from `tools` to `chatbot`.")
        with right:
            show_message_steps(trace["steps"])

        if final.type == "tool":
            st.warning(f"**Stopped on a tool result: `{message_text(final)}`.** With the loop off, the model never "
                       "sees what the tool returned. This is chapter 4's behaviour.")
        elif tool_runs:
            st.success(f"The model asked for tools **{tool_runs}** time{'s' if tool_runs != 1 else ''}, read the "
                       "results, and then wrote the final answer.")
        else:
            st.success("The model answered directly. No tool was needed, so the loop never started.")
        if not last["loop"] and tool_runs:
            st.info("Turn the loop on and run the same question again.")

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Run the third question with the loop **off**, then **on**. What comes back as the final message each time?\n"
        "- With the loop on, how many times was the model called for the two-price question? Why more than for one price?\n"
        "- Run the general question. The loop is there, but does it ever run?\n"
        "- A loop that never stops would be a problem. LangGraph ends a run that goes past a step limit "
        "(`recursion_limit` in the config) with a `GraphRecursionError`. Why is that a good safety net for agents?"
    )

st.info(
    "**What this agent forgets.** It can now call tools in a loop and write a real answer. "
    "But every run starts blank. Ask for a total, then say 'add it to the previous total', "
    "and it has no idea what you mean. Chapter 6 adds memory."
)
