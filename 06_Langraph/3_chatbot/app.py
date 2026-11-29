"""
Chapter 3, visual: a chatbot, and what the model is actually sent each time.

Run from the 06_Langraph folder (needs GROQ_API_KEY in a .env file):
    uv run streamlit run 3_chatbot/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from langgraph.graph.message import add_messages

import graph as chapter
from visual_common.trace import (
    describe_message, graph_size_control, show_graph, llm_or_stop, message_text, run_with_trace, show_message_steps, show_source)

st.set_page_config(page_title="Chapter 3: A chatbot", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 3: A chatbot")
st.markdown("A language model inside one node. Ask it things, and watch what it is sent each time. "
            "Notebook: `3_chatbot.ipynb`")

llm = llm_or_stop(chapter)
graph = chapter.build_graph(llm)


def start_over() -> None:
    st.session_state.update(shown=[], transcript=[], last=None, queued=None)


if "shown" not in st.session_state:
    start_over()

QUESTIONS = [
    "Who wrote the play 'Romeo and Juliet'? Print only the name",
    "What was my last question?",
    "What is the latest price of MSFT stock?",
]

with st.sidebar:
    carry = st.toggle(
        "Send the earlier messages along with each new question",
        value=False,
        help="Off: every question is sent alone, like a fresh graph.invoke(). "
             "On: the app keeps the conversation and sends it all each time, like the notebook's while-loop.")
    st.button("Start over", on_click=start_over)
    st.markdown("**Questions from the notebook**")
    for number, text in enumerate(QUESTIONS, 1):
        st.button(f"{number}. {text[:38]}…", key=f"q{number}", help=text,
                  on_click=lambda t=text: st.session_state.update(queued=t))

typed = st.chat_input("Ask the chatbot something")
question = typed or st.session_state.get("queued")
st.session_state["queued"] = None

if question:
    # The graph has no memory of its own. If "carry" is on, WE send the old messages again.
    sent = [*st.session_state["transcript"], {"role": "user", "content": question}] if carry else \
           [{"role": "user", "content": question}]
    with st.spinner("The model is thinking..."):
        trace = run_with_trace(graph, {"messages": sent})
    st.session_state["shown"].append({"role": "user", "text": question})
    if trace["error"] is not None:
        st.session_state["shown"].append({"role": "error", "text": f"{type(trace['error']).__name__}: {trace['error']}"})
    else:
        answer = trace["final"]["messages"][-1]
        st.session_state["shown"].append({"role": "assistant", "text": message_text(answer), "carried": carry})
        # The app keeps its own transcript. The graph does not. "Carry" decides whether we send it back.
        st.session_state["transcript"] = [*st.session_state["transcript"], {"role": "user", "content": question}, answer]
    st.session_state["last"] = {"trace": trace, "carried": carry}

# ---- the conversation ----
if not st.session_state["shown"]:
    st.info("Ask something, or use a question from the sidebar. Try the three in order, first with the switch off, "
            "then on.")
for item in st.session_state["shown"]:
    if item["role"] == "error":
        st.error(item["text"])
        continue
    with st.chat_message(item["role"]):
        st.markdown(item["text"])
        if item["role"] == "assistant":
            st.caption("the earlier messages were sent too" if item["carried"] else "this question was sent alone")

# ---- what happened ----
last = st.session_state.get("last")
if last and last["trace"]["error"] is None:
    trace = last["trace"]
    st.subheader("What the model was sent")
    sent_messages = trace["initial"]["messages"]
    st.markdown("\n".join(f"{i}. {describe_message(m)}" for i, m in enumerate(sent_messages, 1)))
    st.caption(f"{len(sent_messages)} message{'s' if len(sent_messages) != 1 else ''}. "
               "A model only knows what is in this list. It has no other memory of you.")

    new = trace["steps"][0]["update"]["messages"]
    kept = add_messages(sent_messages, new)
    left, right = st.columns([5, 5], gap="large")
    with left:
        st.markdown("**The `add_messages` reducer**")
        st.metric("Messages in the state afterwards", len(kept), help="The node returned only its new message. The reducer appended it.")
        st.metric("If the node's return replaced the list instead", len(new))
        st.caption("`Annotated[list, add_messages]` is what makes the node able to return just the new message.")
    with right:
        show_graph(graph, trace["steps"])
        show_message_steps(trace["steps"])

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- With the switch **off**, ask 1, then 2. Can it say what your last question was? Why not?\n"
        "- Turn the switch **on** and ask 1, then 2 again. What changed in **What the model was sent**?\n"
        "- Ask question 3 (an MSFT price). A real answer needs live data. What does the model do instead?\n"
        "- In `graph.py`, change `Annotated[list, add_messages]` to a plain `list` and ask two questions with the switch on. "
        "What does the state look like now?"
    )

st.info(
    "**What this chatbot cannot do.** It answers only from what the model already knows. It cannot look up "
    "today's price, and nothing in the graph lets it call a function. "
    "How do you give a node the power to ask your code for live data? Chapter 4 adds tools."
)
