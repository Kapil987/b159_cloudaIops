"""
Chapter 3: a chatbot. A language model inside a graph node.

This is the code from 3_chatbot.ipynb. One difference: the notebook creates the model at the top
level. Here it is passed into build_graph(), so the app can create it once and show a clear
message if your Groq key is missing.

    START -> chatbot_node -> END

The new ideas: the state is a list of messages, and `add_messages` (a "reducer") tells
LangGraph to APPEND a node's new message instead of replacing the list.
"""
import os
from typing import Annotated

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

load_dotenv()  # reads GROQ_API_KEY from a .env file

MODEL = os.getenv("LLM_MODEL", "groq:qwen/qwen3.8-27b")  # the model the notebook uses


class State(TypedDict):
    messages: Annotated[list, add_messages]


def make_llm():
    """The chat model from the notebook. Needs GROQ_API_KEY."""
    from langchain.chat_models import init_chat_model
    return init_chat_model(MODEL)


def build_graph(llm):
    def chatbot(state: State) -> State:
        response = llm.invoke(state["messages"])  # 1. call the LLM with the history
        return {"messages": [response]}           # 2. return only the new message

    builder = StateGraph(State)
    builder.add_node("chatbot_node", chatbot)

    builder.add_edge(START, "chatbot_node")
    builder.add_edge("chatbot_node", END)

    return builder.compile()


if __name__ == "__main__":
    # Quick test without the app:  uv run python 3_chatbot/graph.py   (needs GROQ_API_KEY)
    graph = build_graph(make_llm())
    message = {"role": "user", "content": "Who wrote the play 'Romeo and Juliet'? Print only the name"}
    print(graph.invoke({"messages": [message]})["messages"][-1].content)
