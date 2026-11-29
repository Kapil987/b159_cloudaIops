"""
Chapter 0: three ways to give data a shape.

These are the classes from 0_typeddict_vs_dataclass_vs_pydantic.ipynb. There is no graph
in this chapter. The point is to understand what "state" is made of before building a graph.

One addition for the app: PortfolioRecord is the same three fields as PortfolioState, written
as a dataclass, so the app can hand ONE input to all three shapes and compare.
"""
from dataclasses import dataclass, field
from typing import Any, TypedDict

from pydantic import BaseModel, ValidationError


# 1. TypedDict: the relay baton. A label for your editor. Python checks nothing at run time.
class PortfolioState(TypedDict):
    amount_usd: float
    total_usd: float
    total_inr: float


# 2. dataclass: your private training log. A real object, but it does not check the values.
@dataclass
class JobState:
    status: str = "running"
    logs: list[str] = field(default_factory=list)


@dataclass
class PortfolioRecord:  # added for the app: the same fields as PortfolioState
    amount_usd: float
    total_usd: float
    total_inr: float


# 3. Pydantic BaseModel: passport control. Checks every value the moment you build it.
class PortfolioRequest(BaseModel):
    amount_usd: float
    total_usd: float
    total_inr: float


FIELDS = ("amount_usd", "total_usd", "total_inr")

# Inputs to try. The second one is the example from the notebook.
PRESETS: dict[str, dict[str, Any]] = {
    "Good data": {"amount_usd": 6200, "total_usd": 6700, "total_inr": 569500},
    "Wrong type (the notebook's example)": {"amount_usd": "not a number", "total_usd": 0, "total_inr": 0},
    "A number written as text": {"amount_usd": "6200", "total_usd": 6700, "total_inr": 569500},
    "A field is missing": {"amount_usd": 6200, "total_usd": 6700},
    "An extra field nobody asked for": {"amount_usd": 6200, "total_usd": 6700, "total_inr": 569500, "colour": "blue"},
}


def wrong_types(data: dict) -> list[str]:
    """Fields that are present but are not numbers (the hint says float)."""
    return [k for k in FIELDS if k in data and (isinstance(data[k], bool) or not isinstance(data[k], (int, float)))]


def silent_problems(data: dict, shape: str) -> list[str]:
    """Things wrong with the data that this shape accepted without saying a word."""
    problems = [f"`{k}` is `{type(data[k]).__name__}`, and the hint says `float`" for k in wrong_types(data)]
    if shape == "TypedDict":  # a dataclass would have raised for missing or extra fields; a TypedDict does not
        problems += [f"`{k}` is missing" for k in FIELDS if k not in data]
        problems += [f"`{k}` is not one of this shape's fields" for k in data if k not in FIELDS]
    return problems


def build_all(data: dict) -> dict[str, dict]:
    """Feed the same data to all three shapes and report what each one did.

    Each result is {"ok": bool, "value": what you got, "errors": [..], "checks": does it check at run time}.
    """
    results: dict[str, dict] = {}

    # TypedDict: calling it just builds a dict. Nothing is checked.
    results["TypedDict"] = {"ok": True, "value": dict(PortfolioState(**data)), "errors": [], "checks": False}

    # dataclass: builds an object. It complains only if the fields do not line up, never about types.
    try:
        results["dataclass"] = {"ok": True, "value": repr(PortfolioRecord(**data)), "errors": [], "checks": False}
    except TypeError as exc:
        results["dataclass"] = {"ok": False, "value": None, "errors": [str(exc)], "checks": False}

    # Pydantic: validates. It can also convert, for example "6200" becomes 6200.0.
    try:
        results["Pydantic"] = {"ok": True, "value": PortfolioRequest(**data).model_dump(), "errors": [], "checks": True}
    except ValidationError as exc:
        errors = [f"{'.'.join(str(p) for p in e['loc']) or 'input'}: {e['msg']}" for e in exc.errors()]
        results["Pydantic"] = {"ok": False, "value": None, "errors": errors, "checks": True}
    return results


if __name__ == "__main__":
    # Quick test without the app:  uv run python 0_typeddict_vs_dataclass_vs_pydantic/shapes.py
    for name, outcome in build_all(PRESETS["Wrong type (the notebook's example)"]).items():
        print(name, "->", outcome)
