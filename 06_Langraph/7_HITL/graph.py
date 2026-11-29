"""
Chapter 7: human in the loop. The graph pauses and waits for a person to approve an action.

This is the code from 7_HITL.py. Two differences: the model and the memory (checkpointer) are passed
into build_graph(), and the console `input()` prompts at the bottom of the script are replaced by the
app's buttons. The graph itself is the same.

    START -> chatbot -+-> tools -> chatbot -> ...
                      +-> END

The new idea is inside the `buy_stocks` tool: `interrupt(...)`. It pauses the whole graph, saves its
state, and hands a question to the outside world. The graph stays paused until someone resumes it with
`Command(resume=answer)`. Whatever they send becomes the return value of `interrupt(...)`.

Two rules to remember:
  1. interrupt() needs a checkpointer and a thread_id, because the paused state has to be saved somewhere.
  2. When the graph resumes, the node that paused runs again FROM THE TOP. interrupt() then returns the
     answer instead of pausing. So anything before interrupt() must be safe to run twice.
"""
import os
from typing import Annotated

from dotenv import load_dotenv
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import interrupt
from typing_extensions import TypedDict

load_dotenv()  # reads GROQ_API_KEY from a .env file

MODEL = os.getenv("LLM_MODEL", "groq:qwen/qwen3.8-27b")  # the model the notebook uses


class State(TypedDict):
    messages: Annotated[list, add_messages]


@tool
def get_stock_price(symbol: str) -> float:
    '''Return the current price of a stock given the stock symbol'''
    return {"MSFT": 200.3, "AAPL": 100.4, "AMZN": 150.0, "RIL": 87.6}.get(symbol, 0.0)


@tool
def buy_stocks(symbol: str, quantity: int, total_price: float) -> str:
    '''Buy stocks given the stock symbol and quantity'''
    review = interrupt(  # <- the graph pauses here, until a person answers
        {
            "prompt": f"A trade order for {quantity} shares of {symbol} totaling ${total_price:.2f} is awaiting your sign-off. Confirm as-is, cancel it, or edit the quantity/price?",
            "symbol": symbol,
            "quantity": quantity,
            "total_price": total_price,
        }
    )

    action = review.get("action")
    if action == "confirm":
        return f"You bought {quantity} shares of {symbol} for a total price of {total_price}"
    elif action == "edit":
        revised_quantity = review.get("quantity", quantity)
        revised_price = review.get("total_price", total_price)
        return f"You bought {revised_quantity} shares of {symbol} for a total price of {revised_price}"
    else:
        return "Trade order cancelled."


tools = [get_stock_price, buy_stocks]

THREAD_ID = "buy_thread"  # the notebook's thread id


def make_llm():
    """The chat model from the notebook. Needs GROQ_API_KEY."""
    from langchain.chat_models import init_chat_model
    return init_chat_model(MODEL)


def build_graph(llm, checkpointer):
    llm_with_tools = llm.bind_tools(tools)

    def chatbot_node(state: State):
        msg = llm_with_tools.invoke(state["messages"])
        return {"messages": [msg]}

    builder = StateGraph(State)
    builder.add_node("chatbot", chatbot_node)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "chatbot")
    builder.add_conditional_edges("chatbot", tools_condition)
    builder.add_edge("tools", "chatbot")
    builder.add_edge("chatbot", END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    # Quick test in the console:  uv run python 7_HITL/graph.py   (needs GROQ_API_KEY)
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.types import Command

    graph = build_graph(make_llm(), MemorySaver())
    config = {"configurable": {"thread_id": THREAD_ID}}
    state = graph.invoke({"messages": [{"role": "user", "content": "Buy 10 MSFT stocks at current price."}]}, config=config)
    print(state.get("__interrupt__"))
    choice = input("Confirm, cancel, or edit this order? (confirm/cancel/edit): ").strip().lower()
    state = graph.invoke(Command(resume={"action": choice if choice in ("confirm", "edit") else "cancel"}), config=config)
    print(state["messages"][-1].content)
