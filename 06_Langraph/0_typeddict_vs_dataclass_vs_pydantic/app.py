"""
Chapter 0, visual: give the same data to TypedDict, dataclass and Pydantic, and see who notices.

Run from the 06_Langraph folder (no API key needed):
    uv run streamlit run 0_typeddict_vs_dataclass_vs_pydantic/app.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import shapes
from visual_common.trace import improve_contrast, show_json, show_source

st.set_page_config(page_title="Chapter 0: Data shapes", layout="wide")
improve_contrast()  # darker code colours and captions in the light theme

st.title("Chapter 0: Three ways to shape data")
st.markdown("A graph passes data from step to step. Before building one, see what each way of describing that data "
            "actually does when the data is wrong. Notebook: `0_typeddict_vs_dataclass_vs_pydantic.ipynb`")


def load_preset() -> None:
    st.session_state["data"] = json.dumps(shapes.PRESETS[st.session_state["preset"]], indent=2)


if "data" not in st.session_state:
    st.session_state["data"] = json.dumps(next(iter(shapes.PRESETS.values())), indent=2)

left, right = st.columns([4, 6], gap="large")
with left:
    st.subheader("The data")
    st.selectbox("Start from an example", list(shapes.PRESETS), key="preset", on_change=load_preset)
    st.text_area("Edit it if you like (JSON)", key="data", height=210)
with right:
    st.subheader("What to look for")
    st.markdown(
        "The same data goes into all three shapes below. The hint on every field says `float`.\n\n"
        "- Which shape **notices** when the data does not fit?\n"
        "- Which one **accepts** it and says nothing?\n"
        "- Which one **changes** the data on the way in?")

try:
    data = json.loads(st.session_state["data"])
    if not isinstance(data, dict):
        raise ValueError("The data must be a JSON object, like {\"amount_usd\": 100}")
except ValueError as exc:
    st.error(f"That is not valid JSON data: {exc}")
    st.stop()

results = shapes.build_all(data)

st.subheader("What each one did")
columns = st.columns(3, gap="medium")
for column, (name, outcome) in zip(columns, results.items()):
    silent = shapes.silent_problems(data, name) if outcome["ok"] and not outcome["checks"] else []
    with column, st.container(border=True):
        st.markdown(f"#### {name}")
        st.caption("Checks values at run time: **" + ("yes" if outcome["checks"] else "no") + "**")
        if not outcome["ok"]:
            st.error("Rejected")
            for message in outcome["errors"]:
                st.markdown(f"- {message}")
        elif silent:
            st.warning("Accepted, without a word")
            st.markdown("But:\n" + "\n".join(f"- {problem}" for problem in silent))
            st.code(str(outcome["value"]), language="python", wrap_lines=True)
        else:
            st.success("Accepted")
            st.code(str(outcome["value"]), language="python", wrap_lines=True)
            if name == "Pydantic" and outcome["value"] != data:
                st.caption("Pydantic can change what it accepts: numbers written as text become numbers, "
                           "and fields it does not know are dropped.")

st.subheader("Side by side")
st.markdown(
    "| | `TypedDict` | `dataclass` | Pydantic `BaseModel` |\n"
    "|---|---|---|---|\n"
    "| Runtime validation | No | No | Yes, raises on bad data |\n"
    "| Generates a JSON schema | No | No | Yes, automatically |\n"
    "| Cost per use | Cheapest (a plain dict) | Cheap (a plain object) | Slower (validates every time) |\n"
    "| Crosses a trust boundary? | No, internal only | No, internal only | Yes, that is the point |"
)

st.subheader("Which one do I use?")
ADVICE = {
    "Inside my own graph, passed between nodes":
        "**TypedDict.** `StateGraph(YourState)` expects it, and nodes run many times per call, "
        "so you want zero checking cost on every call. This is what the next chapters use.",
    "Inside my program only: my own bookkeeping":
        "**dataclass.** A real object with defaults and a readable printout, with no checking cost "
        "and no need for a wire format.",
    "Outside: a user's request, a model's tool call, another service":
        "**Pydantic.** You do not trust this data yet, so check it, and get the JSON schema "
        "(FastAPI docs, an MCP tool's input description) for free.",
}
where = st.radio("Where does this data come from?", list(ADVICE))
st.info(ADVICE[where])

with st.expander("Pydantic's free bonus: a JSON schema"):
    show_json(shapes.PortfolioRequest.model_json_schema())
    st.caption("This is what FastAPI uses for its API docs, and what a tool description tells a language model.")

show_source(shapes, "The code behind this chapter")

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Pick **Wrong type**. Which shape noticed? Which one let `\"not a number\"` through?\n"
        "- Pick **A number written as text**. Pydantic accepts `\"6200\"` and hands back `6200.0`. Is that helpful or risky?\n"
        "- Pick **A field is missing**. Who complains, and does TypedDict?\n"
        "- Pick **An extra field**. Compare what each does with `colour`."
    )

st.info(
    "**Where this leaves you.** LangGraph's state is a `TypedDict`: fast, and unchecked. "
    "Now that you know what state is, how do you run steps over it, one after another? "
    "Chapter 1 builds the first graph."
)
