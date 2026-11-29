"""
Chapter 4, visual: the model asks for a tool, your code runs it, and the graph stops.

Run from the 06_Langraph folder (needs GROQ_API_KEY in a .env file):
    uv run streamlit run 4_tool_call/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import graph as chapter
from visual_common.trace import (
    graph_size_control, show_graph, llm_or_stop, message_text, run_with_trace, show_json, show_message_steps, show_source, tool_spec)

st.set_page_config(page_title="Chapter 4: Tool calls", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 4: Tool calls")
st.markdown("The model cannot look up a price. It can only ask your code to. Watch who does what. "
            "Notebook: `4_tool_call.ipynb`")

llm = llm_or_stop(chapter)
graph = chapter.build_graph(llm)

QUESTIONS = {
    "A price (needs a tool)": "What is the price of AAPL stock right now?",
    "A general question (no tool)": "Who invented theory of relativity? print person name only",
    "Two prices and some maths": "I want to buy 20 AMZN stocks using current price. Then 15 MSFT. What will be the total cost?",
}

top, _ = st.columns([7, 3])
with top:
    choice = st.selectbox("Start from a question from the notebook", list(QUESTIONS))
    question = st.text_area("Your question", value=QUESTIONS[choice], key=f"q-{choice}", height=80)
    run = st.button("Run the graph", type="primary")

if run and question.strip():
    with st.spinner("Running..."):
        st.session_state["last"] = {"question": question, "trace": run_with_trace(graph, {"messages": [{"role": "user", "content": question}]})}

last = st.session_state.get("last")
if last:
    trace = last["trace"]
    st.subheader("What happened")
    if trace["error"] is not None:
        st.error(f"`{type(trace['error']).__name__}: {trace['error']}`")
    else:
        final = trace["final"]["messages"][-1]
        tool_results = [m for m in trace["final"]["messages"] if m.type == "tool"]
        left, right = st.columns([4, 6], gap="large")
        with left:
            show_graph(graph, trace["steps"])
            st.caption("Coloured boxes and arrows are the path taken. Notice there is no arrow from `tools` back to `chatbot`.")
        with right:
            show_message_steps(trace["steps"])

        if final.type == "tool":
            st.warning(
                f"**The graph stopped on a tool result.** The last message is the raw output of your function, "
                f"`{message_text(final)}`. It is not an answer the model wrote. The model never saw the result, "
                "because nothing sends it back to `chatbot`.")
            if len(tool_results) > 1:
                st.markdown(f"The question needed **{len(tool_results)}** tool calls. "
                            f"You get all the results in the list above, but only the last one comes back as the 'answer'.")
        else:
            st.success("The model answered directly, so no tool was needed.")

st.subheader("What the model is told about your tool")
spec = tool_spec(chapter.get_stock_price)
st.markdown("The model never sees your Python. It sees a name, a description and the inputs, all taken from your "
            "function's name, its docstring and its type hints.")
show_json(spec)

st.subheader("Your tool is just a function")
st.caption("When the model asks for `get_stock_price`, `ToolNode` calls it like this. No language model involved.")
symbol = st.selectbox("Symbol", ["AAPL", "MSFT", "AMZN", "RIL", "TSLA"])
st.code(f'get_stock_price.invoke({{"symbol": "{symbol}"}})   # -> {chapter.get_stock_price.invoke({"symbol": symbol})}',
        language="python")
st.caption("TSLA is not in the table, so the function returns 0.0. The model would have to notice that.")

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Run all three questions. In which one does the model call no tool? How can you tell from the steps?\n"
        "- Run the third question. How many tool calls did the model ask for in one go? What does the graph hand back?\n"
        "- Change the docstring in `graph.py` to something misleading and run the price question. "
        "Does the model still pick the tool, and what does that tell you about who writes the description?"
    )

st.info(
    "**The limit.** After a tool runs, the graph ends, so the person gets a bare number. "
    "What single edge would send the result back to the model, so it can write a real answer, "
    "or call another tool first? That is Chapter 5."
)
