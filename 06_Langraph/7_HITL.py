

import os

from dotenv import load_dotenv

load_dotenv()
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

from typing import Annotated

from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt
from typing_extensions import TypedDict


class State(TypedDict):
    messages: Annotated[list, add_messages]

@tool
def get_stock_price(symbol: str) -> float:
    '''Return the current price of a stock given the stock symbol'''
    return {"MSFT": 200.3, "AAPL": 100.4, "AMZN": 150.0, "RIL": 87.6}.get(symbol, 0.0)

@tool
def buy_stocks(symbol: str, quantity: int, total_price: float) -> str:
    '''Buy stocks given the stock symbol and quantity'''
    # ← re-execution or resume starts from here 
    review = interrupt(
        {
            "prompt": f"A trade order for {quantity} shares of {symbol} totaling ${total_price:.2f} is awaiting your sign-off. Confirm, cancel, or edit the quantity?",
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
        unit_price = total_price / quantity
        revised_price = round(unit_price * revised_quantity, 2)
        return f"You bought {revised_quantity} shares of {symbol} for a total price of {revised_price}"
    else:
        return "Trade order cancelled."


tools = [get_stock_price, buy_stocks]

llm = init_chat_model("groq:qwen/qwen3.8-27b",temperature=0)
# What bind_tools really does ?
# It sends each tool's name, description, and argument schema along with your prompt. The model uses that menu to produce a structured request like:
# AIMessage(content="", tool_calls=[{"name": "get_stock_price", "args": {"symbol": "MSFT"}, "id": "call_1"}])
# The LLM is stateless, so every invoke call re-sends the full tool schemas along with the messages.
llm_with_tools = llm.bind_tools(tools)

def chatbot_node(state: State):
    msg = llm_with_tools.invoke(state["messages"])
    return {"messages": [msg]}

memory = MemorySaver()
builder = StateGraph(State)
builder.add_node("chatbot", chatbot_node)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "chatbot")
# tools_condition is a routing function. It inspects the last message in state["messages"] and returns a string (a node name):

# "tools" if the last AIMessage has non-empty tool_calls
# END (i.e. "__end__") otherwise
# Example 1: returns "tools"
# python
# AIMessage(
#     content="",
#     tool_calls=[{"name": "get_stock_price", "args": {"symbol": "MSFT"}, "id": "call_1"}]
# )

builder.add_conditional_edges("chatbot", tools_condition)
builder.add_edge("tools", "chatbot")
builder.add_edge("chatbot", END)
graph = builder.compile(checkpointer=memory)

config = {"configurable": {"thread_id": "buy_thread"}}

# Step 1: user asks price
state = graph.invoke({"messages":[{"role":"user","content":"What is the current price of 10 MSFT stocks?"}]}, config=config)
print(state["messages"][-1].content)

# Step 2: user asks to buy
state = graph.invoke({"messages":[{"role":"user","content":"Buy 10 MSFT stocks at current price."}]}, config=config)
print(state.get("__interrupt__"))

## Printing interrupt response
interrupts = state.get("__interrupt__")
if interrupts:
    payload = interrupts[0].value
    print(f"\n interrupt --> {payload}\n")            # full dict
    # print("the prompt from payload -->",payload["prompt"],"\n")  # just the prompt text
else:
    print("No interrupt triggered")
    print(state["messages"][-1].content)


choice = input("Confirm, cancel, or edit this order? (confirm/cancel/edit): ").strip().lower()
if choice == "edit":
    new_quantity = int(input("New quantity: "))
    resume_payload = {"action": "edit", "quantity": new_quantity}  # no price input
elif choice == "confirm":
    resume_payload = {"action": "confirm"}
else:
    resume_payload = {"action": "cancel"}

# When resuming, the buy_stocks function re-runs from the start. The first time, interrupt() pauses; the second time, it returns your answer instead
state = graph.invoke(Command(resume=resume_payload), config=config) # resume from interrupt
print(state["messages"][-1].content)

# --- 🤔 Before you move on ---
# This script pauses one agent's graph for human approval, but it only runs
# locally in a single process: no real authentication, no persistent audit
# trail, and no way for a second person to review it remotely. How would you
# expose this same approve/edit/reject flow behind a real API, with proper
# auth and full observability? That's exactly what
# 07_Observability_Evaluation_Authentication builds toward next.

