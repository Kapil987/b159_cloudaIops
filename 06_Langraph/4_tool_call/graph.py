"""
Chapter 4: tool calls. The model asks, your code runs.

This is the code from 4_tool_call.ipynb. One difference: the model is passed into build_graph()
instead of being created at the top level.

    START -> chatbot -+-> tools -> END      (the model asked for a tool)
                      +-> END               (the model just answered)

Look closely at the end of this graph. Nothing leads from `tools` back to `chatbot`,
so once a tool has run, the graph stops. Chapter 5 fixes that with one extra edge.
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
        "RIL": 91.2
    }.get(symbol, 0.0)


tools = [get_stock_price]


def make_llm():
    """The chat model from the notebook. Needs GROQ_API_KEY."""
    from langchain.chat_models import init_chat_model
    return init_chat_model(MODEL)


def build_graph(llm):
    llm_with_tools = llm.bind_tools(tools)

    def chatbot(state: State):
        response = llm_with_tools.invoke(state["messages"])  # 1. call the LLM with the history
        return {"messages": [response]}                      # 2. return only the new message

    builder = StateGraph(State)

    builder.add_node(chatbot)
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "chatbot")
    builder.add_conditional_edges("chatbot", tools_condition)  # tool call -> "tools", otherwise END

    return builder.compile()


if __name__ == "__main__":
    # Quick test without the app:  uv run python 4_tool_call/graph.py   (needs GROQ_API_KEY)
    graph = build_graph(make_llm())
    state = graph.invoke({"messages": [{"role": "user", "content": "What is the price of AAPL stock right now?"}]})
    print(state["messages"][-1].content)
