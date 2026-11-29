"""
Chapter 5: a tool-calling agent. One extra edge turns a straight line into a loop.

This is the code from 5_tool_call_agent.ipynb. Two differences: the model is passed into
build_graph(), and there is a `loop` switch so the app can show the chapter-4 behaviour next to
this one. With loop=True (the default) this is exactly the notebook's graph.

    START -> chatbot -+-> tools -> chatbot -> ...   (loop until the model stops asking for tools)
                      +-> END
"""
import os
from typing import Annotated

from dotenv import load_dotenv
from langchain_core.tools import tool
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from typing_extensions import TypedDict

load_dotenv()  # reads GROQ_API_KEY from a .env file

MODEL = os.getenv("LLM_MODEL", "groq:qwen/qwen3.8-27b")  # the model the notebook uses


class State(TypedDict):
    # `messages` holds the running conversation as a list. Because it's
    # annotated with `add_messages`, updates to this field are merged by
    # appending the new message(s) onto the existing list rather than
    # replacing the whole list outright.
    messages: Annotated[list, add_messages]


@tool
def get_stock_price(symbol: str) -> float:
    '''Return the current price of a stock given the stock symbol
    :param symbol: stock symbol
    :return: current price of the stock
    '''
    return {
        "MSFT": 200.3,
        "AAPL": 100.4,
        "AMZN": 150.0,
        "RIL": 87.6
    }.get(symbol, 0.0)


tools = [get_stock_price]


def make_llm():
    """The chat model from the notebook. Needs GROQ_API_KEY."""
    from langchain.chat_models import init_chat_model
    return init_chat_model(MODEL)


def build_graph(llm, loop: bool = True):
    llm_with_tools = llm.bind_tools(tools)

    def chatbot(state: State):
        response = llm_with_tools.invoke(state["messages"])  # 1. call the LLM with the history
        return {"messages": [response]}                      # 2. return only the new message

    builder = StateGraph(State)

    builder.add_node(chatbot)
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "chatbot")
    builder.add_conditional_edges("chatbot", tools_condition)
    if loop:
        builder.add_edge("tools", "chatbot")  # <- the one new line in this chapter
    return builder.compile()


if __name__ == "__main__":
    # Quick test without the app:  uv run python 5_tool_call_agent/graph.py   (needs GROQ_API_KEY)
    graph = build_graph(make_llm())
    msg = "I'd like to buy 20 AMZN shares at today's price, plus 15 shares of MSFT. What's the combined total cost?"
    print(graph.invoke({"messages": [{"role": "user", "content": msg}]})["messages"][-1].content)
