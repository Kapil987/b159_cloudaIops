"""
Chapter 6: memory. The agent remembers earlier turns, one conversation per thread_id.

This is the code from 6_memory.ipynb. One difference: the notebook builds the graph once
at module level. Here it sits inside build_graph(), so the app can build the SAME graph
twice, once with a checkpointer (memory) and once without, and show you the difference.

    START -> chatbot -+-> tools -> chatbot -> ...  (the loop from chapter 5)
                      +-> END

The only new idea is the last line of build_graph(): compile(checkpointer=...).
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
        "RIL": 87.6,
        "TSLA": 242.1
    }.get(symbol, 0.0)


tools = [get_stock_price]

# Two people, two conversations. The thread_id is what keeps them apart.
THREADS = {"Priya": "priya-portfolio", "Arjun": "arjun-watchlist"}


def make_llm():
    """The chat model from the notebook. Needs GROQ_API_KEY."""
    from langchain.chat_models import init_chat_model
    return init_chat_model(MODEL)


def build_graph(llm, checkpointer=None):
    """The chapter-5 agent loop. Pass a checkpointer (like MemorySaver()) to give it memory."""
    llm_with_tools = llm.bind_tools(tools)

    def chatbot(state: State):
        return {"messages": [llm_with_tools.invoke(state["messages"])]}

    builder = StateGraph(State)

    builder.add_node(chatbot)
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "chatbot")
    builder.add_conditional_edges("chatbot", tools_condition)
    builder.add_edge("tools", "chatbot")
    return builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    # Quick test without the app:  uv run python 6_memory/graph.py   (needs GROQ_API_KEY)
    from langgraph.checkpoint.memory import MemorySaver

    graph = build_graph(make_llm(), MemorySaver())
    config = {"configurable": {"thread_id": THREADS["Priya"]}}
    for text in ["I want to buy 20 AMZN stocks using current price. What will be the total cost?",
                 "Now add 10 RIL stocks to that total."]:
        state = graph.invoke({"messages": [{"role": "user", "content": text}]}, config=config)
        print(state["messages"][-1].content, "\n")
