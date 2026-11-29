"""
Chapter 1: a simple, straight-line graph.

This is the code from 1_simple_graph.ipynb. The only change: the rate 92, which the notebook writes
inside convert_to_inr, is given a name (INR_PER_USD) so the app can show it.

Priya's brokerage account holds a USD balance. Before it is wired to her Indian bank
account, two fixed steps run in order: add her year-end bonus, then convert to INR.
Every run takes the same path.

    START -> calc_total_node -> convert_to_inr_node -> END
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class PortfolioState(TypedDict):
    amount_usd: float
    total_usd: float
    total_inr: float


BONUS_USD = 500  # fixed year-end bonus
INR_PER_USD = 92  # approximate INR/USD rate


def calc_total(state: PortfolioState) -> PortfolioState:
    state['total_usd'] = state['amount_usd'] + BONUS_USD  # add Priya's year-end performance bonus
    return state


def convert_to_inr(state: PortfolioState) -> PortfolioState:
    state['total_inr'] = state['total_usd'] * INR_PER_USD
    return state


builder = StateGraph(PortfolioState)

builder.add_node("calc_total_node", calc_total)
builder.add_node("convert_to_inr_node", convert_to_inr)

builder.add_edge(START, "calc_total_node")
builder.add_edge("calc_total_node", "convert_to_inr_node")
builder.add_edge("convert_to_inr_node", END)

graph = builder.compile()


if __name__ == "__main__":
    # Quick test without the app:  uv run python 1_simple_graph/graph.py
    print(graph.invoke({"amount_usd": 42000}))
