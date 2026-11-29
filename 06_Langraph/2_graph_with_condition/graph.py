"""
Chapter 2: a graph that chooses its own path.

This is the code from 2_graph_with_condition.ipynb, unchanged except that the routing table
(ROUTES) and the two exchange rates (INR_PER_USD, EUR_PER_USD) are given names, so the app can
show them. The notebook writes the rates inline as 92 and 0.9. The INR rate and the bonus are the same
as in chapter 1, so the same balance gives the same rupee amount in both chapters.

Priya can be paid in INR or EUR. After the bonus is added, a routing function
looks at her choice and LangGraph follows the matching branch.

    START -> calc_total_node -+-> convert_to_inr_node -+-> END
                              +-> convert_to_eur_node -+
"""
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class PortfolioState(TypedDict):
    amount_usd: float
    total_usd: float
    target_currency: Literal["INR", "EUR"]
    total: float


BONUS_USD = 500  # fixed year-end bonus
INR_PER_USD = 92  # approximate INR/USD rate (the same as chapter 1)
EUR_PER_USD = 0.9  # approximate EUR/USD rate


def calc_total(state: PortfolioState) -> PortfolioState:
    state['total_usd'] = state['amount_usd'] + BONUS_USD  # add Priya's year-end performance bonus
    return state


def convert_to_inr(state: PortfolioState) -> PortfolioState:
    state['total'] = state['total_usd'] * INR_PER_USD
    return state


def convert_to_eur(state: PortfolioState) -> PortfolioState:
    state['total'] = state['total_usd'] * EUR_PER_USD
    return state


def choose_conversion(state: PortfolioState) -> str:
    # tells add_conditional_edges which branch to take, based on Priya's chosen currency
    return state["target_currency"]


# What choose_conversion may return, and the node each answer leads to.
ROUTES = {
    "INR": "convert_to_inr_node",
    "EUR": "convert_to_eur_node",
}

builder = StateGraph(PortfolioState)

builder.add_node("calc_total_node", calc_total)
builder.add_node("convert_to_inr_node", convert_to_inr)
builder.add_node("convert_to_eur_node", convert_to_eur)

builder.add_edge(START, "calc_total_node")
builder.add_conditional_edges("calc_total_node", choose_conversion, ROUTES)
builder.add_edge(["convert_to_inr_node", "convert_to_eur_node"], END)

graph = builder.compile()


if __name__ == "__main__":
    # Quick test without the app:  uv run python 2_graph_with_condition/graph.py
    print(graph.invoke({"amount_usd": 42000, "target_currency": "INR"}))
